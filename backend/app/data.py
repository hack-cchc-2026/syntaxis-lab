"""Datos sintéticos de la demo: proyecto de montaje industrial ficticio.

Todo lo que hay aquí es inventado (empresas, personas, teléfonos, precios, UF).
"""
from __future__ import annotations

from datetime import date, timedelta

HOY = date(2026, 12, 19)
INICIO = date(2026, 10, 5)

PROYECTO = {
    "nombre": "Planta Concentradora Sur, montaje electromecánico",
    "codigo": "PCS-2026",
    "mandante": "Minera Cordillera Sur SpA (ficticia)",
    "constructora": "Montajes del Pacífico Ltda. (ficticia)",
    "contrato": "Contrato N° 4500-118 (precios unitarios y una partida a suma alzada)",
    "inicio": INICIO.isoformat(),
    "termino_contractual": date(2027, 3, 26).isoformat(),
    "hoy": HOY.isoformat(),
    "corte_dia": 25,
    "retencion_pct": 0.05,
    "anticipo_pct": 0.10,
    "uf_base": 40610.0,  # sintético
    "uf_corte": 41035.0,  # sintético
    "multa_diaria": 7_500_000,
    "gg_diarios": 6_500_000,
    "factoring_mensual": 0.015,
}

# Base de medición y pago (BMP) por partida: etapas con % de crédito y evidencia exigida
PARTIDAS = [
    {
        "codigo": "E-01", "descripcion": "Montaje de estructura metálica", "unidad": "t",
        "cantidad": 1000, "precio": 1_850_000, "tipo": "precio_unitario", "pago": "avance",
        "medicion": "Peso teórico por marca según lista de piezas de fabricación",
        "etapas": [
            ["Recepción y verificación en terreno", 10, "Foto de marcas y guía de despacho"],
            ["Prearmado", 15, "Foto"],
            ["Izaje y montaje", 40, "Foto o video"],
            ["Alineamiento, nivelación y aplomado", 15, "Protocolo topográfico"],
            ["Apernado y torque", 15, "Protocolo de torque firmado"],
            ["Punch list y entrega a ITO", 5, "Protocolo de entrega firmado"],
        ],
    },
    {
        "codigo": "E-02", "descripcion": "Montaje de grating y barandas", "unidad": "m2",
        "cantidad": 2400, "precio": 38_000, "tipo": "precio_unitario", "pago": "avance",
        "medicion": "m2 instalados según plano de plataformas",
        "etapas": [["Instalación de grating y barandas", 80, "Foto"], ["Fijación final y entrega", 20, "Foto"]],
    },
    {
        "codigo": "M-01", "descripcion": "Montaje de correa transportadora CV-101", "unidad": "m",
        "cantidad": 420, "precio": 410_000, "tipo": "precio_unitario", "pago": "avance",
        "medicion": "Metro lineal de correa medido en eje",
        "etapas": [
            ["Estructura soporte (stringers)", 30, "Foto"],
            ["Polines y poleas", 30, "Foto"],
            ["Instalación de cinta y vulcanizado", 30, "Foto y registro de vulcanizado"],
            ["Alineamiento y prueba en vacío", 10, "Protocolo de alineamiento"],
        ],
    },
    {
        "codigo": "M-02", "descripcion": "Montaje chancador secundario CH-201", "unidad": "gl",
        "cantidad": 1, "precio": 640_000_000, "tipo": "suma_alzada", "pago": "avance",
        "medicion": "Global por hitos de la tabla de la BMP",
        "etapas": [
            ["Recepción del equipo", 10, "Foto y acta de recepción"],
            ["Montaje de base y grout", 30, "Foto y protocolo de grout"],
            ["Montaje del equipo", 40, "Foto o video"],
            ["Alineamiento de accionamiento", 20, "Protocolo de alineamiento láser"],
        ],
    },
    {
        "codigo": "M-03", "descripcion": "Montaje de bombas de pulpa", "unidad": "un",
        "cantidad": 8, "precio": 14_500_000, "tipo": "precio_unitario", "pago": "avance",
        "medicion": "Unidad montada",
        "etapas": [
            ["Posicionamiento sobre fundación", 40, "Foto"],
            ["Nivelación y grout", 30, "Foto"],
            ["Alineamiento motor-bomba", 30, "Protocolo de alineamiento"],
        ],
    },
    {
        "codigo": "P-01", "descripcion": "Piping acero carbono 6\" a 12\"", "unidad": "m",
        "cantidad": 3200, "precio": 168_000, "tipo": "precio_unitario", "pago": "avance",
        "medicion": "Metro lineal según isométricos",
        "etapas": [
            ["Prefabricación de spools", 30, "Foto"],
            ["Montaje de spools y soportes", 50, "Foto"],
            ["Soldadura de terreno y END", 20, "Reporte de END"],
        ],
    },
    {
        "codigo": "P-02", "descripcion": "Prueba hidrostática sistema de agua de proceso", "unidad": "gl",
        "cantidad": 1, "precio": 95_000_000, "tipo": "suma_alzada", "pago": "hito",
        "medicion": "Se paga 100% con el acta de prueba firmada por ITO",
        "etapas": [["Preparación y llenado", 0, "Foto"], ["Prueba y acta firmada", 100, "Acta firmada por ITO"]],
    },
    {
        "codigo": "EL-01", "descripcion": "Montaje de bandejas portaconductores", "unidad": "m",
        "cantidad": 1800, "precio": 52_000, "tipo": "precio_unitario", "pago": "avance",
        "medicion": "Metro lineal instalado",
        "etapas": [["Soportación", 40, "Foto"], ["Montaje de bandeja", 60, "Foto"]],
    },
]

# Las cuadrillas trabajan por turnos (sistema 7x7). Cada turno tiene su capataz y su teléfono.
TURNOS = {
    "D": {"nombre": "Turno día", "horario": "08:00 a 20:00"},
    "N": {"nombre": "Turno noche", "horario": "20:00 a 08:00"},
}
RESTRICCIONES_TURNO = [
    "Los izajes y montajes en altura con grúa solo se hacen en turno día (izaje crítico, luz natural y señalero).",
    "En turno noche se hacen prearmado, apernado y torque, soldadura en piso, soportación y tareas bajo techo.",
]

CUADRILLAS = [
    {"id": "C1", "nombre": "Estructuras A", "especialidad": "Estructuras", "frentes": ["CWA-100"], "lag": 2,
     "turnos": [{"id": "D", "capataz": "Juan Pérez", "telefono": "+56 9 5555 0101", "personas": 14},
                {"id": "N", "capataz": "Marcelo Díaz", "telefono": "+56 9 5555 0111", "personas": 10}]},
    {"id": "C2", "nombre": "Estructuras B", "especialidad": "Estructuras", "frentes": ["CWA-200"], "lag": 3,
     "turnos": [{"id": "D", "capataz": "Pedro Soto", "telefono": "+56 9 5555 0102", "personas": 14},
                {"id": "N", "capataz": "Cristián Vega", "telefono": "+56 9 5555 0112", "personas": 10}]},
    {"id": "C3", "nombre": "Mecánica", "especialidad": "Mecánica", "frentes": ["CWA-100", "CWA-200"], "lag": 12,
     "turnos": [{"id": "D", "capataz": "Luis Rojas", "telefono": "+56 9 5555 0103", "personas": 12}]},
    {"id": "C4", "nombre": "Piping y eléctrico", "especialidad": "Piping", "frentes": ["CWA-100", "CWA-200"], "lag": 4,
     "turnos": [{"id": "D", "capataz": "Ana Muñoz", "telefono": "+56 9 5555 0104", "personas": 12},
                {"id": "N", "capataz": "Patricia Lagos", "telefono": "+56 9 5555 0114", "personas": 8}]},
]

CWAS = [
    {"id": "CWA-100", "nombre": "Área 100, chancado secundario"},
    {"id": "CWA-200", "nombre": "Área 200, molienda y bombeo"},
]

CWPS = [
    {"id": "CWP-110", "cwa": "CWA-100", "nombre": "Estructura metálica chancado"},
    {"id": "CWP-120", "cwa": "CWA-100", "nombre": "Mecánica chancado"},
    {"id": "CWP-130", "cwa": "CWA-100", "nombre": "Eléctrico chancado"},
    {"id": "CWP-210", "cwa": "CWA-200", "nombre": "Estructura metálica molienda"},
    {"id": "CWP-220", "cwa": "CWA-200", "nombre": "Mecánica y piping molienda"},
    {"id": "CWP-230", "cwa": "CWA-200", "nombre": "Eléctrico molienda"},
]

# id, cwp, nombre, partida, cantidad, cuadrilla, semana inicio (desde INICIO), duración en semanas
IWPS = [
    ("IWP-111", "CWP-110", "Columnas y vigas eje A, nivel 0 a +6,0", "E-01", 120, "C1", 0, 5),
    ("IWP-112", "CWP-110", "Vigas eje B, nivel +6,0", "E-01", 140, "C1", 4, 7),
    ("IWP-113", "CWP-110", "Arriostramientos y vigas eje C", "E-01", 140, "C1", 9, 7),
    ("IWP-114", "CWP-110", "Grating y barandas plataformas chancado", "E-02", 1000, "C1", 12, 6),
    ("IWP-121", "CWP-120", "Chancador secundario CH-201", "M-02", 1, "C3", 3, 12),
    ("IWP-122", "CWP-120", "Correa CV-101 tramo 1 (0 a 210 m)", "M-01", 210, "C3", 5, 7),
    ("IWP-123", "CWP-120", "Correa CV-101 tramo 2 (210 a 420 m)", "M-01", 210, "C3", 11, 7),
    ("IWP-131", "CWP-130", "Bandejas chancado", "EL-01", 800, "C4", 8, 8),
    ("IWP-211", "CWP-210", "Estructura soporte molinos, ejes 1 a 3", "E-01", 200, "C2", 0, 7),
    ("IWP-212", "CWP-210", "Estructura soporte molinos, ejes 4 a 6", "E-01", 200, "C2", 6, 7),
    ("IWP-213", "CWP-210", "Pipe rack PR-01", "E-01", 200, "C2", 11, 7),
    ("IWP-214", "CWP-210", "Grating y barandas plataformas molienda", "E-02", 1400, "C2", 15, 6),
    ("IWP-221", "CWP-220", "Bombas de pulpa BP-01 a BP-04", "M-03", 4, "C3", 7, 6),
    ("IWP-222", "CWP-220", "Bombas de pulpa BP-05 a BP-08", "M-03", 4, "C3", 13, 6),
    ("IWP-223", "CWP-220", "Piping agua de proceso, líneas 100 a 140", "P-01", 1600, "C4", 3, 9),
    ("IWP-224", "CWP-220", "Piping pulpa, líneas 200 a 260", "P-01", 1600, "C4", 10, 9),
    ("IWP-225", "CWP-220", "Prueba hidrostática agua de proceso", "P-02", 1, "C4", 14, 3),
    ("IWP-231", "CWP-230", "Bandejas molienda", "EL-01", 1000, "C4", 14, 7),
]

# Criterios de aceptación visibles por etapa (lo que el agente compara con la foto)
CRITERIOS = {
    "Recepción y verificación en terreno": "Piezas en terreno con marcas legibles y guía de despacho",
    "Prearmado": "Piezas ensambladas en piso antes de izar",
    "Izaje y montaje": "Piezas izadas, apoyadas en su posición y con pernos provisorios",
    "Alineamiento, nivelación y aplomado": "Estructura aplomada, con protocolo topográfico",
    "Apernado y torque": "Pernos definitivos con torque y protocolo firmado",
    "Punch list y entrega a ITO": "Observaciones cerradas y protocolo de entrega firmado",
}

LECCIONES = [
    {"id": "L1", "quien": "Minera Cordillera Sur (mandante)", "fuente": "EDP 1, observado",
     "que": "Observó el EDP 1 porque las partidas de estructura cobradas en etapa de torque no traían protocolo de torque firmado por partida.",
     "impacto": "18 días de atraso en el pago del EDP 1",
     "prevencion": "Adjuntar protocolo de torque firmado por cada IWP cobrado en esa etapa antes de enviar."},
    {"id": "L2", "quien": "Municipalidad de Calama (organismo)", "fuente": "Proyecto anterior PRJ-2024-07",
     "que": "Tardó 30 días en otorgar el permiso de obra menor para la caseta eléctrica.",
     "impacto": "30 días en ruta crítica eléctrica",
     "prevencion": "Ingresar permisos municipales 45 días antes de la fecha programada."},
    {"id": "L3", "quien": "Aceros del Norte (proveedor, ficticio)", "fuente": "Proyecto anterior PRJ-2025-02",
     "que": "Atrasó 12 días la entrega de fierro y pernos de anclaje.",
     "impacto": "12 días de atraso en fundaciones",
     "prevencion": "Pedir confirmación de despacho 15 días antes y tener proveedor alternativo."},
    {"id": "L4", "quien": "Clima en faena", "fuente": "Proyecto anterior PRJ-2025-02",
     "que": "La lluvia detuvo hormigones y montajes en altura durante 3 días.",
     "impacto": "3 días por evento",
     "prevencion": "Reprogramar a tareas bajo techo y adelantar hitos cobrables cuando el pronóstico supera 5 mm."},
    {"id": "L5", "quien": "Minera Cordillera Sur (mandante)", "fuente": "EDP 2, segunda vuelta",
     "que": "Pidió el registro de END de soldaduras de terreno para pagar piping en etapa de soldadura.",
     "impacto": "9 días de atraso en el pago del EDP 2",
     "prevencion": "Adjuntar reporte de END por IWP de piping cobrado en esa etapa."},
]

EDP_ANTERIORES = [
    {"numero": 1, "corte": "2026-10-25", "estado": "Aprobado en 2ª vuelta",
     "observacion": "Faltaban protocolos de torque en estructura", "dias_revision": 18},
    {"numero": 2, "corte": "2026-11-25", "estado": "Aprobado en 2ª vuelta",
     "observacion": "Faltaba reporte de END en piping", "dias_revision": 9},
]

CUMPLIMIENTO = [
    {"id": "D1", "documento": "Certificado F30-1 de la constructora (noviembre)", "estado": "ok"},
    {"id": "D2", "documento": "Certificado F30-1 subcontratista Andamios Norte (ficticio)", "estado": "falta"},
    {"id": "D3", "documento": "Registro de charlas de seguridad semanas 48 a 51", "estado": "ok"},
    {"id": "D4", "documento": "Inspección mensual de andamios y equipos de izaje", "estado": "falta"},
    {"id": "D5", "documento": "Informe mensual de incidentes", "estado": "ok"},
]
RETENCION_POR_DOCUMENTO = 2_500_000  # sintético: el contrato permite retener por documento faltante


def _d(week: int, extra_days: int = 0) -> date:
    return INICIO + timedelta(weeks=week, days=extra_days)


def build_steps() -> list[dict]:
    """Cada step es una etapa de la BMP aplicada a un IWP."""
    partidas = {p["codigo"]: p for p in PARTIDAS}
    steps = []
    for iwp_id, cwp, nombre, cod, qty, crew, w0, dur in IWPS:
        p = partidas[cod]
        etapas = p["etapas"]
        n = len(etapas)
        total_days = dur * 7
        for i, (etapa, pct, evid) in enumerate(etapas):
            s = INICIO + timedelta(weeks=w0, days=round(total_days * i / n))
            e = INICIO + timedelta(weeks=w0, days=round(total_days * (i + 1) / n) - 1)
            steps.append({
                "id": f"{iwp_id}-S{i + 1}",
                "iwp": iwp_id,
                "partida": cod,
                "etapa": etapa,
                "nombre": f"{etapa}, {nombre}",
                "credito_pct": pct,
                "cantidad": qty * pct / 100 if p["pago"] != "hito" else 0,
                "evidencia_exigida": evid,
                "criterio": CRITERIOS.get(etapa, f"{etapa} terminada según plano y BMP"),
                "cuadrilla": crew,
                "inicio": s.isoformat(),
                "fin": e.isoformat(),
                "peso_hh": max(pct, 5),
                "avance": 0.0,
                "historial": [],  # [fecha, avance]
                "docs": [],
            })
    return steps


def planned_progress(step: dict, d: date) -> float:
    s, e = date.fromisoformat(step["inicio"]), date.fromisoformat(step["fin"])
    if d < s:
        return 0.0
    if d >= e:
        return 1.0
    return (d - s).days / max((e - s).days, 1)


def seed_progress(steps: list[dict]) -> None:
    """Avance real precargado: cada cuadrilla va con un retraso (lag) respecto del programa."""
    lags = {c["id"]: c["lag"] for c in CUADRILLAS}
    d = INICIO
    while d <= HOY:
        for st in steps:
            lag = lags[st["cuadrilla"]]
            a = round(planned_progress(st, d - timedelta(days=lag)) * 20) / 20  # pasos de 5%
            if a > st["avance"]:
                st["avance"] = a
                st["historial"].append([d.isoformat(), a])
        d += timedelta(days=7)
    # Documentos ya cargados: protocolos en todo lo terminado antes del EDP 2
    for st in steps:
        if st["avance"] > 0 and any(k in st["evidencia_exigida"] for k in ("Protocolo", "Reporte", "Acta")):
            done_date = next((h[0] for h in st["historial"] if h[1] >= 1), None)
            if done_date and done_date <= "2026-11-25":
                st["docs"].append(st["evidencia_exigida"])

    # Ajustes para el guion de la demo
    def setp(sid, a, docs=None):
        st = next(x for x in steps if x["id"] == sid)
        st["avance"] = a
        st["historial"] = [h for h in st["historial"] if h[1] < a] + ([[HOY.isoformat(), a]] if a else [])
        if docs is not None:
            st["docs"] = docs

    setp("IWP-112-S3", 0.6)  # vigas eje B: izaje en curso, la foto de la demo lo cierra
    for k in ("S4", "S5", "S6"):
        setp(f"IWP-112-{k}", 0.0)
    setp("IWP-211-S5", 1.0, docs=[])  # torque terminado pero SIN protocolo: el agente 2 lo detecta (lección L1)
    setp("IWP-211-S6", 0.0)
    setp("IWP-223-S3", 0.5, docs=[])  # soldadura en curso sin reporte END (lección L5)
