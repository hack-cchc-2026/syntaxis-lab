"""Historia sintética de la obra para la demo del estado de pago (add-edp-review).

UF diaria ficticia, avances por IWP y sub-etapa en tres fechas (validados en octubre y
noviembre, propuestos por el agente en diciembre) y los EDP 1 y 2 enviados y aprobados, con el
EDP 3 armado y en revisión. Todo es inventado; los montos los calcula el motor, no la semilla.
"""

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.edp.armado import armar_edp, enviar_edp
from app.maestros.bmp import bmp_vigente
from app.models import (
    AvancePropuesto,
    Contrato,
    DecisionMandante,
    Edp,
    EstadoAvance,
    EstadoEdp,
    IndiceUf,
    Iwp,
    Proyecto,
    Reporte,
)

UF_INICIAL = Decimal("38000.00")  # 1 de octubre de 2026, ficticia
UF_DESDE, UF_HASTA = date(2026, 10, 1), date(2027, 1, 31)
FECHA_BASE = date(2026, 10, 5)
CORTES = (date(2026, 10, 25), date(2026, 11, 25))
CORTE_ACTUAL = date(2026, 12, 25)
HOY = date(2026, 12, 18)  # último reporte de terreno de la demo

# Avance físico global de cada IWP en cada fecha (octubre, noviembre, diciembre).
AVANCE_GLOBAL: dict[str, tuple[float, float, float]] = {
    "IWP-111": (0.35, 0.80, 1.00),
    "IWP-112": (0.10, 0.55, 0.90),
    "IWP-113": (0.00, 0.25, 0.60),
    "IWP-114": (0.00, 0.20, 0.55),
    "IWP-121": (0.00, 0.30, 0.55),
    "IWP-122": (0.15, 0.50, 0.85),
    "IWP-123": (0.00, 0.10, 0.40),
    "IWP-131": (0.00, 0.15, 0.45),
    "IWP-211": (0.25, 0.65, 1.00),
    "IWP-212": (0.05, 0.40, 0.75),
    "IWP-213": (0.00, 0.15, 0.45),
    "IWP-214": (0.00, 0.05, 0.30),
    "IWP-221": (0.00, 0.25, 0.50),
    "IWP-222": (0.00, 0.00, 0.25),
    "IWP-223": (0.05, 0.35, 0.70),
    "IWP-224": (0.00, 0.15, 0.45),
    "IWP-225": (0.00, 0.00, 0.00),
    "IWP-231": (0.00, 0.00, 0.20),
}
# Documentos que no llegan aunque la sub-etapa esté terminada (para que la bandeja tenga casos).
DOCUMENTO_PENDIENTE = {("IWP-112", "Apernado y torque"), ("IWP-211", "Punch list y entrega a ITO")}
# Propuestas de diciembre que necesitan criterio humano.
CONFIANZA_DICIEMBRE = {"IWP-121": Decimal("0.62"), "IWP-222": Decimal("0.74")}
RESPALDO_PEDIDO = {"IWP-213"}
EXPLICACION = {
    "IWP-121": "La foto muestra el chancador sobre su base, pero no se ven los pernos de anclaje.",
    "IWP-222": "El capataz informa dos bombas montadas; la foto solo muestra una con claridad.",
    "IWP-213": "Se pidió una foto del pipe rack completo: la del reporte es parcial.",
}


def _sembrar_uf(db: Session) -> None:
    existentes = set(db.scalars(select(IndiceUf.fecha)))
    valor, dia = UF_INICIAL, UF_DESDE
    while dia <= UF_HASTA:
        if dia not in existentes:
            db.add(IndiceUf(fecha=dia, valor=valor))
        valor = (valor * Decimal("1.0003")).quantize(Decimal("0.01"))
        dia += timedelta(days=1)
    db.flush()


def _por_sub_etapa(
    global_: float, pesos: list[tuple[int, str, Decimal]]
) -> list[tuple[int, str, Decimal]]:
    """Reparte el avance global entre sub-etapas en orden, según su % físico."""
    restante = Decimal(str(global_)) * 100
    resultado = []
    for orden, nombre, peso in pesos:
        parte = min(max(restante, Decimal(0)), peso)
        resultado.append(
            (orden, nombre, (parte / peso).quantize(Decimal("0.0001")) if peso else Decimal(0))
        )
        restante -= peso
    return resultado


def _sembrar_avances(db: Session, proyecto: Proyecto) -> None:
    iwps = list(db.scalars(select(Iwp).where(Iwp.proyecto_id == proyecto.id)))
    fechas = (*CORTES, HOY)
    for iwp in iwps:
        perfil = AVANCE_GLOBAL.get(iwp.codigo)
        if perfil is None or iwp.partida_id is None:
            continue
        bmp = bmp_vigente(db, iwp.partida_id, HOY)
        if bmp is None:
            continue
        pesos = [(s.orden, s.nombre, s.pct_fisico) for s in bmp.sub_etapas]
        exige = {s.orden: s.documento_exigido for s in bmp.sub_etapas}
        anterior: dict[int, Decimal] = {}
        for i, (fecha, global_) in enumerate(zip(fechas, perfil, strict=True)):
            diciembre = i == 2
            for orden, nombre, avance in _por_sub_etapa(global_, pesos):
                if avance == 0 or anterior.get(orden) == avance:
                    continue
                anterior[orden] = avance
                documento = (
                    exige[orden] is not None
                    and avance == 1
                    and (iwp.codigo, nombre) not in DOCUMENTO_PENDIENTE
                )
                estado = EstadoAvance.VALIDADO
                confianza = Decimal("0.95")
                if diciembre:
                    estado = EstadoAvance.PROPUESTO
                    confianza = CONFIANZA_DICIEMBRE.get(iwp.codigo, Decimal("0.93"))
                    if iwp.codigo in RESPALDO_PEDIDO:
                        estado = EstadoAvance.RESPALDO_PEDIDO
                db.add(
                    AvancePropuesto(
                        proyecto_id=proyecto.id,
                        iwp_id=iwp.id,
                        sub_etapa_orden=orden,
                        fecha=fecha,
                        avance=avance,
                        confianza=confianza,
                        documento_presente=documento,
                        explicacion=EXPLICACION.get(iwp.codigo) if diciembre else None,
                        estado=estado,
                    )
                )
    db.flush()


def sembrar_estado_de_pago(db: Session, proyecto: Proyecto, contrato: Contrato) -> None:
    """Idempotente: si el contrato ya tiene EDP, no hace nada más que completar la UF."""
    _sembrar_uf(db)
    if contrato.uf_base is None:
        contrato.uf_base = db.scalar(select(IndiceUf.valor).where(IndiceUf.fecha == FECHA_BASE))
    if db.scalar(select(Edp.id).where(Edp.contrato_id == contrato.id).limit(1)) is not None:
        return
    hay_avances = db.scalar(
        select(AvancePropuesto.id).where(AvancePropuesto.proyecto_id == proyecto.id).limit(1)
    )
    if hay_avances is None:
        _sembrar_avances(db, proyecto)
    for corte in CORTES:
        edp = armar_edp(db, contrato, corte)
        enviar_edp(db, edp, persona_id=None)
        edp.estado = EstadoEdp.APROBADO
        for linea in edp.lineas:
            linea.decision_mandante = DecisionMandante.APROBADA
        db.flush()
    armar_edp(db, contrato, CORTE_ACTUAL)


def reiniciar_estado_de_pago(db: Session, proyecto: Proyecto) -> None:
    """Borra EDP, avances y reportes del proyecto, para volver a la historia de la demo."""
    db.execute(delete(Edp).where(Edp.proyecto_id == proyecto.id))
    db.execute(delete(AvancePropuesto).where(AvancePropuesto.proyecto_id == proyecto.id))
    db.execute(delete(Reporte).where(Reporte.proyecto_id == proyecto.id))
    db.flush()
