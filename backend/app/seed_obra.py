"""Obra ficticia de la demo: montaje industrial (change add-master-data, tareas 1.5 y 2.1).

Empresas, contrato, itemizado con BMP, turnos, cuadrillas con capataz por turno, AWP,
causas de no avance, días no laborables y plantillas de BMP estándar. Todo es ficticio
(repositorio público). Es idempotente: solo agrega lo que falta.
"""

from datetime import date, time
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.maestros.bmp import BmpGuardar, guardar_version, ultima_version
from app.models import (
    CausaNoAvance,
    Contrato,
    Cuadrilla,
    CuadrillaTurno,
    Cwa,
    Cwp,
    DiaNoLaborable,
    Empresa,
    Iwp,
    Partida,
    Perfil,
    Persona,
    PlantillaBmp,
    Proyecto,
    Rol,
    Turno,
)
from app.seed_edp import sembrar_estado_de_pago

INICIO_OBRA = date(2026, 10, 5)

# (rut, razón social, tipo)
EMPRESAS = [
    ("77777777-7", "Minera Cordillera Sur SpA (ficticia)", "mandante"),
    ("88888888-8", "Montajes del Pacífico Ltda. (ficticia)", "constructora"),
    ("99999999-9", "Andamios del Norte Ltda. (ficticia)", "subcontrato"),
    ("66666666-6", "Cobre Altiplano SpA (ficticia)", "mandante"),
]
MANDANTE_DE = {"PCS": "77777777-7", "ACN": "66666666-6"}

TURNOS = [("D", "Turno día", time(8), time(20)), ("N", "Turno noche", time(20), time(8))]

CAUSAS = [
    ("clima", "Clima"),
    ("materiales", "Falta de materiales"),
    ("planos", "Planos o ingeniería"),
    ("permisos", "Permisos"),
    ("equipos", "Equipos o grúa"),
    ("otra", "Otra causa"),
]

DIAS_NO_LABORABLES = [
    (date(2026, 12, 8), "Inmaculada Concepción"),
    (date(2026, 12, 25), "Navidad"),
    (date(2027, 1, 1), "Año Nuevo"),
]

CONTRATO = {
    "codigo": "CT-PCS-001",
    "nombre": "Montaje electromecánico Planta Concentradora Sur",
    "tipo": "precio_unitario",
    "moneda": "CLP",
    "retencion_pct": Decimal(5),
    "anticipo_pct": Decimal(10),
    "amortizacion_pct": Decimal(10),
    "reajuste": "uf",
    "periodicidad": "mensual",
    "dia_corte": 25,
}


def _etapa(
    nombre: str,
    fisico: float,
    pago: float,
    detalle: str,
    documento: str | None = None,
    sin_documento: float | None = None,
    criterio: str | None = None,
) -> dict[str, Any]:
    texto = detalle.lower()
    evidencia = [e for e, clave in (("foto", "foto"), ("video", "video")) if clave in texto]
    if documento or any(p in texto for p in ("protocolo", "acta", "reporte", "registro", "guía")):
        evidencia.append("documento")
    return {
        "nombre": nombre,
        "criterio": criterio,
        "pct_fisico": fisico,
        "pct_pago": pago,
        "evidencia": evidencia,
        "evidencia_detalle": detalle,
        "documento_exigido": documento,
        "pct_pago_sin_documento": sin_documento,
    }


ESTRUCTURA = [
    _etapa(
        "Recepción y verificación en terreno",
        10,
        10,
        "Foto de marcas y guía de despacho",
        criterio="Piezas en terreno con marcas legibles y guía de despacho",
    ),
    _etapa("Prearmado", 15, 15, "Foto", criterio="Piezas ensambladas en piso antes de izar"),
    _etapa(
        "Izaje y montaje",
        40,
        40,
        "Foto o video",
        criterio="Piezas izadas, apoyadas en su posición y con pernos provisorios",
    ),
    _etapa(
        "Alineamiento, nivelación y aplomado",
        15,
        15,
        "Protocolo topográfico",
        "Protocolo topográfico",
        50,
        criterio="Estructura aplomada, con protocolo topográfico",
    ),
    _etapa(
        "Apernado y torque",
        15,
        15,
        "Protocolo de torque firmado",
        "Protocolo de torque firmado",
        70,
        criterio="Pernos definitivos con torque y protocolo firmado",
    ),
    _etapa(
        "Punch list y entrega a ITO",
        5,
        5,
        "Protocolo de entrega firmado",
        "Protocolo de entrega firmado",
        0,
        criterio="Observaciones cerradas y protocolo de entrega firmado",
    ),
]
GRATING = [
    _etapa("Instalación de grating y barandas", 80, 80, "Foto"),
    _etapa("Fijación final y entrega", 20, 20, "Foto"),
]
CORREA = [
    _etapa("Estructura soporte (stringers)", 30, 30, "Foto"),
    _etapa("Polines y poleas", 30, 30, "Foto"),
    _etapa(
        "Instalación de cinta y vulcanizado",
        30,
        30,
        "Foto y registro de vulcanizado",
        "Registro de vulcanizado",
        50,
    ),
    _etapa(
        "Alineamiento y prueba en vacío",
        10,
        10,
        "Protocolo de alineamiento",
        "Protocolo de alineamiento",
        0,
    ),
]
CHANCADOR = [
    _etapa("Recepción del equipo", 10, 10, "Foto y acta de recepción", "Acta de recepción", 0),
    _etapa(
        "Montaje de base y grout", 30, 30, "Foto y protocolo de grout", "Protocolo de grout", 50
    ),
    _etapa("Montaje del equipo", 40, 40, "Foto o video"),
    _etapa(
        "Alineamiento de accionamiento",
        20,
        20,
        "Protocolo de alineamiento láser",
        "Protocolo de alineamiento láser",
        0,
    ),
]
EQUIPOS = [
    _etapa("Posicionamiento sobre fundación", 40, 40, "Foto"),
    _etapa("Nivelación y grout", 30, 30, "Foto"),
    _etapa(
        "Alineamiento motor-bomba",
        30,
        30,
        "Protocolo de alineamiento",
        "Protocolo de alineamiento",
        0,
    ),
]
PIPING = [
    _etapa("Prefabricación de spools", 30, 30, "Foto"),
    _etapa("Montaje de spools y soportes", 50, 50, "Foto"),
    _etapa("Soldadura de terreno y END", 20, 20, "Reporte de END", "Reporte de END", 0),
]
PRUEBA_HIDRO = [
    _etapa("Preparación y llenado", 40, 0, "Foto"),
    _etapa(
        "Prueba y acta firmada",
        60,
        100,
        "Acta firmada por ITO",
        "Acta de prueba firmada por ITO",
        0,
    ),
]
BANDEJAS = [
    _etapa("Soportación", 40, 40, "Foto"),
    _etapa("Montaje de bandeja", 60, 60, "Foto"),
]
OBRAS_CIVILES = [
    _etapa("Excavación y emplantillado", 15, 15, "Foto"),
    _etapa(
        "Moldaje y enfierradura",
        35,
        35,
        "Foto y protocolo de liberación",
        "Protocolo de liberación de enfierradura",
        50,
    ),
    _etapa("Hormigonado", 40, 40, "Foto y guía de despacho", "Guía de despacho de hormigón", 70),
    _etapa("Descimbre y entrega", 10, 10, "Ensayo de probetas", "Informe de ensayo de probetas", 0),
]

# (código, nombre, unidad, criterio, sub-etapas)
PLANTILLAS = [
    (
        "estructura_metalica",
        "Estructura metálica",
        "t",
        "Peso teórico por marca según lista de piezas de fabricación",
        ESTRUCTURA,
    ),
    ("piping", "Piping", "m", "Metro lineal según isométricos", PIPING),
    ("electrico", "Eléctrico (bandejas y canalizaciones)", "m", "Metro lineal instalado", BANDEJAS),
    ("equipos", "Equipos mecánicos", "un", "Unidad montada", EQUIPOS),
    (
        "obras_civiles",
        "Obras civiles (hormigón)",
        "m3",
        "Metros cúbicos de hormigón colocado según planos",
        OBRAS_CIVILES,
    ),
]

# (código, descripción, unidad, cantidad, precio unitario, criterio de medición, sub-etapas)
PARTIDAS = [
    (
        "E-01",
        "Montaje de estructura metálica",
        "t",
        1000,
        1_850_000,
        "Peso teórico por marca según lista de piezas de fabricación",
        ESTRUCTURA,
    ),
    (
        "E-02",
        "Montaje de grating y barandas",
        "m2",
        2400,
        38_000,
        "m2 instalados según plano de plataformas",
        GRATING,
    ),
    (
        "M-01",
        "Montaje de correa transportadora CV-101",
        "m",
        420,
        410_000,
        "Metro lineal de correa medido en eje",
        CORREA,
    ),
    (
        "M-02",
        "Montaje chancador secundario CH-201",
        "gl",
        1,
        640_000_000,
        "Global por hitos de la tabla de la BMP",
        CHANCADOR,
    ),
    ("M-03", "Montaje de bombas de pulpa", "un", 8, 14_500_000, "Unidad montada", EQUIPOS),
    (
        "P-01",
        'Piping acero carbono 6" a 12"',
        "m",
        3200,
        168_000,
        "Metro lineal según isométricos",
        PIPING,
    ),
    (
        "P-02",
        "Prueba hidrostática sistema de agua de proceso",
        "gl",
        1,
        95_000_000,
        "Se paga 100 % con el acta de prueba firmada por ITO",
        PRUEBA_HIDRO,
    ),
    (
        "EL-01",
        "Montaje de bandejas portaconductores",
        "m",
        1800,
        52_000,
        "Metro lineal instalado",
        BANDEJAS,
    ),
]

# Capataces ficticios sin usuario de ingreso (reportan por teléfono): (nombre, correo, teléfono).
CAPATACES = {
    "capataz.dia@pcs.example": ("Jorge Castillo", "+56 9 5555 0101"),
    "capataz.noche@pcs.example": ("Luis Pizarro", "+56 9 5555 0111"),
    "capataz.c2.dia@pcs.example": ("Pedro Soto", "+56 9 5555 0102"),
    "capataz.c2.noche@pcs.example": ("Cristián Vega", "+56 9 5555 0112"),
    "capataz.c3.dia@pcs.example": ("Luis Rojas", "+56 9 5555 0103"),
    "capataz.c4.dia@pcs.example": ("Ana Muñoz", "+56 9 5555 0104"),
    "capataz.c4.noche@pcs.example": ("Patricia Lagos", "+56 9 5555 0114"),
}

# (código, nombre, especialidad, [(turno, correo del capataz, dotación)])
CUADRILLAS = [
    (
        "C1",
        "Estructuras A",
        "Estructuras",
        [("D", "capataz.dia@pcs.example", 14), ("N", "capataz.noche@pcs.example", 10)],
    ),
    (
        "C2",
        "Estructuras B",
        "Estructuras",
        [("D", "capataz.c2.dia@pcs.example", 14), ("N", "capataz.c2.noche@pcs.example", 10)],
    ),
    ("C3", "Mecánica", "Mecánica", [("D", "capataz.c3.dia@pcs.example", 12)]),
    (
        "C4",
        "Piping y eléctrico",
        "Piping",
        [("D", "capataz.c4.dia@pcs.example", 12), ("N", "capataz.c4.noche@pcs.example", 8)],
    ),
]

CWAS = [("CWA-100", "Área 100, chancado secundario"), ("CWA-200", "Área 200, molienda y bombeo")]
CWPS = [
    ("CWP-110", "CWA-100", "Estructura metálica chancado"),
    ("CWP-120", "CWA-100", "Mecánica chancado"),
    ("CWP-130", "CWA-100", "Eléctrico chancado"),
    ("CWP-210", "CWA-200", "Estructura metálica molienda"),
    ("CWP-220", "CWA-200", "Mecánica y piping molienda"),
    ("CWP-230", "CWA-200", "Eléctrico molienda"),
]
# (código, CWP, nombre, partida, cantidad, cuadrilla)
IWPS = [
    ("IWP-111", "CWP-110", "Columnas y vigas eje A, nivel 0 a +6,0", "E-01", 120, "C1"),
    ("IWP-112", "CWP-110", "Vigas eje B, nivel +6,0", "E-01", 140, "C1"),
    ("IWP-113", "CWP-110", "Arriostramientos y vigas eje C", "E-01", 140, "C1"),
    ("IWP-114", "CWP-110", "Grating y barandas plataformas chancado", "E-02", 1000, "C1"),
    ("IWP-121", "CWP-120", "Chancador secundario CH-201", "M-02", 1, "C3"),
    ("IWP-122", "CWP-120", "Correa CV-101 tramo 1 (0 a 210 m)", "M-01", 210, "C3"),
    ("IWP-123", "CWP-120", "Correa CV-101 tramo 2 (210 a 420 m)", "M-01", 210, "C3"),
    ("IWP-131", "CWP-130", "Bandejas chancado", "EL-01", 800, "C4"),
    ("IWP-211", "CWP-210", "Estructura soporte molinos, ejes 1 a 3", "E-01", 200, "C2"),
    ("IWP-212", "CWP-210", "Estructura soporte molinos, ejes 4 a 6", "E-01", 200, "C2"),
    ("IWP-213", "CWP-210", "Pipe rack PR-01", "E-01", 200, "C2"),
    ("IWP-214", "CWP-210", "Grating y barandas plataformas molienda", "E-02", 1400, "C2"),
    ("IWP-221", "CWP-220", "Bombas de pulpa BP-01 a BP-04", "M-03", 4, "C3"),
    ("IWP-222", "CWP-220", "Bombas de pulpa BP-05 a BP-08", "M-03", 4, "C3"),
    ("IWP-223", "CWP-220", "Piping agua de proceso, líneas 100 a 140", "P-01", 1600, "C4"),
    ("IWP-224", "CWP-220", "Piping pulpa, líneas 200 a 260", "P-01", 1600, "C4"),
    ("IWP-225", "CWP-220", "Prueba hidrostática agua de proceso", "P-02", 1, "C4"),
    ("IWP-231", "CWP-230", "Bandejas molienda", "EL-01", 1000, "C4"),
]


def _obtener(db: Session, modelo: Any, filtros: dict[str, Any], **valores: Any) -> Any:
    """Busca por `filtros`; si no existe, lo crea con filtros + valores."""
    registro = db.scalar(select(modelo).filter_by(**filtros))
    if registro is None:
        registro = modelo(**filtros, **valores)
        db.add(registro)
        db.flush()
    return registro


def sembrar_plantillas(db: Session) -> None:
    for codigo, nombre, unidad, criterio, sub_etapas in PLANTILLAS:
        _obtener(
            db,
            PlantillaBmp,
            {"codigo": codigo},
            nombre=nombre,
            unidad=unidad,
            criterio_medicion=criterio,
            sub_etapas=sub_etapas,
        )


def _sembrar_catalogos(db: Session, proyecto: Proyecto) -> dict[str, Turno]:
    turnos = {
        codigo: _obtener(
            db,
            Turno,
            {"proyecto_id": proyecto.id, "codigo": codigo},
            nombre=nombre,
            inicio=inicio,
            fin=fin,
        )
        for codigo, nombre, inicio, fin in TURNOS
    }
    for codigo, nombre in CAUSAS:
        _obtener(db, CausaNoAvance, {"proyecto_id": proyecto.id, "codigo": codigo}, nombre=nombre)
    return turnos


def _capataz(db: Session, correo: str, proyecto: Proyecto, rol_capataz: Rol) -> Persona:
    nombre, telefono = CAPATACES[correo]
    persona = _obtener(db, Persona, {"correo": correo}, nombre=nombre)
    if persona.telefono is None:
        persona.telefono = telefono
    _obtener(
        db,
        Perfil,
        {"persona_id": persona.id, "proyecto_id": proyecto.id, "rol_id": rol_capataz.id},
    )
    return persona


def sembrar_obra(db: Session, proyectos: dict[str, Proyecto], roles: dict[str, Rol]) -> None:
    sembrar_plantillas(db)
    empresas = {
        rut: _obtener(db, Empresa, {"rut": rut}, razon_social=razon, tipo=tipo)
        for rut, razon, tipo in EMPRESAS
    }
    turnos_por_proyecto = {}
    for codigo, proyecto in proyectos.items():
        if proyecto.mandante_id is None and codigo in MANDANTE_DE:
            proyecto.mandante_id = empresas[MANDANTE_DE[codigo]].id
        turnos_por_proyecto[codigo] = _sembrar_catalogos(db, proyecto)

    # Cada persona con rol mandante queda en la empresa mandante de su proyecto (RF-ROL-05).
    for proyecto in proyectos.values():
        if proyecto.mandante_id is None:
            continue
        mandantes = db.scalars(
            select(Persona)
            .join(Perfil, Perfil.persona_id == Persona.id)
            .where(
                Perfil.proyecto_id == proyecto.id,
                Perfil.rol_id == roles["mandante"].id,
                Persona.empresa_id.is_(None),
            )
        )
        for persona in mandantes:
            persona.empresa_id = proyecto.mandante_id

    pcs = proyectos["PCS"]
    pcs.inicio = pcs.inicio or INICIO_OBRA
    pcs.termino = pcs.termino or date(2027, 3, 26)
    turnos = turnos_por_proyecto["PCS"]
    for fecha, motivo in DIAS_NO_LABORABLES:
        _obtener(db, DiaNoLaborable, {"proyecto_id": pcs.id, "fecha": fecha}, motivo=motivo)

    datos_contrato = {k: v for k, v in CONTRATO.items() if k != "codigo"}
    contrato = _obtener(
        db,
        Contrato,
        {"proyecto_id": pcs.id, "codigo": CONTRATO["codigo"]},
        mandante_id=empresas[MANDANTE_DE["PCS"]].id,
        **datos_contrato,
    )
    partidas: dict[str, Partida] = {}
    for codigo, descripcion, unidad, cantidad, precio, criterio, sub_etapas in PARTIDAS:
        partida = _obtener(
            db,
            Partida,
            {"contrato_id": contrato.id, "codigo": codigo},
            proyecto_id=pcs.id,
            descripcion=descripcion,
            unidad=unidad,
            cantidad=Decimal(cantidad),
            precio_unitario=Decimal(precio),
        )
        partidas[codigo] = partida
        if ultima_version(db, partida.id) is None:
            datos = BmpGuardar.model_validate(
                {
                    "criterio_medicion": criterio,
                    "unidad": unidad,
                    "vigente_desde": INICIO_OBRA,
                    "sub_etapas": sub_etapas,
                }
            )
            guardar_version(db, partida, datos, persona_id=None)

    cuadrillas: dict[str, Cuadrilla] = {}
    for codigo, nombre, especialidad, asignaciones in CUADRILLAS:
        cuadrilla = _obtener(
            db,
            Cuadrilla,
            {"proyecto_id": pcs.id, "codigo": codigo},
            nombre=nombre,
            especialidad=especialidad,
        )
        cuadrillas[codigo] = cuadrilla
        for turno, correo, dotacion in asignaciones:
            capataz = _capataz(db, correo, pcs, roles["capataz"])
            _obtener(
                db,
                CuadrillaTurno,
                {"cuadrilla_id": cuadrilla.id, "turno_id": turnos[turno].id},
                proyecto_id=pcs.id,
                capataz_id=capataz.id,
                dotacion=dotacion,
            )

    cwas = {
        codigo: _obtener(db, Cwa, {"proyecto_id": pcs.id, "codigo": codigo}, nombre=nombre)
        for codigo, nombre in CWAS
    }
    cwps = {
        codigo: _obtener(
            db,
            Cwp,
            {"proyecto_id": pcs.id, "codigo": codigo},
            cwa_id=cwas[cwa].id,
            nombre=nombre,
        )
        for codigo, cwa, nombre in CWPS
    }
    for codigo, cwp, nombre, partida, cantidad, cuadrilla in IWPS:
        _obtener(
            db,
            Iwp,
            {"proyecto_id": pcs.id, "codigo": codigo},
            cwp_id=cwps[cwp].id,
            nombre=nombre,
            partida_id=partidas[partida].id,
            cuadrilla_id=cuadrillas[cuadrilla].id,
            cantidad=Decimal(cantidad),
        )
    sembrar_estado_de_pago(db, pcs, contrato)
