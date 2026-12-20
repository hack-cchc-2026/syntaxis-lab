"""API del prototipo EDP 0 HH (FastAPI). Estado en memoria; /api/reset vuelve al inicio de la demo."""
from __future__ import annotations

import itertools
import os
from datetime import datetime
from pathlib import Path

import anthropic
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
import base64
import json

from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import agents as A
from . import data as D
from . import engine as E
from .llm import ESFUERZOS, SETTINGS, image_block, stream_text

app = FastAPI(title="EDP 0 HH")
_ids = itertools.count(1)
UMBRAL_CONFIANZA = 0.8
UMBRAL_MONTO = 60_000_000  # sobre este incremento en pesos, la tarea espera al supervisor


def _now() -> str:
    return datetime.now().strftime("%H:%M")


def nuevo_estado() -> dict:
    steps = D.build_steps()
    D.seed_progress(steps)
    chats = {}
    for c in D.CUADRILLAS:
        for t in c["turnos"]:
            saludo = "Buenos días" if t["id"] == "D" else "Buenas noches"
            hora = "07:30" if t["id"] == "D" else "19:30"
            chats[f"{c['id']}-{t['id']}"] = [{"id": next(_ids), "de": "agente", "hora": hora, "texto":
                f"{saludo} {t['capataz'].split()[0]}. Tus tareas del {D.TURNOS[t['id']]['nombre'].lower()} están en el panel. "
                "Mándame foto y una frase cuando termines algo."}]
    return {"steps": steps, "chats": chats, "evidencias": [], "revision": {}, "analisis_edp": None,
            "resumen_manana": None, "chat_gerencia": [], "pedidos": [], "bitacora": [], "entregas": {}}


S = nuevo_estado()


def _log(agente: str, texto: str, meta: dict | None = None):
    S["bitacora"].insert(0, {"hora": _now(), "agente": agente, "texto": texto, "meta": meta})
    del S["bitacora"][40:]


def _step(sid: str) -> dict:
    st = next((s for s in S["steps"] if s["id"] == sid), None)
    if not st:
        raise HTTPException(404, "Tarea no existe")
    return st


def _aplicar(st: dict, avance: float, doc: bool):
    avance = max(min(avance, 1.0), st["avance"])
    st["avance"] = round(avance, 3)
    st["historial"] = [h for h in st["historial"] if h[0] != D.HOY.isoformat()] + [[D.HOY.isoformat(), st["avance"]]]
    if doc and st["evidencia_exigida"] not in st["docs"]:
        st["docs"].append(st["evidencia_exigida"])


def _error_ia(e: Exception) -> HTTPException:
    if isinstance(e, anthropic.AuthenticationError):
        return HTTPException(401, "La API key no es válida.")
    if isinstance(e, anthropic.NotFoundError):
        return HTTPException(400, f"El modelo {SETTINGS.model} no está disponible para esta key.")
    if isinstance(e, anthropic.RateLimitError):
        return HTTPException(429, "Límite de uso de la API alcanzado; espera unos segundos.")
    if isinstance(e, anthropic.APIStatusError):
        return HTTPException(502, f"Error de la API de Anthropic: {e.message}")
    if isinstance(e, anthropic.APIConnectionError):
        return HTTPException(502, "No hay conexión con la API de Anthropic.")
    return HTTPException(500, str(e))


# ------------------------------------------------------------------ lectura
@app.get("/api/state")
def state():
    steps = S["steps"]
    edp = E.calcular_edp(steps, S["revision"], S["evidencias"])
    pend = [e for e in S["evidencias"] if e["estado"] == "pendiente"]
    return {
        "proyecto": D.PROYECTO, "partidas": D.PARTIDAS, "cuadrillas": D.CUADRILLAS, "lecciones": D.LECCIONES,
        "edp_anteriores": D.EDP_ANTERIORES, "cumplimiento": D.CUMPLIMIENTO,
        "rollup": E.rollup(steps), "curva_s": E.curva_s(steps), "kpis": E.kpis(steps),
        "steps": [{k: s[k] for k in ("id", "iwp", "partida", "etapa", "nombre", "avance", "cuadrilla", "inicio", "fin",
                                     "evidencia_exigida", "docs", "credito_pct")} for s in steps],
        "chats": S["chats"], "pendientes": pend, "turnos": D.TURNOS, "restricciones_turno": D.RESTRICCIONES_TURNO,
        "produccion_turnos": _produccion_turnos(), "entregas": S["entregas"], "evidencias": S["evidencias"][-30:],
        "edp": edp, "analisis_edp": S["analisis_edp"], "resumen_manana": S["resumen_manana"],
        "chat_gerencia": S["chat_gerencia"], "bitacora": S["bitacora"], "settings": SETTINGS.public(),
        "umbral": {"confianza": UMBRAL_CONFIANZA, "monto": UMBRAL_MONTO},
    }


# ------------------------------------------------------------------ configuración
class SettingsIn(BaseModel):
    model: str | None = None
    effort: str | None = None
    api_key: str | None = None
    borrar_key: bool = False


@app.post("/api/settings")
def settings(body: SettingsIn):
    if body.model:
        SETTINGS.model = body.model.strip()
    if body.effort:
        if body.effort not in ESFUERZOS:
            raise HTTPException(400, "Esfuerzo no válido")
        SETTINGS.effort = body.effort
    if body.borrar_key:
        SETTINGS.set_key(None)
    elif body.api_key:
        SETTINGS.set_key(body.api_key)
    return SETTINGS.public()


@app.post("/api/settings/test")
def settings_test():
    if not SETTINGS.has_key:
        raise HTTPException(400, "Primero ingresa la API key.")
    try:
        txt, meta = A.call("Responde solo: ok", "ping", None, max_tokens=2000)
    except Exception as e:  # noqa: BLE001
        raise _error_ia(e)
    return {"ok": True, "respuesta": txt.strip()[:40], "meta": meta}


@app.post("/api/reset")
def reset():
    global S
    S = nuevo_estado()
    return {"ok": True}


# ------------------------------------------------------------------ agente 1: evidencia por chat
@app.post("/api/evidencia")
async def evidencia(cuadrilla: str = Form(...), turno: str = Form("D"), texto: str = Form(""),
                    fotos: list[UploadFile] = File(default=[])):
    crew = next((c for c in D.CUADRILLAS if c["id"] == cuadrilla), None)
    tur = next((t for t in (crew or {}).get("turnos", []) if t["id"] == turno), None)
    if not crew or not tur:
        raise HTTPException(404, "Número no registrado en la nómina")
    key = f"{cuadrilla}-{turno}"
    raws = [await f.read() for f in fotos if f.filename]
    thumbs, blocks = [], []
    for raw in raws[:4]:
        b = image_block(raw)
        blocks.append(b)
        thumbs.append("data:image/jpeg;base64," + b["source"]["data"])
    chat = S["chats"][key]
    chat.append({"id": next(_ids), "de": "capataz", "hora": _now(), "texto": texto, "imagenes": thumbs})
    try:
        out, meta = A.agente_ejecucion(crew, tur, texto, blocks, chat[:-1], S["steps"], S["entregas"].get(key))
    except Exception as e:  # noqa: BLE001
        chat.append({"id": next(_ids), "de": "agente", "hora": _now(), "texto": "No pude procesar la evidencia ahora.", "error": True})
        raise _error_ia(e)
    ev = {"id": next(_ids), "cuadrilla": cuadrilla, "turno": turno, "chat": key, "hora": _now(),
          "infringe_turno": out["infringe_restriccion_turno"], "texto": texto, "imagenes": thumbs,
          "resultado": out["resultado"], "step_id": out["step_id"], "avance": out["avance_reportado"],
          "confianza": out["confianza"], "doc": out["es_documento_exigido"], "razon": out["razon"], "estado": "info"}
    msg = {"id": next(_ids), "de": "agente", "hora": _now(), "texto": out["respuesta"], "meta": meta,
           "resultado": out["resultado"], "ev": ev["id"]}
    if out["resultado"] == "marcada" and out["step_id"]:
        _decidir(ev, msg)
    elif out["resultado"] == "ambigua" and out["candidatos"]:
        ev["estado"] = "esperando_capataz"
        msg["botones"] = [{"step_id": sid, "texto": _step(sid)["nombre"]} for sid in out["candidatos"]]
    S["evidencias"].append(ev)
    chat.append(msg)
    _log("Agente 1, ejecución", f"{crew['nombre']} ({D.TURNOS[turno]['nombre'].lower()}): {out['resultado']} {out['step_id']} ({out['confianza']:.0%})", meta)
    return {"ok": True, "resultado": out["resultado"]}


def _decidir(ev: dict, msg: dict):
    """Umbral de confianza por monto: el control humano queda donde está la plata."""
    st = _step(ev["step_id"])
    incremento = max(ev["avance"] - st["avance"], 0) * E.valor_step(st)
    ev["monto"] = round(incremento)
    if ev["confianza"] >= UMBRAL_CONFIANZA and incremento <= UMBRAL_MONTO and not ev.get("infringe_turno"):
        ev["estado"] = "validada"
        _aplicar(st, ev["avance"], ev["doc"])
        msg["estado"] = "Tarea marcada"
    else:
        ev["estado"] = "pendiente"
        msg["estado"] = "Pendiente de validación del supervisor"
        if ev.get("infringe_turno"):
            ev["razon"] = "Reportado fuera del turno permitido. " + ev.get("razon", "")


class Eleccion(BaseModel):
    ev: int
    step_id: str


@app.post("/api/evidencia/elegir")
def elegir(body: Eleccion):
    ev = next((e for e in S["evidencias"] if e["id"] == body.ev), None)
    if not ev:
        raise HTTPException(404, "Evidencia no existe")
    st = _step(body.step_id)
    chat = S["chats"][ev["chat"]]
    for m in chat:
        if m.get("ev") == ev["id"]:
            m.pop("botones", None)
    chat.append({"id": next(_ids), "de": "capataz", "hora": _now(), "texto": st["nombre"]})
    ev["step_id"], ev["confianza"] = st["id"], max(ev["confianza"], 0.9)
    if ev["avance"] <= st["avance"]:
        ev["avance"] = 1.0
    msg = {"id": next(_ids), "de": "agente", "hora": _now(),
           "texto": f"Listo: {st['nombre']} queda en {round(ev['avance'] * 100)}%."}
    _decidir(ev, msg)
    if ev["estado"] == "pendiente":
        msg["texto"] = f"Recibido. {st['nombre']} queda pendiente de validación del supervisor."
    chat.append(msg)
    return {"ok": True}


class Validacion(BaseModel):
    accion: str  # confirmar | rechazar
    motivo: str = ""


@app.post("/api/validacion/{ev_id}")
def validar(ev_id: int, body: Validacion):
    ev = next((e for e in S["evidencias"] if e["id"] == ev_id), None)
    if not ev:
        raise HTTPException(404, "Evidencia no existe")
    st = _step(ev["step_id"])
    chat = S["chats"][ev["chat"]]
    if body.accion == "confirmar":
        ev["estado"] = "validada"
        _aplicar(st, ev["avance"], ev["doc"])
        chat.append({"id": next(_ids), "de": "agente", "hora": _now(),
                     "texto": f"El supervisor validó: {st['nombre']} en {round(ev['avance'] * 100)}%."})
    else:
        ev["estado"] = "rechazada"
        chat.append({"id": next(_ids), "de": "agente", "hora": _now(),
                     "texto": f"El supervisor rechazó la evidencia de {st['nombre']}. Motivo: {body.motivo or 'sin detalle'}."})
    _log("Supervisor", f"{body.accion} {st['id']}")
    return {"ok": True}


def _produccion_turnos() -> list[dict]:
    out = []
    for c in D.CUADRILLAS:
        for t in c["turnos"]:
            evs = [e for e in S["evidencias"] if e.get("chat") == f"{c['id']}-{t['id']}"]
            val = [e for e in evs if e["estado"] == "validada"]
            out.append({"id": f"{c['id']}-{t['id']}", "cuadrilla": c["nombre"], "turno": D.TURNOS[t["id"]]["nombre"],
                        "capataz": t["capataz"], "personas": t["personas"], "reportes": len(evs),
                        "validadas": len(val), "monto": sum(e.get("monto", 0) for e in val)})
    return out


class Entrega(BaseModel):
    cuadrilla: str
    turno: str  # turno que sale


@app.post("/api/turno/entrega")
def entrega_turno(body: Entrega):
    crew = next((c for c in D.CUADRILLAS if c["id"] == body.cuadrilla), None)
    if not crew or len(crew["turnos"]) < 2:
        raise HTTPException(400, "Esta cuadrilla trabaja un solo turno")
    sale = next(t for t in crew["turnos"] if t["id"] == body.turno)
    entra = next(t for t in crew["turnos"] if t["id"] != body.turno)
    key_sale, key_entra = f"{crew['id']}-{sale['id']}", f"{crew['id']}-{entra['id']}"
    evs = [e for e in S["evidencias"] if e.get("chat") == key_sale]
    try:
        txt, meta = A.agente_entrega_turno(crew, sale, entra, evs, S["steps"])
    except Exception as e:  # noqa: BLE001
        raise _error_ia(e)
    S["entregas"][key_entra] = txt
    hora = "20:00" if entra["id"] == "N" else "08:00"
    S["chats"][key_entra].append({"id": next(_ids), "de": "agente", "hora": hora, "texto": txt, "meta": meta,
                                  "resultado": "entrega", "estado": "Entrega de turno"})
    S["chats"][key_sale].append({"id": next(_ids), "de": "agente", "hora": _now(),
                                 "texto": f"Entregué tu turno a {entra['capataz']}. Buen descanso."})
    _log("Agente 1, ejecución", f"Entrega de turno {crew['nombre']}: {sale['capataz']} → {entra['capataz']}", meta)
    return {"ok": True, "texto": txt}


# ------------------------------------------------------------------ agente 2: EDP
@app.post("/api/edp/generar")
def edp_generar():
    edp = E.calcular_edp(S["steps"], S["revision"], S["evidencias"])
    try:
        out, meta = A.agente_financiero(edp, S["steps"])
    except Exception as e:  # noqa: BLE001
        raise _error_ia(e)
    S["analisis_edp"] = {**out, "meta": meta, "hora": _now()}
    _log("Agente 2, financiero", f"EDP 3 armado: {len(out['alertas'])} alertas", meta)
    return S["analisis_edp"]


class Pedido(BaseModel):
    step_id: str


@app.post("/api/edp/pedir-respaldo")
def pedir_respaldo(body: Pedido):
    st = _step(body.step_id)
    S["chats"][f'{st["cuadrilla"]}-D'].append({"id": next(_ids), "de": "agente", "hora": _now(), "texto":
        f"Para cobrar «{st['nombre']}» en el EDP de este mes falta: {st['evidencia_exigida'].lower()}. "
        "¿Me mandas una foto del documento firmado?"})
    S["pedidos"].append(st["id"])
    _log("Agente 2, financiero", f"Pidió {st['evidencia_exigida']} a {st['cuadrilla']}")
    return {"ok": True}


class Revision(BaseModel):
    accion: str  # aprobada | observada | respaldo | rechazada | pendiente
    comentario: str = ""


@app.post("/api/edp/linea/{codigo}")
def revisar_linea(codigo: str, body: Revision):
    if body.accion not in ("aprobada", "observada", "respaldo", "rechazada", "pendiente"):
        raise HTTPException(400, "Acción no válida")
    S["revision"][codigo] = {"estado": body.accion, "comentario": body.comentario, "hora": _now()}
    if body.accion == "respaldo":
        # el agente 2 pide la evidencia faltante a la cuadrilla
        edp = E.calcular_edp(S["steps"], S["revision"], S["evidencias"])
        linea = next(l for l in edp["lineas"] if l["codigo"] == codigo)
        objetivo = (linea["faltantes"] or linea["respaldos"] or [None])[0]
        if objetivo:
            pedir_respaldo(Pedido(step_id=objetivo["step"]))
    _log("Mandante", f"{codigo}: {body.accion}")
    return {"ok": True}


# ------------------------------------------------------------------ agentes 3 y 4
@app.post("/api/manana")
def manana():
    try:
        out, meta = A.agente_notificaciones(S["steps"])
    except Exception as e:  # noqa: BLE001
        raise _error_ia(e)
    S["resumen_manana"] = {**out, "meta": meta, "hora": "07:30"}
    for c in out["capataces"]:
        if c["cuadrilla"] in S["chats"]:
            hora = "19:30" if c["cuadrilla"].endswith("-N") else "07:30"
            S["chats"][c["cuadrilla"]].append({"id": next(_ids), "de": "agente", "hora": hora, "texto": c["mensaje"]})
    _log("Agente 4, notificaciones", "Resumen de las 7:30 enviado", meta)
    return S["resumen_manana"]


class Pregunta(BaseModel):
    pregunta: str


@app.post("/api/gerencia")
def gerencia(body: Pregunta):
    edp = E.calcular_edp(S["steps"], S["revision"], S["evidencias"])
    hist = [{"role": m["role"], "content": m["texto"]} for m in S["chat_gerencia"][-8:]]
    try:
        txt, meta = A.agente_gerencia(body.pregunta, hist, S["steps"], edp)
    except Exception as e:  # noqa: BLE001
        raise _error_ia(e)
    S["chat_gerencia"] += [{"role": "user", "texto": body.pregunta},
                           {"role": "assistant", "texto": txt, "meta": meta}]
    return {"ok": True}


# ------------------------------------------------------------------ muestras y frontend
SAMPLES = Path(os.environ.get("EDP_SAMPLES", Path(__file__).resolve().parents[2] / "samples"))
STATIC = Path(os.environ.get("EDP_STATIC", Path(__file__).resolve().parents[2] / "frontend" / "dist"))


@app.get("/api/settings")
def settings_get():
    return SETTINGS.public()


class LlmIn(BaseModel):
    system: str
    user: str
    history: list[dict] = []
    images: list[str] = []  # JPEG en base64 (fotos y cuadros de video)
    documents: list[dict] = []  # PDF en base64: {"nombre", "data"}
    max_tokens: int = 16000


@app.post("/api/llm")
def llm_stream(body: LlmIn):
    """Puente de streaming hacia Claude. La lógica de la demo corre en el navegador; la API key queda aquí."""
    if not SETTINGS.has_key:
        raise HTTPException(400, "Sin API key: configúrala en el panel de IA o en .env.")
    content: list | str = body.user
    docs = [
        {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": d["data"]},
         **({"title": str(d["nombre"])[:200]} if d.get("nombre") else {})}
        for d in body.documents[:2] if isinstance(d.get("data"), str) and d["data"]
    ]
    if body.images or docs:
        content = docs + [image_block(base64.b64decode(b)) for b in body.images[:8]] + [{"type": "text", "text": body.user}]
    messages = [m for m in body.history if m.get("role") in ("user", "assistant")] + [{"role": "user", "content": content}]

    def gen():
        try:
            for ev in stream_text(body.system, messages, body.max_tokens):
                if ev[0] == "delta":
                    yield "data: " + json.dumps({"type": "delta", "text": ev[1]}) + "\n\n"
                else:
                    yield "data: " + json.dumps({"type": "done", "text": ev[1], "meta": ev[2]}) + "\n\n"
        except Exception as e:  # noqa: BLE001
            yield "data: " + json.dumps({"type": "error", "message": _error_ia(e).detail}) + "\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/muestras")
def muestras():
    if not SAMPLES.exists():
        return []
    return [{"nombre": p.stem, "url": f"/muestras/{p.name}"} for p in sorted(SAMPLES.glob("*.jpg"))]


if SAMPLES.exists():
    app.mount("/muestras", StaticFiles(directory=SAMPLES), name="muestras")

if STATIC.exists():
    app.mount("/assets", StaticFiles(directory=STATIC / "assets"), name="assets")

    @app.get("/{path:path}")
    def spa(path: str):
        # Archivos sueltos de la raíz (favicon.png); el resto es la app
        f = (STATIC / path).resolve()
        if path and f.is_file() and STATIC.resolve() in f.parents:
            return FileResponse(f)
        return FileResponse(STATIC / "index.html")
