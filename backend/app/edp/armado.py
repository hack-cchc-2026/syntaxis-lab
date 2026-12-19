"""Armado del EDP al corte (add-edp-review 1.3, RF-EDP-01, RF-EDP-05).

Junta los avances de cada IWP y sub-etapa, la versión de BMP vigente al corte, lo pagado en el
EDP anterior y las condiciones del contrato, llama al motor (`calculo.py`) y guarda el EDP con
sus líneas. Las personas solo revisan: el armado no necesita a nadie.
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.edp import memoria
from app.edp.calculo import (
    CERO,
    AvanceSubEtapa,
    Condiciones,
    DetalleSubEtapa,
    LineaEdp,
    PartidaEdp,
    ReglaSubEtapa,
    calcular_linea,
    calcular_totales,
)
from app.maestros.bmp import bmp_vigente
from app.models import (
    AvancePropuesto,
    Bmp,
    Contrato,
    DecisionMandante,
    Edp,
    EdpLinea,
    EstadoAvance,
    EstadoEdp,
    IndiceUf,
    Iwp,
    Partida,
)

UMBRAL_CONFIANZA = Decimal("0.85")  # design.md, decisión 3
# Avances que oficina técnica aún no valida.
PENDIENTES = (EstadoAvance.PROPUESTO, EstadoAvance.RESPALDO_PEDIDO, EstadoAvance.OBSERVADO)
# Prefijo del comentario de un avance que vuelve a la bandeja por una observación del mandante.
COMENTARIO_MANDANTE = "Mandante: "


class ErrorArmado(Exception):
    """El EDP no se puede armar o modificar; el mensaje va tal cual a la persona."""

    def __init__(self, mensaje: str, campo: str | None = None) -> None:
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.campo = campo


def ultimo_edp(db: Session, contrato_id: int) -> Edp | None:
    """Última revisión del último número del contrato."""
    return db.scalar(
        select(Edp)
        .where(Edp.contrato_id == contrato_id)
        .order_by(Edp.numero.desc(), Edp.revision.desc())
        .limit(1)
    )


def _vigentes_enviados(db: Session, contrato_id: int, antes_de: int) -> list[Edp]:
    """Última revisión de cada EDP enviado con número menor a `antes_de`."""
    ultima = (
        select(Edp.numero, func.max(Edp.revision).label("revision"))
        .where(Edp.contrato_id == contrato_id, Edp.numero < antes_de, Edp.estado != "en_revision")
        .group_by(Edp.numero)
        .subquery()
    )
    return list(
        db.scalars(
            select(Edp)
            .join(ultima, (Edp.numero == ultima.c.numero) & (Edp.revision == ultima.c.revision))
            .where(Edp.contrato_id == contrato_id)
            .order_by(Edp.numero)
        )
    )


def valor_uf(db: Session, fecha: date) -> Decimal | None:
    return db.scalar(
        select(IndiceUf.valor).where(IndiceUf.fecha <= fecha).order_by(IndiceUf.fecha.desc())
    )


def _avance_al_corte(db: Session, iwp_id: int, orden: int, corte: date) -> AvancePropuesto | None:
    """Último avance no rechazado de la sub-etapa con fecha hasta el corte."""
    return db.scalar(
        select(AvancePropuesto)
        .where(
            AvancePropuesto.iwp_id == iwp_id,
            AvancePropuesto.sub_etapa_orden == orden,
            AvancePropuesto.fecha <= corte,
            AvancePropuesto.estado != EstadoAvance.RECHAZADO,
        )
        .order_by(AvancePropuesto.fecha.desc(), AvancePropuesto.id.desc())
        .limit(1)
    )


def _pagado_anterior(previo: Edp | None) -> dict[tuple[str, int], Decimal]:
    """Cantidad ya pagada por IWP y sub-etapa, según el detalle del EDP anterior."""
    pagado: dict[tuple[str, int], Decimal] = {}
    if previo is None:
        return pagado
    for linea in previo.lineas:
        for d in linea.detalle:
            clave = (d["iwp"], int(d["sub_etapa"]))
            pagado[clave] = Decimal(d["anterior"]) + Decimal(d["periodo"])
    return pagado


def _motivos(linea: LineaEdp, avances: list[AvancePropuesto], umbral: Decimal) -> list[str]:
    """Por qué la línea necesita criterio humano (RF-EDP-02)."""
    motivos: list[str] = []
    for a in avances:
        if a.estado == EstadoAvance.PROPUESTO and (a.confianza is None or a.confianza < umbral):
            confianza = "sin confianza" if a.confianza is None else f"{a.confianza * 100:.0f} %"
            motivos.append(f"Avance propuesto con confianza {confianza}, bajo el umbral")
        elif a.estado == EstadoAvance.RESPALDO_PEDIDO:
            motivos.append("Respaldo pedido al capataz")
        elif a.estado == EstadoAvance.OBSERVADO:
            del_mandante = (a.comentario or "").startswith(COMENTARIO_MANDANTE)
            motivos.append(
                f"Avance observado por {'el mandante' if del_mandante else 'oficina técnica'}"
            )
    sin_validar = any(a.estado in PENDIENTES for a in avances)
    if sin_validar:
        motivos.extend(f"Falta {doc}" for doc in linea.documentos_faltantes)
    if linea.sobre_contrato:
        motivos.append("La cantidad acumulada supera la del contrato")
    return list(dict.fromkeys(motivos))


def _factor_del_periodo(registro: AvancePropuesto | None, previo: Edp | None) -> Decimal:
    """La validación parcial vale solo para el período en que se decidió.

    Si el mismo avance sigue siendo el último al corte siguiente, lo que quedó pendiente se paga
    completo en ese EDP.
    """
    if registro is None or (previo is not None and registro.fecha <= previo.corte):
        return Decimal(1)
    return registro.factor_validacion


def _detalle_json(d: DetalleSubEtapa, avance: AvancePropuesto | None) -> dict[str, object]:
    """Detalle del motor más el avance usado: estado, confianza y explicación del agente."""
    datos: dict[str, object] = {
        k: (str(v) if isinstance(v, Decimal) else v) for k, v in asdict(d).items()
    }
    if avance is not None:
        datos |= {
            "avance_id": avance.id,
            "fecha": avance.fecha.isoformat(),
            "estado": avance.estado,
            "confianza": None if avance.confianza is None else str(avance.confianza),
            "explicacion": avance.explicacion,
            "comentario": avance.comentario,
            "reporte_id": avance.reporte_id,
            "fotos": [
                a.id
                for a in (avance.reporte.adjuntos if avance.reporte else [])
                if a.tipo == "foto"
            ],
        }
    return datos


def armar_edp(
    db: Session, contrato: Contrato, corte: date, umbral: Decimal = UMBRAL_CONFIANZA
) -> Edp:
    """Arma (o vuelve a armar, si sigue en revisión) el EDP del contrato al corte."""
    ultimo = ultimo_edp(db, contrato.id)
    existente: Edp | None = None
    if ultimo is not None and ultimo.estado == EstadoEdp.EN_REVISION:
        # Sigue en revisión: se vuelve a armar sobre la misma fila (mismo id para la web).
        existente = ultimo
        numero, revision = ultimo.numero, ultimo.revision
    elif ultimo is not None and ultimo.estado == EstadoEdp.OBSERVADO:
        # El mandante lo devolvió: se corrige con una revisión al mismo corte (RF-EDP-05).
        if corte != ultimo.corte:
            raise ErrorArmado(
                f"El mandante observó el EDP {ultimo.numero}: corrígelo con una revisión al "
                f"mismo corte ({ultimo.corte:%d-%m-%Y}) antes de armar el siguiente.",
                "corte",
            )
        numero, revision = ultimo.numero, ultimo.revision + 1
    elif ultimo is not None:
        if corte <= ultimo.corte:
            raise ErrorArmado(
                f"El EDP {ultimo.numero} ya se envió con corte al {ultimo.corte:%d-%m-%Y}; "
                "el nuevo corte debe ser posterior. Para corregirlo, crea una revisión.",
                "corte",
            )
        numero, revision = ultimo.numero + 1, 0
    else:
        numero, revision = 1, 0

    enviados = _vigentes_enviados(db, contrato.id, numero)
    previo = enviados[-1] if enviados else None
    pagado = _pagado_anterior(previo)

    partidas = list(
        db.scalars(
            select(Partida)
            .where(Partida.contrato_id == contrato.id, Partida.activo)
            .order_by(Partida.codigo)
        )
    )
    filas: list[tuple[Partida, Bmp | None, LineaEdp, dict[tuple[str, int], AvancePropuesto]]] = []
    for partida in partidas:
        bmp = bmp_vigente(db, partida.id, corte)
        reglas = tuple(
            ReglaSubEtapa(
                orden=s.orden,
                nombre=s.nombre,
                pct_pago=s.pct_pago,
                documento_exigido=s.documento_exigido,
                pct_pago_sin_documento=s.pct_pago_sin_documento,
            )
            for s in (bmp.sub_etapas if bmp else [])
        )
        avances: list[AvanceSubEtapa] = []
        usados: dict[tuple[str, int], AvancePropuesto] = {}
        iwps = db.scalars(
            select(Iwp).where(Iwp.partida_id == partida.id, Iwp.activo).order_by(Iwp.codigo)
        )
        for iwp in iwps:
            for regla in reglas:
                registro = _avance_al_corte(db, iwp.id, regla.orden, corte)
                anterior = pagado.get((iwp.codigo, regla.orden), CERO)
                if registro is None and anterior == 0:
                    continue
                if registro is not None:
                    usados[(iwp.codigo, regla.orden)] = registro
                avances.append(
                    AvanceSubEtapa(
                        iwp=iwp.codigo,
                        sub_etapa=regla.orden,
                        cantidad_iwp=iwp.cantidad or CERO,
                        avance=registro.avance if registro else CERO,
                        pagado_anterior=anterior,
                        documento_presente=bool(registro and registro.documento_presente),
                        factor_validacion=_factor_del_periodo(registro, previo),
                    )
                )
        linea = calcular_linea(
            PartidaEdp(
                codigo=partida.codigo,
                descripcion=partida.descripcion,
                unidad=partida.unidad,
                cantidad_contrato=partida.cantidad,
                precio_unitario=partida.precio_unitario,
                sub_etapas=reglas,
                avances=tuple(avances),
            ),
            contrato.moneda,
        )
        filas.append((partida, bmp, linea, usados))

    valor_contrato = sum((p.cantidad * p.precio_unitario for p in partidas), CERO)
    anticipo = valor_contrato * contrato.anticipo_pct / 100
    amortizado = sum((e.amortizacion for e in enviados), CERO)
    uf_corte = valor_uf(db, corte)
    necesita_uf = contrato.moneda == "UF" or contrato.reajuste == "uf"
    if necesita_uf and uf_corte is None:
        raise ErrorArmado(f"Falta el valor de la UF al {corte:%d-%m-%Y}.", "corte")
    if contrato.moneda == "CLP" and contrato.reajuste == "uf" and contrato.uf_base is None:
        raise ErrorArmado("El contrato reajusta por UF pero no tiene UF base.")
    totales = calcular_totales(
        [f[2] for f in filas],
        Condiciones(
            moneda=contrato.moneda,
            reajuste=contrato.reajuste,
            retencion_pct=contrato.retencion_pct,
            amortizacion_pct=contrato.amortizacion_pct,
            saldo_anticipo=anticipo - amortizado,
            uf_base=contrato.uf_base,
            uf_corte=uf_corte,
        ),
    )

    campos = dict(
        proyecto_id=contrato.proyecto_id,
        contrato_id=contrato.id,
        numero=numero,
        revision=revision,
        periodo_desde=previo.corte + timedelta(days=1) if previo else None,
        corte=corte,
        estado=EstadoEdp.EN_REVISION,
        moneda=contrato.moneda,
        uf_base=contrato.uf_base,
        uf_corte=uf_corte,
        bruto=totales.bruto,
        reajuste=totales.reajuste,
        retencion=totales.retencion,
        amortizacion=totales.amortizacion,
        descuentos=totales.descuentos,
        neto=totales.neto,
        neto_clp=totales.neto_clp,
        armado_en=datetime.now(UTC),
    )
    if existente is not None:
        edp = existente
        for clave, valor in campos.items():
            setattr(edp, clave, valor)
        edp.lineas.clear()
        db.flush()
    else:
        edp = Edp(**campos)
    recuerdo = memoria.observaciones(db, contrato.id)
    for partida, bmp, linea, usados in filas:
        motivos = _motivos(linea, list(usados.values()), umbral)
        if any(a.estado in PENDIENTES for a in usados.values()):
            # Lo que el mandante ya objetó va primero, mientras quede algo por decidir.
            motivos[:0] = memoria.avisos(recuerdo, linea.codigo, linea.pendiente_documento, numero)
        if bmp is None:
            motivos.insert(0, "La partida no tiene BMP vigente al corte")
        edp.lineas.append(
            EdpLinea(
                partida_id=partida.id,
                bmp_id=bmp.id if bmp else None,
                codigo=linea.codigo,
                descripcion=linea.descripcion,
                unidad=linea.unidad,
                precio_unitario=linea.precio_unitario,
                cantidad_contrato=linea.cantidad_contrato,
                cantidad_anterior=linea.cantidad_anterior,
                cantidad_periodo=linea.cantidad_periodo,
                cantidad_acumulada=linea.cantidad_acumulada,
                monto_anterior=linea.monto_anterior,
                monto_periodo=linea.monto_periodo,
                monto_acumulado=linea.monto_acumulado,
                pct_acumulado=linea.pct_acumulado,
                pendiente_documento=linea.pendiente_documento,
                sobre_contrato=linea.sobre_contrato,
                detalle=[_detalle_json(d, usados.get((d.iwp, d.sub_etapa))) for d in linea.detalle],
                requiere_revision=bool(motivos),
                motivo_revision="; ".join(motivos) or None,
            )
        )
    db.add(edp)
    db.flush()
    return edp


def _exigir_en_revision(edp: Edp) -> None:
    if edp.estado != EstadoEdp.EN_REVISION:
        raise ErrorArmado(f"El EDP {edp.numero} ya se envió y no se puede modificar.")


def _avances_pendientes(edp: Edp, lineas: list[EdpLinea]) -> list[int]:
    return [
        int(d["avance_id"])
        for linea in lineas
        for d in linea.detalle
        if d.get("avance_id") is not None and d.get("estado") in PENDIENTES
    ]


def _revisar(
    db: Session,
    ids: list[int],
    estado: EstadoAvance,
    persona_id: int | None,
    factor: Decimal = Decimal(1),
    comentario: str | None = None,
) -> None:
    ahora = datetime.now(UTC)
    for avance in db.scalars(select(AvancePropuesto).where(AvancePropuesto.id.in_(ids))):
        avance.estado = estado
        avance.factor_validacion = factor
        avance.revisado_por_id = persona_id
        avance.revisado_en = ahora
        if comentario is not None:
            avance.comentario = comentario


def decidir_linea(
    db: Session,
    edp: Edp,
    linea: EdpLinea,
    accion: str,
    persona_id: int | None,
    porcentaje: Decimal | None = None,
    comentario: str | None = None,
) -> Edp:
    """Decisión de oficina técnica sobre una línea y nuevo armado (RF-EDP-03).

    validar y validar_parcial aplican a los avances pendientes de la línea; validar parcial deja
    el resto del incremento para el siguiente período. pedir_respaldo y observar marcan esos
    avances y dejan la línea en la bandeja.
    """
    _exigir_en_revision(edp)
    ids = _avances_pendientes(edp, [linea])
    if not ids:
        raise ErrorArmado(f"La partida {linea.codigo} no tiene avances pendientes de revisión.")
    if accion == "validar":
        _revisar(db, ids, EstadoAvance.VALIDADO, persona_id, comentario=comentario)
    elif accion == "validar_parcial":
        if porcentaje is None or not 0 < porcentaje < 100:
            raise ErrorArmado(
                "Indica qué % del avance del período se valida (entre 1 y 99).", "porcentaje"
            )
        _revisar(db, ids, EstadoAvance.VALIDADO_PARCIAL, persona_id, porcentaje / 100, comentario)
    elif accion in ("pedir_respaldo", "observar"):
        if not comentario:
            raise ErrorArmado("Escribe qué falta o qué se observa.", "comentario")
        estado = (
            EstadoAvance.RESPALDO_PEDIDO if accion == "pedir_respaldo" else EstadoAvance.OBSERVADO
        )
        _revisar(db, ids, estado, persona_id, comentario=comentario)
    else:
        raise ErrorArmado(f"Acción desconocida: {accion}", "accion")
    db.flush()
    contrato = db.get(Contrato, edp.contrato_id)
    assert contrato is not None
    return armar_edp(db, contrato, edp.corte)


def validar_en_lote(
    db: Session, edp: Edp, persona_id: int, umbral: Decimal = UMBRAL_CONFIANZA
) -> int:
    """Valida los avances propuestos sobre el umbral de las líneas que no piden revisión."""
    _exigir_en_revision(edp)
    lineas = [linea for linea in edp.lineas if not linea.requiere_revision]
    ids = [
        int(d["avance_id"])
        for linea in lineas
        for d in linea.detalle
        if d.get("estado") == EstadoAvance.PROPUESTO
        and d.get("confianza") is not None
        and Decimal(str(d["confianza"])) >= umbral
    ]
    _revisar(db, ids, EstadoAvance.VALIDADO, persona_id)
    db.flush()
    contrato = db.get(Contrato, edp.contrato_id)
    assert contrato is not None
    armar_edp(db, contrato, edp.corte)
    return len(ids)


def enviar_edp(db: Session, edp: Edp, persona_id: int | None) -> Edp:
    """Congela el EDP: desde aquí no se edita; una corrección crea una revisión (RF-EDP-05).

    No se envía con partidas en la bandeja. Los avances sobre el umbral que nadie validó se
    validan al enviar, a nombre de quien envía.
    """
    _exigir_en_revision(edp)
    pendientes = [linea.codigo for linea in edp.lineas if linea.requiere_revision]
    if pendientes:
        raise ErrorArmado(f"Hay partidas por revisar antes de enviar: {', '.join(pendientes)}.")
    ids = _avances_pendientes(edp, list(edp.lineas))
    if ids:
        _revisar(db, ids, EstadoAvance.VALIDADO, persona_id)
        db.flush()
        contrato = db.get(Contrato, edp.contrato_id)
        assert contrato is not None
        edp = armar_edp(db, contrato, edp.corte)
    edp.estado = EstadoEdp.ENVIADO
    edp.enviado_en = datetime.now(UTC)
    edp.enviado_por_id = persona_id
    db.flush()
    return edp


def crear_revision(db: Session, edp: Edp, persona_id: int | None) -> Edp:
    """Revisión del EDP que el mandante devolvió (RF-EDP-05, RF-EDP-06).

    Los avances del período de cada partida objetada vuelven a la bandeja de oficina técnica con
    el comentario del mandante: lo observado o rechazado queda observado y un pedido de respaldo
    queda como respaldo pedido al capataz. La revisión se arma al mismo corte.
    """
    if edp.estado != EstadoEdp.OBSERVADO:
        raise ErrorArmado(f"El EDP {edp.numero} no está observado por el mandante.")
    ultimo = ultimo_edp(db, edp.contrato_id)
    if ultimo is None or ultimo.id != edp.id:
        raise ErrorArmado(f"El EDP {edp.numero} ya tiene una revisión más reciente.")
    for linea in edp.lineas:
        if linea.decision_mandante not in memoria.VERBOS:
            continue
        ids = [
            int(d["avance_id"])
            for d in linea.detalle
            if d.get("avance_id") is not None
            and (edp.periodo_desde is None or d.get("fecha", "") >= edp.periodo_desde.isoformat())
        ]
        estado = (
            EstadoAvance.RESPALDO_PEDIDO
            if linea.decision_mandante == DecisionMandante.RESPALDO
            else EstadoAvance.OBSERVADO
        )
        # Sin tocar el factor: una validación parcial sigue valiendo hasta que OT decida de nuevo.
        for avance in db.scalars(select(AvancePropuesto).where(AvancePropuesto.id.in_(ids))):
            avance.estado = estado
            avance.comentario = COMENTARIO_MANDANTE + (linea.comentario_mandante or "")
            avance.revisado_por_id = persona_id
            avance.revisado_en = datetime.now(UTC)
    db.flush()
    contrato = db.get(Contrato, edp.contrato_id)
    assert contrato is not None
    return armar_edp(db, contrato, edp.corte)
