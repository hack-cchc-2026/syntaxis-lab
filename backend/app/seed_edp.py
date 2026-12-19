"""Historia sintética de la obra para la demo del estado de pago (add-edp-review).

UF diaria ficticia, avances por IWP y sub-etapa en tres fechas (validados en octubre y
noviembre, propuestos por el agente en diciembre) y los EDP 1 y 2 enviados y aprobados, con el
EDP 3 armado y en revisión. Los avances de diciembre de 8 IWP vienen de un reporte del capataz con
su foto de terreno (renders sintéticos sin personas reconocibles, en app/fotos_demo), para que la
bandeja y el anexo fotográfico del PDF tengan respaldo. Todo es inventado; los montos los calcula
el motor, no la semilla.
"""

import shutil
import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.edp.armado import armar_edp, crear_revision, decidir_linea, enviar_edp
from app.edp.mandante import aprobar_edp, decidir_partida, devolver_edp
from app.maestros.bmp import bmp_vigente
from app.models import (
    Adjunto,
    AvancePropuesto,
    Contrato,
    CuadrillaTurno,
    DecisionMandante,
    Edp,
    EstadoAvance,
    EstadoReporte,
    IndiceUf,
    Iwp,
    Proyecto,
    Reporte,
    TipoAdjunto,
    Turno,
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
CHILE = ZoneInfo("America/Santiago")
FOTOS_DEMO = Path(__file__).parent / "fotos_demo"
# Reporte de diciembre con foto: archivo, fecha y hora del sello de la foto y texto del capataz.
REPORTE_CON_FOTO: dict[str, tuple[str, datetime, str]] = {
    "IWP-112": (
        "vigas-eje-b-montaje.jpg",
        datetime(2026, 12, 18, 11, 42, tzinfo=CHILE),
        "Vigas del eje B a +6,0 montadas, falta torque",
    ),
    "IWP-113": (
        "prearmado-arriostramientos-eje-c.jpg",
        datetime(2026, 12, 18, 16, 5, tzinfo=CHILE),
        "Prearmado eje C listo, partimos con el izaje",
    ),
    "IWP-121": (
        "chancador-ch201-montaje-base.jpg",
        datetime(2026, 12, 17, 10, 21, tzinfo=CHILE),
        "Chancador CH-201 sobre su base",
    ),
    "IWP-122": (
        "correa-cv101-polines.jpg",
        datetime(2026, 12, 18, 9, 37, tzinfo=CHILE),
        "Polines del tramo 1 de la CV-101 instalados",
    ),
    "IWP-131": (
        "bandejas-electricas-chancado.jpg",
        datetime(2026, 12, 18, 14, 2, tzinfo=CHILE),
        "Bandejas del chancado montadas en el tramo norte",
    ),
    "IWP-212": (
        "grating-barandas-plataforma.jpg",
        datetime(2026, 12, 15, 12, 30, tzinfo=CHILE),
        "Grating de la plataforma de molienda instalado",
    ),
    "IWP-221": (
        "bombas-pulpa-bp01-bp04.jpg",
        datetime(2026, 12, 16, 15, 18, tzinfo=CHILE),
        "Bombas BP-01 a BP-04 en sus bases",
    ),
    "IWP-223": (
        "piping-agua-proceso-rack.jpg",
        datetime(2026, 12, 18, 16, 46, tzinfo=CHILE),
        "Piping de agua de proceso en el rack",
    ),
}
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


def _capataz_de_dia(db: Session, iwp: Iwp) -> int | None:
    return db.scalar(
        select(CuadrillaTurno.capataz_id)
        .join(Turno, Turno.id == CuadrillaTurno.turno_id)
        .where(CuadrillaTurno.cuadrilla_id == iwp.cuadrilla_id, Turno.codigo == "D")
        .limit(1)
    )


def _reporte_con_foto(
    db: Session, proyecto: Proyecto, iwp: Iwp, cambios: list[tuple[str, Decimal, Decimal]]
) -> Reporte | None:
    """Reporte ya procesado del capataz de día, con su foto copiada a la carpeta de evidencia."""
    archivo, cuando, texto = REPORTE_CON_FOTO[iwp.codigo]
    capataz = _capataz_de_dia(db, iwp)
    if capataz is None or not (FOTOS_DEMO / archivo).is_file():
        return None
    mensaje = f"Anoté el avance de {iwp.codigo}. Queda para revisión de oficina técnica."
    reporte = Reporte(
        proyecto_id=proyecto.id,
        persona_id=capataz,
        cuadrilla_id=iwp.cuadrilla_id,
        id_cliente=f"semilla-{iwp.codigo}",
        canal="app",
        texto=texto,
        respuesta=mensaje,
        estado=EstadoReporte.PROCESADO,
        recibido_en=cuando,
        resultado={
            "modo": "semilla",
            "mensaje": mensaje,
            "avances": [
                {
                    "iwp": iwp.codigo,
                    "tarea": iwp.nombre,
                    "sub_etapa_nombre": nombre,
                    "avance_anterior": str(antes),
                    "avance": str(despues),
                    "a_revision": False,
                }
                for nombre, antes, despues in cambios
            ],
            "evidencia_faltante": [],
            "causa_nombre": None,
            "alternativas": [],
            "respuestas_rapidas": [],
        },
    )
    db.add(reporte)
    db.flush()
    relativa = Path(str(proyecto.id)) / str(reporte.id) / f"{uuid.uuid4().hex}.jpg"
    destino = Path(get_settings().evidencia_dir) / relativa
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(FOTOS_DEMO / archivo, destino)
    db.add(
        Adjunto(
            reporte_id=reporte.id,
            tipo=TipoAdjunto.FOTO,
            ruta=relativa.as_posix(),
            nombre=archivo,
            creado_en=cuando,
        )
    )
    db.flush()
    return reporte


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
            con_foto = diciembre and iwp.codigo in REPORTE_CON_FOTO
            # El avance con foto lleva la fecha del reporte que lo respalda.
            dia = REPORTE_CON_FOTO[iwp.codigo][1].date() if con_foto else fecha
            nuevos: list[AvancePropuesto] = []
            cambios: list[tuple[str, Decimal, Decimal]] = []
            for orden, nombre, avance in _por_sub_etapa(global_, pesos):
                if avance == 0 or anterior.get(orden) == avance:
                    continue
                cambios.append((nombre, anterior.get(orden, Decimal(0)), avance))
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
                nuevos.append(
                    AvancePropuesto(
                        proyecto_id=proyecto.id,
                        iwp_id=iwp.id,
                        sub_etapa_orden=orden,
                        fecha=dia,
                        avance=avance,
                        confianza=confianza,
                        documento_presente=documento,
                        explicacion=EXPLICACION.get(iwp.codigo) if diciembre else None,
                        estado=estado,
                    )
                )
            reporte = _reporte_con_foto(db, proyecto, iwp, cambios) if con_foto and nuevos else None
            for avance_propuesto in nuevos:
                avance_propuesto.reporte_id = reporte.id if reporte else None
                db.add(avance_propuesto)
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
        if corte == CORTES[-1]:
            edp = _rechazado_y_corregido(db, edp)
        aprobar_edp(db, edp)
    armar_edp(db, contrato, CORTE_ACTUAL)


def _rechazado_y_corregido(db: Session, edp: Edp) -> Edp:
    """Historia para la memoria del mandante (add-edp-review 3.4): el mandante rechaza en el EDP 2
    una partida a la que le falta el protocolo, oficina técnica corrige en una revisión y el
    mandante la aprueba. El EDP 3 marca después el riesgo en las partidas sin documento."""
    faltantes = [
        (linea, d["documento_faltante"])
        for linea in edp.lineas
        for d in linea.detalle
        if d.get("documento_faltante")
    ]
    if not faltantes:
        return edp
    # De preferencia un protocolo: es el caso del guion de la demo.
    linea, documento = next((f for f in faltantes if "protocolo" in f[1].lower()), faltantes[0])
    comentario = f"Falta el {documento[0].lower()}{documento[1:]}. Sin ese documento no la apruebo."
    decidir_partida(db, edp, linea, DecisionMandante.RECHAZADA, comentario)
    devolver_edp(db, edp)
    revision = crear_revision(db, edp, persona_id=None)
    while (
        pendiente := next((x for x in revision.lineas if x.requiere_revision), None)
    ) is not None:
        revision = decidir_linea(db, revision, pendiente, "validar", persona_id=None)
    return enviar_edp(db, revision, persona_id=None)


def reiniciar_estado_de_pago(db: Session, proyecto: Proyecto) -> None:
    """Borra EDP, avances y reportes del proyecto, para volver a la historia de la demo."""
    db.execute(delete(Edp).where(Edp.proyecto_id == proyecto.id))
    db.execute(delete(AvancePropuesto).where(AvancePropuesto.proyecto_id == proyecto.id))
    db.execute(delete(Reporte).where(Reporte.proyecto_id == proyecto.id))
    db.flush()
    # Las fotos de los reportes borrados (los de la semilla y los que se mandaron en la demo).
    shutil.rmtree(Path(get_settings().evidencia_dir) / str(proyecto.id), ignore_errors=True)
