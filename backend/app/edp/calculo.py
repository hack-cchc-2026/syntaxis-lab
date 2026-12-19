"""Motor del estado de pago (RF-EDP-01, RF-EDP-07).

Precio por cantidad por sub-etapa según la BMP, más retención, amortización del anticipo y
reajuste. El modelo de lenguaje interpreta reportes y propone avances; todos los montos salen de
aquí, nunca de un texto del modelo.

Funciones puras sobre Decimal, sin base de datos: el armado (`app/edp/armado.py`) junta los datos
y guarda el resultado.

Reglas:
- Cantidad ganada de una sub-etapa = cantidad del IWP × avance físico × % de pago de la sub-etapa.
  Si la BMP exige un documento y no está, se paga el % "sin documento" de esa sub-etapa; el resto
  queda pendiente y se paga en el EDP en que llegue el documento.
- Cada EDP paga la diferencia entre lo ganado al corte y lo ya pagado en EDP anteriores. La
  validación parcial de oficina técnica (por ejemplo 70 %) se aplica a ese incremento.
- Los montos acumulados se redondean y el monto del período es acumulado menos anterior, así la
  suma de los EDP siempre cuadra con el acumulado.
- Retención sobre bruto más reajuste; amortización sobre el bruto, con tope en el saldo del
  anticipo; descuentos (multas, retenciones por cumplimiento) los entrega el llamador.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

CERO = Decimal(0)
UNO = Decimal(1)
CIEN = Decimal(100)
_CANTIDAD = Decimal("0.001")
_DECIMALES_MONEDA = {"CLP": Decimal(1), "UF": Decimal("0.01")}


def redondear_monto(valor: Decimal, moneda: str) -> Decimal:
    """Pesos sin decimales y UF con dos decimales, redondeo comercial (0,5 sube)."""
    return valor.quantize(_DECIMALES_MONEDA[moneda], rounding=ROUND_HALF_UP)


def redondear_cantidad(valor: Decimal) -> Decimal:
    return valor.quantize(_CANTIDAD, rounding=ROUND_HALF_UP)


def _entre(nombre: str, valor: Decimal, minimo: Decimal, maximo: Decimal) -> None:
    if not minimo <= valor <= maximo:
        raise ValueError(f"{nombre} debe estar entre {minimo} y {maximo}: {valor}")


@dataclass(frozen=True)
class ReglaSubEtapa:
    """Sub-etapa de la versión de BMP vigente al corte."""

    orden: int
    nombre: str
    pct_pago: Decimal
    documento_exigido: str | None = None
    pct_pago_sin_documento: Decimal | None = None

    def factor_documento(self, documento_presente: bool) -> Decimal:
        if self.documento_exigido is None or documento_presente:
            return UNO
        return (self.pct_pago_sin_documento or CERO) / CIEN


@dataclass(frozen=True)
class AvanceSubEtapa:
    """Avance de una sub-etapa en un IWP al corte, con lo ya pagado antes."""

    iwp: str
    sub_etapa: int
    cantidad_iwp: Decimal
    # Fracción física acumulada al corte, de 0 a 1 (validada o propuesta sobre el umbral).
    avance: Decimal
    # Cantidad de la partida ya pagada por esta sub-etapa y este IWP en EDP anteriores.
    pagado_anterior: Decimal = CERO
    documento_presente: bool = False
    # Validación parcial de oficina técnica sobre el incremento del período, de 0 a 1.
    factor_validacion: Decimal = UNO


@dataclass(frozen=True)
class PartidaEdp:
    codigo: str
    descripcion: str
    unidad: str
    cantidad_contrato: Decimal
    precio_unitario: Decimal
    sub_etapas: tuple[ReglaSubEtapa, ...]
    avances: tuple[AvanceSubEtapa, ...] = ()


@dataclass(frozen=True)
class DetalleSubEtapa:
    """Trazabilidad: de dónde sale cada cantidad de la línea (RF-EDP-07)."""

    iwp: str
    sub_etapa: int
    nombre: str
    avance: Decimal
    ganado: Decimal
    anterior: Decimal
    periodo: Decimal
    # Cantidad que se pagará cuando llegue el documento exigido.
    pendiente_documento: Decimal
    documento_faltante: str | None
    # Cantidad del incremento que oficina técnica dejó para otro período.
    pendiente_validacion: Decimal


@dataclass(frozen=True)
class LineaEdp:
    codigo: str
    descripcion: str
    unidad: str
    precio_unitario: Decimal
    cantidad_contrato: Decimal
    cantidad_anterior: Decimal
    cantidad_periodo: Decimal
    cantidad_acumulada: Decimal
    monto_anterior: Decimal
    monto_periodo: Decimal
    monto_acumulado: Decimal
    pct_acumulado: Decimal
    pendiente_documento: Decimal
    sobre_contrato: bool
    detalle: tuple[DetalleSubEtapa, ...] = field(default=())

    @property
    def documentos_faltantes(self) -> list[str]:
        return sorted({d.documento_faltante for d in self.detalle if d.documento_faltante})


@dataclass(frozen=True)
class Condiciones:
    """Condiciones del contrato y del corte."""

    moneda: str = "CLP"
    reajuste: str = "ninguno"
    retencion_pct: Decimal = CERO
    amortizacion_pct: Decimal = CERO
    # Anticipo que queda por amortizar antes de este EDP.
    saldo_anticipo: Decimal = CERO
    uf_base: Decimal | None = None
    uf_corte: Decimal | None = None
    # Multas o retenciones por cumplimiento, ya calculadas por reglas del contrato.
    descuentos: Decimal = CERO


@dataclass(frozen=True)
class Totales:
    moneda: str
    bruto: Decimal
    reajuste: Decimal
    base: Decimal
    retencion: Decimal
    amortizacion: Decimal
    descuentos: Decimal
    neto: Decimal
    # Equivalente en pesos al valor UF del corte, solo para contratos en UF.
    neto_clp: Decimal | None = None


@dataclass(frozen=True)
class ResultadoEdp:
    lineas: tuple[LineaEdp, ...]
    totales: Totales


def calcular_linea(partida: PartidaEdp, moneda: str = "CLP") -> LineaEdp:
    reglas = {r.orden: r for r in partida.sub_etapas}
    detalle: list[DetalleSubEtapa] = []
    for a in partida.avances:
        regla = reglas.get(a.sub_etapa)
        if regla is None:
            raise ValueError(f"La partida {partida.codigo} no tiene la sub-etapa {a.sub_etapa}")
        _entre("avance", a.avance, CERO, UNO)
        _entre("factor_validacion", a.factor_validacion, CERO, UNO)
        completo = a.cantidad_iwp * a.avance * regla.pct_pago / CIEN
        ganado = completo * regla.factor_documento(a.documento_presente)
        incremento = ganado - a.pagado_anterior
        periodo = incremento * a.factor_validacion if incremento > 0 else incremento
        falta_documento = regla.documento_exigido is not None and not a.documento_presente
        detalle.append(
            DetalleSubEtapa(
                iwp=a.iwp,
                sub_etapa=a.sub_etapa,
                nombre=regla.nombre,
                avance=a.avance,
                ganado=redondear_cantidad(ganado),
                anterior=redondear_cantidad(a.pagado_anterior),
                periodo=redondear_cantidad(periodo),
                pendiente_documento=redondear_cantidad(completo - ganado),
                documento_faltante=regla.documento_exigido if falta_documento else None,
                pendiente_validacion=redondear_cantidad(incremento - periodo),
            )
        )

    anterior = redondear_cantidad(sum((d.anterior for d in detalle), CERO))
    periodo = redondear_cantidad(sum((d.periodo for d in detalle), CERO))
    acumulada = anterior + periodo
    monto_anterior = redondear_monto(anterior * partida.precio_unitario, moneda)
    monto_acumulado = redondear_monto(acumulada * partida.precio_unitario, moneda)
    pct = acumulada / partida.cantidad_contrato * CIEN if partida.cantidad_contrato else CERO
    return LineaEdp(
        codigo=partida.codigo,
        descripcion=partida.descripcion,
        unidad=partida.unidad,
        precio_unitario=partida.precio_unitario,
        cantidad_contrato=partida.cantidad_contrato,
        cantidad_anterior=anterior,
        cantidad_periodo=periodo,
        cantidad_acumulada=acumulada,
        monto_anterior=monto_anterior,
        monto_periodo=monto_acumulado - monto_anterior,
        monto_acumulado=monto_acumulado,
        pct_acumulado=pct.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        pendiente_documento=redondear_cantidad(sum((d.pendiente_documento for d in detalle), CERO)),
        sobre_contrato=acumulada > partida.cantidad_contrato,
        detalle=tuple(detalle),
    )


def calcular_totales(lineas: tuple[LineaEdp, ...] | list[LineaEdp], c: Condiciones) -> Totales:
    if c.moneda not in _DECIMALES_MONEDA:
        raise ValueError(f"Moneda no soportada: {c.moneda}")
    _entre("retencion_pct", c.retencion_pct, CERO, CIEN)
    _entre("amortizacion_pct", c.amortizacion_pct, CERO, CIEN)
    bruto = sum((linea.monto_periodo for linea in lineas), CERO)

    reajuste = CERO
    if c.moneda == "CLP" and c.reajuste == "uf":
        if not c.uf_base or not c.uf_corte:
            raise ValueError("El reajuste por UF necesita la UF base y la UF del corte")
        reajuste = redondear_monto(bruto * (c.uf_corte / c.uf_base - UNO), "CLP")

    base = bruto + reajuste
    retencion = redondear_monto(base * c.retencion_pct / CIEN, c.moneda)
    amortizacion = min(
        redondear_monto(bruto * c.amortizacion_pct / CIEN, c.moneda), max(c.saldo_anticipo, CERO)
    )
    if bruto <= 0:
        amortizacion = CERO
    neto = base - retencion - amortizacion - c.descuentos

    neto_clp = None
    if c.moneda == "UF":
        if not c.uf_corte:
            raise ValueError("Un contrato en UF necesita la UF del corte")
        neto_clp = redondear_monto(neto * c.uf_corte, "CLP")
    return Totales(
        moneda=c.moneda,
        bruto=bruto,
        reajuste=reajuste,
        base=base,
        retencion=retencion,
        amortizacion=amortizacion,
        descuentos=c.descuentos,
        neto=neto,
        neto_clp=neto_clp,
    )


def calcular_edp(partidas: list[PartidaEdp], condiciones: Condiciones) -> ResultadoEdp:
    lineas = tuple(calcular_linea(p, condiciones.moneda) for p in partidas)
    return ResultadoEdp(lineas=lineas, totales=calcular_totales(lineas, condiciones))
