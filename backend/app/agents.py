"""Los cuatro agentes del diseño. Cada uno tiene una versión con Claude y una simulada (sin API key)."""
from __future__ import annotations

import json
import re
import unicodedata

from . import data as D
from . import engine as E
from .llm import SETTINGS, call

ESTILO = ("Escribes en español de Chile, claro y breve, sin emojis. Todos los datos son sintéticos de una demo. "
          "Nunca inventas montos: las cifras en pesos vienen calculadas por el sistema.")


def _norm(t: str) -> str:
    return unicodedata.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()


def _fmt_steps(steps):
    return [{"id": s["id"], "tarea": s["nombre"], "criterio_aceptacion": s["criterio"],
             "evidencia_exigida": s["evidencia_exigida"], "avance_actual": s["avance"],
             "documentos_cargados": s["docs"],
             "programado": f'{s["inicio"]} a {s["fin"]}'} for s in steps]


# ---------------------------------------------------------------- Agente 1, ejecución
SCHEMA_EVIDENCIA = {
    "type": "object",
    "properties": {
        "resultado": {"type": "string", "enum": ["marcada", "ambigua", "insuficiente", "no_planificado"]},
        "step_id": {"type": "string", "description": "id de la tarea, vacío si no aplica"},
        "avance_reportado": {"type": "number", "description": "avance acumulado de la tarea después de esta evidencia, de 0 a 1"},
        "confianza": {"type": "number", "description": "de 0 a 1"},
        "candidatos": {"type": "array", "items": {"type": "string"}, "description": "2 o 3 ids si es ambigua"},
        "es_documento_exigido": {"type": "boolean", "description": "true si la imagen es el protocolo, acta o reporte que exige la tarea"},
        "infringe_restriccion_turno": {"type": "boolean", "description": "true si la tarea reportada no está permitida en este turno"},
        "respuesta": {"type": "string", "description": "mensaje corto al capataz por chat"},
        "razon": {"type": "string", "description": "explicación breve para el supervisor"},
    },
    "required": ["resultado", "step_id", "avance_reportado", "confianza", "candidatos",
                 "es_documento_exigido", "infringe_restriccion_turno", "respuesta", "razon"],
    "additionalProperties": False,
}

SYS_EJECUCION = f"""Eres el agente de ejecución de una obra de montaje industrial. Recibes la evidencia que manda por chat
el capataz de una cuadrilla (fotos y una frase) y la asocias a UNA tarea de su plan, comparándola con el criterio de aceptación.
Reglas:
- Solo puedes elegir entre las tareas que se te entregan (contexto acotado de la cuadrilla).
- "marcada": la evidencia calza claramente con una tarea. Estima el avance acumulado (0 a 1) según lo que dice y muestra.
- "ambigua": calza con 2 o 3 tareas y no puedes distinguir; entrega candidatos y pregunta cuál es.
- "insuficiente": la evidencia no permite verificar el criterio (foto borrosa, no se ve lo que dice, falta el protocolo); pide exactamente lo que falta.
- "no_planificado": es trabajo que no está en el plan de la cuadrilla.
- Si la imagen es un protocolo o acta firmada que la tarea exige, marca es_documento_exigido = true.
- Las cuadrillas trabajan por turnos. Considera lo que dejó reportado el turno anterior en la entrega de turno.
  Si la tarea reportada no está permitida en el turno actual según las restricciones, marca infringe_restriccion_turno = true
  y avisa en la respuesta que queda para revisión del supervisor.
- La respuesta al capataz tiene máximo 2 frases. {ESTILO}"""


def agente_ejecucion(crew: dict, turno: dict, texto: str, imagenes: list[dict], historial_chat: list[dict],
                     steps: list[dict], entrega_previa: str | None):
    ctx = E.steps_de_cuadrilla(steps, crew["id"])
    if not SETTINGS.has_key:
        return _ejecucion_simulada(texto, imagenes, ctx, turno["id"]), None
    hist = "\n".join(f'{m["de"]}: {m["texto"]}' for m in historial_chat[-6:] if m.get("texto"))
    t = D.TURNOS[turno["id"]]
    content = [*imagenes, {"type": "text", "text": (
        f"Cuadrilla: {crew['nombre']} ({crew['especialidad']}). {t['nombre']} ({t['horario']}), capataz {turno['capataz']}, "
        f"{turno['personas']} personas. Hoy es {D.HOY.isoformat()}.\n"
        f"Restricciones por turno: {' '.join(D.RESTRICCIONES_TURNO)}\n"
        f"Entrega del turno anterior: {entrega_previa or '(no hay)'}\n"
        f"Tareas abiertas de la cuadrilla:\n{json.dumps(_fmt_steps(ctx), ensure_ascii=False)}\n\n"
        f"Conversación reciente de este turno:\n{hist or '(sin mensajes)'}\n\n"
        f"Mensaje nuevo del capataz: {texto or '(solo fotos, sin texto)'}\n"
        f"Fotos adjuntas: {len(imagenes)}")}]
    out, meta = call(SYS_EJECUCION, content, SCHEMA_EVIDENCIA, max_tokens=8000)
    ids = {s["id"] for s in ctx}
    out["candidatos"] = [c for c in out["candidatos"] if c in ids]
    if out["step_id"] and out["step_id"] not in ids:
        out["step_id"] = ""
        out["resultado"] = "ambigua" if out["candidatos"] else "insuficiente"
    return out, meta


def _ejecucion_simulada(texto: str, imagenes: list, ctx: list[dict], turno: str = "D") -> dict:
    """Heurística por palabras clave para probar el flujo sin API key."""
    t = _norm(texto)
    claves = {"iza": "Izaje", "mont": "montaje", "torque": "torque", "apern": "torque", "protocolo": "Protocolo",
              "alin": "Alineamiento", "grating": "grating", "baranda": "grating", "spool": "spools",
              "soldad": "Soldadura", "bomba": "bombas", "correa": "Correa", "polin": "Polines", "bandeja": "bandeja",
              "recep": "Recepción", "prearm": "Prearmado", "viga": "Vigas", "eje b": "eje B", "eje a": "eje A",
              "eje c": "eje C", "rack": "rack", "chancador": "Chancador", "1 a 3": "1 a 3", "4 a 6": "4 a 6"}
    scored = []
    for s in ctx:
        n = _norm(s["nombre"])
        sc = sum(1 for k, v in claves.items() if k in t and _norm(v) in n)
        scored.append((sc, s))
    scored.sort(key=lambda x: -x[0])
    pct = re.search(r"(\d{1,3})\s*%", texto)
    listo = any(w in t for w in ("lista", "listo", "terminad", "complet"))
    if scored and scored[0][0] >= 2 and (len(scored) < 2 or scored[0][0] > scored[1][0]):
        s = scored[0][1]
        av = int(pct.group(1)) / 100 if pct else (1.0 if listo else min(s["avance"] + 0.25, 1))
        infringe = turno == "N" and s["etapa"].startswith("Izaje")
        return {"resultado": "marcada", "step_id": s["id"], "avance_reportado": av, "confianza": 0.82,
                "candidatos": [], "es_documento_exigido": any(w in t for w in ("protocolo", "reporte", "acta")), "infringe_restriccion_turno": infringe,
                "respuesta": (f"Anotado: {s['nombre']} queda en {round(av * 100)}%."
                              + (" Ojo: los izajes van en turno día, queda para revisión del supervisor." if infringe else " Gracias.")),
                "razon": "Modo simulado: coincidencia por palabras clave."}
    cands = [s["id"] for sc, s in scored[:3] if sc > 0] or [s["id"] for _, s in scored[:2]]
    if not texto and not imagenes:
        return {"resultado": "insuficiente", "step_id": "", "avance_reportado": 0, "confianza": 0, "candidatos": [],
                "es_documento_exigido": False, "infringe_restriccion_turno": False, "respuesta": "No me llegó nada. Mándame una foto y una frase.", "razon": ""}
    return {"resultado": "ambigua", "step_id": "", "avance_reportado": 1.0 if listo else 0.5, "confianza": 0.5,
            "candidatos": cands[:3], "es_documento_exigido": any(w in t for w in ("protocolo", "reporte", "acta")),
            "infringe_restriccion_turno": False,
            "respuesta": "¿A cuál de estas tareas corresponde?", "razon": "Modo simulado: varias tareas posibles."}


# ---------------------------------------------------------------- Agente 2, financiero (EDP)
SCHEMA_REVISION = {
    "type": "object",
    "properties": {
        "resumen": {"type": "string", "description": "3 a 4 frases para el administrador de contrato"},
        "alertas": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "partida": {"type": "string"},
                "severidad": {"type": "string", "enum": ["alta", "media", "baja"]},
                "mensaje": {"type": "string"},
                "accion": {"type": "string"},
                "leccion": {"type": "string", "description": "id de la lección usada o vacío"},
            },
            "required": ["partida", "severidad", "mensaje", "accion", "leccion"],
            "additionalProperties": False}},
        "carta_conductora": {"type": "string", "description": "texto breve de envío del EDP al mandante"},
    },
    "required": ["resumen", "alertas", "carta_conductora"],
    "additionalProperties": False,
}

SYS_FINANCIERO = f"""Eres el agente financiero de una constructora de montaje industrial. El sistema ya calculó el estado de pago (EDP)
con código determinista; tú lo revisas antes de que el administrador de contrato lo firme. Tu trabajo:
- Detectar qué partidas probablemente observará el mandante, usando las lecciones aprendidas de ese mandante y de EDP anteriores. Cita la lección.
- Señalar respaldos y documentos de cumplimiento faltantes, y qué hacer antes del corte para no perder plata.
- Señalar partidas pagadas por hito que están cerca de cerrarse y que conviene priorizar para cobrar este mes.
- No recalcules montos ni inventes cifras: usa solo las que vienen en el EDP. {ESTILO}"""


def agente_financiero(edp: dict, steps: list[dict]):
    hitos = []
    for iwp_id, info in E.iwp_info().items():
        p = E.partidas_by_code()[info["partida"]]
        if p["pago"] == "hito":
            ss = [s for s in steps if s["iwp"] == iwp_id]
            hitos.append({"iwp": iwp_id, "partida": p["codigo"], "avance_steps": [s["avance"] for s in ss],
                          "fin_programado": ss[-1]["fin"]})
    resumen_edp = {
        "numero": edp["numero"], "periodo": edp["periodo"], "totales": edp["totales"],
        "lineas": [{k: l[k] for k in ("codigo", "descripcion", "unidad", "periodo", "acumulado", "monto", "pago")}
                   for l in edp["lineas"] if l["monto"] > 0],
        "respaldos_faltantes": edp["faltantes"],
        "cumplimiento_faltante": edp["cumplimiento_faltante"],
        "retencion_por_documento_faltante": D.RETENCION_POR_DOCUMENTO,
    }
    if not SETTINGS.has_key:
        return _financiero_simulado(edp), None
    content = (f"EDP calculado:\n{json.dumps(resumen_edp, ensure_ascii=False)}\n\n"
               f"Partidas pagadas por hito:\n{json.dumps(hitos, ensure_ascii=False)}\n\n"
               f"Lecciones aprendidas:\n{json.dumps(D.LECCIONES, ensure_ascii=False)}\n\n"
               f"EDP anteriores:\n{json.dumps(D.EDP_ANTERIORES, ensure_ascii=False)}\n\n"
               f"Mandante: {D.PROYECTO['mandante']}. Hoy {D.HOY.isoformat()}, corte {edp['corte']}.")
    return call(SYS_FINANCIERO, content, SCHEMA_REVISION, max_tokens=12000)


def _financiero_simulado(edp: dict) -> dict:
    alertas = []
    for f in edp["faltantes"]:
        lec = "L1" if "torque" in f["documento"].lower() else ("L5" if "END" in f["documento"] else "")
        alertas.append({"partida": f["step"].split("-S")[0], "severidad": "alta" if lec else "media",
                        "mensaje": f"Se cobra avance en «{f['nombre']}» sin {f['documento'].lower()}.",
                        "accion": f"Pedir {f['documento'].lower()} a la cuadrilla {f['cuadrilla']} antes del corte.",
                        "leccion": lec})
    for d in edp["cumplimiento_faltante"]:
        alertas.append({"partida": "Cumplimiento", "severidad": "media",
                        "mensaje": f"Falta {d['documento']}; el contrato permite retener ${D.RETENCION_POR_DOCUMENTO:,.0f}.".replace(",", "."),
                        "accion": "Cargar el documento antes del corte.", "leccion": ""})
    return {"resumen": "Modo simulado (sin API key). El EDP está calculado; las alertas salen de reglas fijas sobre respaldos y lecciones.",
            "alertas": alertas,
            "carta_conductora": f"Adjuntamos el EDP N° {edp['numero']} del período {edp['periodo']} con sus respaldos por partida."}


# ---------------------------------------------------------------- Agente 4, notificaciones (con datos del agente 3)
SCHEMA_RESUMEN = {
    "type": "object",
    "properties": {
        "gerencia": {"type": "string"},
        "jefe_terreno": {"type": "string"},
        "capataces": {"type": "array", "items": {"type": "object", "properties": {
            "cuadrilla": {"type": "string", "description": "id del turno, por ejemplo C1-D"}, "mensaje": {"type": "string"}},
            "required": ["cuadrilla", "mensaje"], "additionalProperties": False}},
    },
    "required": ["gerencia", "jefe_terreno", "capataces"],
    "additionalProperties": False,
}

SYS_NOTIFICACIONES = f"""Eres el agente de notificaciones de una obra. Cada mañana a las 7:30 mandas a cada nivel su resumen:
gerencia (proyecto completo, impacto en pesos si el atraso se mantiene), jefe de terreno (avance por área y qué hacer),
y a cada capataz de cada turno (id como "C1-D" o "C1-N") sus tareas y lo pendiente de evidencia, respetando las restricciones por turno. Usa solo las cifras entregadas. Si hay pronóstico de lluvia,
propone adelantar tareas bajo techo o hitos cobrables. Cada mensaje se lee de un vistazo en el teléfono (máximo 5 líneas). {ESTILO}"""


def _contexto_gestion(steps: list[dict]) -> dict:
    k = E.kpis(steps)
    r = E.rollup(steps)
    cwps = [{"cwp": c["id"], "nombre": c["nombre"], "real": round(c["fisico"], 3), "programado": round(c["programado"], 3)}
            for c in r["cwp"].values()]
    tareas = {}
    for c in D.CUADRILLAS:
        tareas[c["id"]] = [{"id": s["id"], "tarea": s["nombre"], "avance": s["avance"]}
                           for s in E.steps_de_cuadrilla(steps, c["id"], ventana=7)][:5]
    return {"kpis": k, "cwps": cwps, "tareas_por_cuadrilla": tareas,
            "turnos": [{"id": f"{c['id']}-{t['id']}", "cuadrilla": c["nombre"], "turno": D.TURNOS[t["id"]]["nombre"],
                        "capataz": t["capataz"]} for c in D.CUADRILLAS for t in c["turnos"]],
            "restricciones_turno": D.RESTRICCIONES_TURNO,
            "clima": "Pronóstico sintético: lluvia de 8 mm mañana en faena",
            "lecciones": D.LECCIONES}


def agente_notificaciones(steps: list[dict]):
    ctx = _contexto_gestion(steps)
    if not SETTINGS.has_key:
        k = ctx["kpis"]
        return {"gerencia": (f"Avance real {k['avance_real']:.1%} vs programado {k['avance_programado']:.1%} (SPI {k['spi']:.2f}). "
                             f"Si el ritmo se mantiene, término {k['termino_proyectado']} ({k['dias_atraso']} días de atraso)."),
                "jefe_terreno": "Modo simulado. Mecánica es la especialidad más atrasada; revisar CWP-120.",
                "capataces": [{"cuadrilla": t["id"], "mensaje": "Tareas: " + ("; ".join(x["tarea"] for x in ctx["tareas_por_cuadrilla"][t["id"][:2]][:3]) or "sin tareas")}
                              for t in ctx["turnos"]]}, None
    return call(SYS_NOTIFICACIONES, json.dumps(ctx, ensure_ascii=False, default=str), SCHEMA_RESUMEN, max_tokens=12000)


# ---------------------------------------------------------------- Chat de gerencia (agente 3, control de gestión)
SYS_GERENCIA = f"""Eres el agente de control de gestión de la oficina de proyecto. Respondes preguntas de la gerencia sobre avance,
EDP, atrasos, factoring y lecciones, usando solo los datos entregados. Di de dónde sale cada cifra (qué cálculo o qué dato).
Responde en máximo 6 frases o una lista corta. {ESTILO}"""


def agente_gerencia(pregunta: str, historial: list[dict], steps: list[dict], edp: dict):
    if not SETTINGS.has_key:
        k = E.kpis(steps)
        return (f"Modo simulado (configura la API key para conversar). Datos clave: avance real {k['avance_real']:.1%}, "
                f"programado {k['avance_programado']:.1%}, EDP 3 neto ${edp['totales']['neto']:,.0f}.".replace(",", ".")), None
    ctx = _contexto_gestion(steps)
    ctx["edp_actual"] = {"totales": edp["totales"],
                         "lineas": [{k: l[k] for k in ("codigo", "descripcion", "monto", "periodo", "unidad")} for l in edp["lineas"]]}
    ctx["edp_anteriores"] = D.EDP_ANTERIORES
    ctx["proyecto"] = D.PROYECTO
    ctx["nota_factoring"] = ("Ahorro estimado por sacar el EDP el día de corte en vez de 15 días después = "
                             "neto × tasa mensual × 15/30.")
    system = SYS_GERENCIA + "\n\nDatos del proyecto:\n" + json.dumps(ctx, ensure_ascii=False, default=str)
    return call(system, pregunta, None, max_tokens=8000, history=historial)


# ---------------------------------------------------------------- Entrega de turno (agente 1)
SYS_ENTREGA = f"""Eres el agente de ejecución. Al cambio de turno redactas la entrega para el capataz que entra:
qué avanzó el turno que sale (con las tareas validadas), qué quedó a medias o pendiente de evidencia o validación,
y qué le conviene hacer primero, respetando las restricciones por turno. Máximo 5 líneas, para leer en la app del capataz. {ESTILO}"""


def agente_entrega_turno(crew: dict, sale: dict, entra: dict, evidencias: list[dict], steps: list[dict]):
    abiertas = [{"id": s["id"], "tarea": s["nombre"], "avance": s["avance"]} for s in E.steps_de_cuadrilla(steps, crew["id"], 7)][:8]
    hechas = [{"tarea": next((s["nombre"] for s in steps if s["id"] == e["step_id"]), e["step_id"]),
               "avance": e["avance"], "estado": e["estado"]} for e in evidencias if e.get("step_id")]
    if not SETTINGS.has_key:
        rep = "; ".join("{} ({}%, {})".format(h["tarea"], round(h["avance"] * 100), h["estado"]) for h in hechas)
        sig = "; ".join(a["tarea"] for a in abiertas[:3])
        txt = (f"Entrega de turno de {sale['capataz']} a {entra['capataz']}. "
               f"Reportado: {rep or 'sin reportes'}. Siguen abiertas: {sig}.")
        return txt, None
    data = {"cuadrilla": crew["nombre"], "sale": {**sale, **D.TURNOS[sale["id"]]}, "entra": {**entra, **D.TURNOS[entra["id"]]},
            "reportes_del_turno": hechas, "tareas_abiertas": abiertas, "restricciones_turno": D.RESTRICCIONES_TURNO}
    return call(SYS_ENTREGA, json.dumps(data, ensure_ascii=False), None, max_tokens=6000)
