"""Cálculos deterministas: rollup AWP, curva S, EDP, impacto del atraso.

Regla del diseño: el LLM interpreta evidencia y texto; ninguna cifra en pesos sale del LLM.
"""
from __future__ import annotations

from datetime import date, timedelta

from . import data as D

CORTE_ANTERIOR = date(2026, 11, 25)
CORTE_ACTUAL = date(2026, 12, 25)


def partidas_by_code() -> dict:
    return {p["codigo"]: p for p in D.PARTIDAS}


def iwp_info() -> dict:
    return {i[0]: {"id": i[0], "cwp": i[1], "nombre": i[2], "partida": i[3], "cantidad": i[4], "cuadrilla": i[5]}
            for i in D.IWPS}


def avance_en(step: dict, d: date) -> float:
    a = 0.0
    for f, v in step["historial"]:
        if date.fromisoformat(f) <= d:
            a = v
    return a


def valor_step(step: dict) -> float:
    p = partidas_by_code()[step["partida"]]
    iwp = iwp_info()[step["iwp"]]
    return iwp["cantidad"] * p["precio"] * step["credito_pct"] / 100


def cantidad_ganada(steps: list[dict], cod: str, d: date | None) -> float:
    """Cantidad pagable de una partida a una fecha (None = estado actual)."""
    p = partidas_by_code()[cod]
    get = (lambda s: s["avance"]) if d is None else (lambda s: avance_en(s, d))
    if p["pago"] == "hito":
        total = 0.0
        for iwp_id, info in iwp_info().items():
            if info["partida"] != cod:
                continue
            ss = [s for s in steps if s["iwp"] == iwp_id]
            if ss and all(get(s) >= 1 for s in ss):
                total += info["cantidad"]
        return total
    return sum(s["cantidad"] * get(s) for s in steps if s["partida"] == cod)


def rollup(steps: list[dict]) -> dict:
    """Avance físico (ponderado por HH) y valorizado por IWP, CWP, CWA y proyecto."""
    hoy = D.HOY
    iwps = iwp_info()
    out_iwp = {}
    for iwp_id, info in iwps.items():
        ss = [s for s in steps if s["iwp"] == iwp_id]
        w = sum(s["peso_hh"] for s in ss)
        out_iwp[iwp_id] = {
            **info,
            "fisico": sum(s["peso_hh"] * s["avance"] for s in ss) / w,
            "programado": sum(s["peso_hh"] * D.planned_progress(s, hoy) for s in ss) / w,
            "peso": w * info["cantidad"] * partidas_by_code()[info["partida"]]["precio"] / 1e6,
            "steps": [s["id"] for s in ss],
        }

    def agg(items):
        w = sum(i["peso"] for i in items) or 1
        return (sum(i["peso"] * i["fisico"] for i in items) / w,
                sum(i["peso"] * i["programado"] for i in items) / w, w)

    out_cwp = {}
    for c in D.CWPS:
        items = [v for v in out_iwp.values() if v["cwp"] == c["id"]]
        f, p, w = agg(items)
        out_cwp[c["id"]] = {**c, "fisico": f, "programado": p, "peso": w, "iwps": [i["id"] for i in items]}
    out_cwa = {}
    for a in D.CWAS:
        items = [v for v in out_cwp.values() if v["cwa"] == a["id"]]
        f, p, w = agg(items)
        out_cwa[a["id"]] = {**a, "fisico": f, "programado": p, "peso": w, "cwps": [i["id"] for i in items]}
    f, p, _ = agg(list(out_cwa.values()))
    return {"proyecto": {"fisico": f, "programado": p}, "cwa": out_cwa, "cwp": out_cwp, "iwp": out_iwp}


def curva_s(steps: list[dict]) -> list[dict]:
    """Curva S valorizada semanal: programada vs real (hasta hoy)."""
    total = sum(valor_step(s) for s in steps) or 1
    fin = date.fromisoformat(D.PROYECTO["termino_contractual"])
    out, d = [], D.INICIO
    while d <= fin + timedelta(days=7):
        pv = sum(valor_step(s) * D.planned_progress(s, d) for s in steps) / total
        real = None
        if d <= D.HOY:
            real = sum(valor_step(s) * avance_en(s, d) for s in steps) / total
        out.append({"fecha": d.isoformat(), "programado": round(pv, 4), "real": None if real is None else round(real, 4)})
        d += timedelta(days=7)
    # punto de hoy con el estado actual (incluye la evidencia recién validada)
    hoy_real = sum(valor_step(s) * s["avance"] for s in steps) / total
    hoy_pv = sum(valor_step(s) * D.planned_progress(s, D.HOY) for s in steps) / total
    out = [p for p in out if p["fecha"] != D.HOY.isoformat()]
    out.append({"fecha": D.HOY.isoformat(), "programado": round(hoy_pv, 4), "real": round(hoy_real, 4), "hoy": True})
    out.sort(key=lambda p: p["fecha"])
    return out


def kpis(steps: list[dict]) -> dict:
    P = D.PROYECTO
    total = sum(valor_step(s) for s in steps) or 1
    ev = sum(valor_step(s) * s["avance"] for s in steps)
    pv = sum(valor_step(s) * D.planned_progress(s, D.HOY) for s in steps)
    # Earned schedule: fecha en que el programa alcanzaba el avance real de hoy
    d, es = D.INICIO, D.INICIO
    while d <= D.HOY:
        if sum(valor_step(s) * D.planned_progress(s, d) for s in steps) <= ev:
            es = d
        d += timedelta(days=1)
    termino_ctr = date.fromisoformat(P["termino_contractual"])
    duracion = (termino_ctr - D.INICIO).days
    spi_t = max((es - D.INICIO).days, 1) / max((D.HOY - D.INICIO).days, 1)
    termino_proy = D.INICIO + timedelta(days=round(duracion / spi_t))
    atraso = max((termino_proy - termino_ctr).days, 0)
    edp = calcular_edp(steps, {})
    costo_factoring_mes = edp["totales"]["neto"] * P["factoring_mensual"]
    return {
        "avance_real": ev / total,
        "avance_programado": pv / total,
        "spi": ev / pv if pv else 1,
        "spi_t": spi_t,
        "dias_desfase_hoy": (D.HOY - es).days,
        "termino_proyectado": termino_proy.isoformat(),
        "termino_contractual": termino_ctr.isoformat(),
        "dias_atraso": atraso,
        "impacto_multas": atraso * P["multa_diaria"],
        "impacto_gg": atraso * P["gg_diarios"],
        "costo_factoring_mes_edp": costo_factoring_mes,
        "valor_contrato": sum(p["cantidad"] * p["precio"] for p in D.PARTIDAS),
    }


def _doc_requerido(evid: str) -> bool:
    return any(k in evid for k in ("Protocolo", "Reporte", "Acta", "registro"))


def calcular_edp(steps: list[dict], revision: dict, evidencias: list[dict] | None = None) -> dict:
    """EDP N° 3: p × q por partida, con retención, anticipo, reajuste y retenciones por cumplimiento."""
    P = D.PROYECTO
    evidencias = evidencias or []
    lineas = []
    for p in D.PARTIDAS:
        acum = cantidad_ganada(steps, p["codigo"], None)
        ant = cantidad_ganada(steps, p["codigo"], CORTE_ANTERIOR)
        per = max(acum - ant, 0)
        respaldos, faltantes = [], []
        for s in steps:
            if s["partida"] != p["codigo"]:
                continue
            delta = s["avance"] - avance_en(s, CORTE_ANTERIOR)
            if delta <= 0:
                continue
            fotos = [e for e in evidencias if e.get("step_id") == s["id"] and e["estado"] == "validada"]
            respaldos.append({"step": s["id"], "nombre": s["nombre"], "delta": round(delta, 3),
                              "fotos": sum(len(e.get("imagenes", [])) for e in fotos) or (1 if s["historial"] else 0),
                              "docs": s["docs"]})
            if _doc_requerido(s["evidencia_exigida"]) and s["evidencia_exigida"] not in s["docs"]:
                faltantes.append({"step": s["id"], "nombre": s["nombre"], "documento": s["evidencia_exigida"],
                                  "cuadrilla": s["cuadrilla"]})
        monto = per * p["precio"]
        rev = revision.get(p["codigo"], {"estado": "pendiente", "comentario": ""})
        lineas.append({
            "codigo": p["codigo"], "descripcion": p["descripcion"], "unidad": p["unidad"], "tipo": p["tipo"],
            "pago": p["pago"], "precio": p["precio"], "contratado": p["cantidad"],
            "anterior": round(ant, 3), "periodo": round(per, 3), "acumulado": round(acum, 3),
            "monto": round(monto), "pct_acumulado": acum / p["cantidad"],
            "respaldos": respaldos, "faltantes": faltantes, "revision": rev,
        })
    bruto = sum(l["monto"] for l in lineas)
    aprobable = sum(l["monto"] for l in lineas if l["revision"]["estado"] not in ("rechazada", "respaldo"))
    docs_falta = [d for d in D.CUMPLIMIENTO if d["estado"] == "falta"]
    reajuste = bruto * (P["uf_corte"] / P["uf_base"] - 1)
    retencion = bruto * P["retencion_pct"]
    anticipo = bruto * P["anticipo_pct"]
    ret_cumpl = len(docs_falta) * D.RETENCION_POR_DOCUMENTO
    neto = bruto + reajuste - retencion - anticipo - ret_cumpl
    return {
        "numero": 3, "periodo": f"{CORTE_ANTERIOR.isoformat()} a {CORTE_ACTUAL.isoformat()}",
        "corte": CORTE_ACTUAL.isoformat(), "lineas": lineas,
        "totales": {"bruto": round(bruto), "reajuste": round(reajuste), "retencion": round(retencion),
                    "anticipo": round(anticipo), "retencion_cumplimiento": ret_cumpl, "neto": round(neto),
                    "aprobable_hoy": round(aprobable)},
        "cumplimiento_faltante": docs_falta,
        "faltantes": [f for l in lineas for f in l["faltantes"]],
    }


def steps_de_cuadrilla(steps: list[dict], crew: str, ventana: int = 21) -> list[dict]:
    """Contexto acotado: tareas abiertas de la cuadrilla programadas cerca de hoy."""
    lo, hi = D.HOY - timedelta(days=ventana * 2), D.HOY + timedelta(days=ventana)
    out = []
    for s in steps:
        falta_doc = s["avance"] > 0 and _doc_requerido(s["evidencia_exigida"]) and s["evidencia_exigida"] not in s["docs"]
        if s["cuadrilla"] != crew or (s["avance"] >= 1 and not falta_doc):
            continue
        if date.fromisoformat(s["fin"]) >= lo and date.fromisoformat(s["inicio"]) <= hi:
            out.append(s)
    return out
