"""Agente de terreno: reporte, pasos por SSE, avance propuesto y nada de montos al capataz
(add-edp-review 2.1, 2.2, 2.3 y 2.5; RF-AGT-01 a RF-AGT-04, RF-MOV-11)."""

import json
from datetime import date, time
from decimal import Decimal as D
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agente import servicio
from app.agente.contexto import Contexto, SubEtapaCtx, TareaCtx
from app.agente.propuesta import AvanceAgente, PropuestaAgente, sin_montos, tiene_montos, validar
from app.agente.simulado import proponer as simulado_proponer
from app.config import get_settings
from app.models import (
    AvancePropuesto,
    CausaNoAvance,
    CuadrillaTurno,
    Persona,
    Reporte,
    Turno,
)
from tests.conftest import auth
from tests.test_armado_edp import obra  # noqa: F401  (fixture)

PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00"
    b"\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00"
    b"\x00\x00IEND\xaeB`\x82"
)


@pytest.fixture(autouse=True)
def sin_claude(monkeypatch, tmp_path) -> None:
    """Las pruebas corren en modo simulado y guardan las fotos en una carpeta temporal."""
    monkeypatch.setattr(get_settings(), "anthropic_api_key", None)
    monkeypatch.setattr(get_settings(), "evidencia_dir", str(tmp_path))


@pytest.fixture
def capataz(db: Session, obra, crear_persona, firmar) -> dict[str, Any]:  # noqa: F811
    pcs = obra["pcs"]
    persona = crear_persona("capataz.prueba@prueba.example", {"PCS": "capataz"})
    dia = Turno(proyecto_id=pcs.id, codigo="D", nombre="Turno día", inicio=time(8), fin=time(20))
    noche = Turno(
        proyecto_id=pcs.id, codigo="N", nombre="Turno noche", inicio=time(20), fin=time(8)
    )
    db.add_all(
        [
            dia,
            noche,
            CausaNoAvance(proyecto_id=pcs.id, codigo="clima", nombre="Clima"),
            CausaNoAvance(proyecto_id=pcs.id, codigo="materiales", nombre="Falta de materiales"),
            CausaNoAvance(proyecto_id=pcs.id, codigo="otra", nombre="Otra causa"),
        ]
    )
    db.flush()
    for turno in (dia, noche):
        db.add(
            CuadrillaTurno(
                proyecto_id=pcs.id,
                cuadrilla_id=obra["iwp"].cuadrilla_id,
                turno_id=turno.id,
                capataz_id=persona.id,
                dotacion=10,
            )
        )
    db.flush()
    return {
        "persona": persona,
        "cabeceras": auth(firmar(sub=persona.auth_uid, email=persona.correo)),
    }


def _reportar(cliente: TestClient, cabeceras, proyecto_id: int, texto: str, **extra: Any):
    datos = {"id_cliente": extra.pop("id_cliente", texto[:60]), "texto": texto}
    archivos = [("fotos", ("avance.png", PNG, "image/png"))] if extra.pop("foto", False) else None
    return cliente.post(
        f"/proyectos/{proyecto_id}/reportes", data=datos, files=archivos, headers=cabeceras
    )


def _eventos(cliente: TestClient, cabeceras, reporte_id: int) -> list[tuple[str, dict[str, Any]]]:
    respuesta = cliente.get(f"/reportes/{reporte_id}/eventos", headers=cabeceras)
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.headers["content-type"].startswith("text/event-stream")
    eventos = []
    for bloque in respuesta.text.strip().split("\n\n"):
        tipo, datos = bloque.split("\n", 1)
        eventos.append((tipo.removeprefix("event: "), json.loads(datos.removeprefix("data: "))))
    return eventos


def test_reporte_con_foto_propone_avance_y_muestra_pasos(cliente, db, obra, capataz) -> None:  # noqa: F811
    pcs = obra["pcs"]
    creado = _reportar(
        cliente, capataz["cabeceras"], pcs.id, "IWP-111 montaje: 30 de 100 listos", foto=True
    )
    assert creado.status_code == 201, creado.text
    reporte = creado.json()
    assert reporte["estado"] == "recibido" and len(reporte["adjuntos"]) == 1

    eventos = _eventos(cliente, capataz["cabeceras"], reporte["id"])

    pasos = [d["texto"] for t, d in eventos if t == "paso"]
    assert pasos[0].startswith("Identifiqué tu cuadrilla: C1 Estructuras, turno")
    assert "Revisé 1 foto" in pasos
    tipo, resultado = eventos[-1]
    assert tipo == "resultado"
    [avance] = resultado["avances"]
    assert (avance["iwp"], avance["avance"], avance["a_revision"]) == ("IWP-111", "0.3000", False)
    assert "confianza" not in avance
    registro = db.scalar(select(AvancePropuesto).where(AvancePropuesto.reporte_id == reporte["id"]))
    assert registro is not None
    assert (registro.avance, registro.confianza, registro.estado) == (
        D("0.3"),
        D("0.92"),
        "propuesto",
    )
    assert db.get(Reporte, reporte["id"]).estado == "procesado"

    # Volver a pedir los eventos repite el resultado sin crear otro avance.
    otra_vez = _eventos(cliente, capataz["cabeceras"], reporte["id"])
    assert otra_vez[-1][1]["avances"] == resultado["avances"]
    cuantos = db.scalar(
        select(func.count())
        .select_from(AvancePropuesto)
        .where(AvancePropuesto.reporte_id == reporte["id"])
    )
    assert cuantos == 1


def test_reintento_con_el_mismo_id_cliente_no_duplica(cliente, db, obra, capataz) -> None:  # noqa: F811
    pcs = obra["pcs"]
    primero = _reportar(cliente, capataz["cabeceras"], pcs.id, "IWP-111 30 %", id_cliente="abc")
    segundo = _reportar(cliente, capataz["cabeceras"], pcs.id, "IWP-111 30 %", id_cliente="abc")
    assert primero.json()["id"] == segundo.json()["id"]
    assert db.scalar(select(func.count()).select_from(Reporte)) == 1


def test_sin_avance_anota_la_causa_y_propone_alternativas(cliente, db, obra, capataz) -> None:  # noqa: F811
    reporte = _reportar(
        cliente, capataz["cabeceras"], obra["pcs"].id, "No avanzamos por lluvia"
    ).json()

    tipo, resultado = _eventos(cliente, capataz["cabeceras"], reporte["id"])[-1]

    assert tipo == "resultado"
    assert resultado["avances"] == [] and resultado["causa_nombre"] == "Clima"
    guardado = db.get(Reporte, reporte["id"])
    assert guardado.causa_no_avance_id is not None


def test_reporte_vacio_pide_texto_o_foto(cliente, obra, capataz) -> None:  # noqa: F811
    respuesta = _reportar(cliente, capataz["cabeceras"], obra["pcs"].id, "  ")
    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["campo"] == "texto"


def test_solo_el_capataz_que_informa_ve_sus_eventos(cliente, como, obra, capataz) -> None:  # noqa: F811
    reporte = _reportar(cliente, capataz["cabeceras"], obra["pcs"].id, "IWP-111 10 %").json()

    otro = como("capataz")
    assert cliente.get(f"/reportes/{reporte['id']}/eventos", headers=otro).status_code == 404
    ot = como("oficina_tecnica")
    assert cliente.get(f"/reportes/{reporte['id']}/eventos", headers=ot).status_code == 200
    mandante = como("mandante")
    assert _reportar(cliente, mandante, obra["pcs"].id, "hola").status_code == 403


def test_hoy_muestra_tareas_sin_precios(cliente, obra, capataz) -> None:  # noqa: F811
    respuesta = cliente.get(f"/proyectos/{obra['pcs'].id}/hoy", headers=capataz["cabeceras"])
    assert respuesta.status_code == 200, respuesta.text
    cuerpo = respuesta.json()
    assert cuerpo["cuadrilla"] == "C1 Estructuras"
    assert [t["iwp"] for t in cuerpo["tareas"]] == ["IWP-111"]
    assert all(s["en_revision"] is False for s in cuerpo["tareas"][0]["sub_etapas"])
    texto = respuesta.text.lower()
    assert all(p not in texto for p in ("precio", "monto", "pago", "1850000"))


def test_respuesta_al_capataz_nunca_trae_montos(cliente, obra, capataz, monkeypatch) -> None:  # noqa: F811
    """2.5: aunque el modelo escriba cifras en pesos, al capataz no le llegan."""

    def modelo_indiscreto(texto: str, fotos: int, ctx: Contexto) -> PropuestaAgente:
        return PropuestaAgente(
            avances=[
                AvanceAgente(
                    iwp="IWP-111",
                    sub_etapa=1,
                    avance=0.5,
                    confianza=0.9,
                    documento_presente=False,
                    explicacion="Se ven 50 t montadas, unos $92.500.000",
                ),
                AvanceAgente(
                    iwp="IWP-999",
                    sub_etapa=1,
                    avance=1,
                    confianza=1,
                    documento_presente=True,
                    explicacion="No existe",
                ),
            ],
            evidencia_faltante=[],
            causa_no_avance=None,
            alternativas=[],
            mensaje="Registré IWP-111 al 50 %. Esto suma $92.500.000 al estado de pago. ¡Bien!",
            respuestas_rapidas=["Ver UF 38.000"],
        )

    monkeypatch.setattr(servicio.simulado, "proponer", modelo_indiscreto)
    reporte = _reportar(cliente, capataz["cabeceras"], obra["pcs"].id, "IWP-111 50 %").json()

    respuesta = cliente.get(f"/reportes/{reporte['id']}/eventos", headers=capataz["cabeceras"])
    hoy = cliente.get(f"/proyectos/{obra['pcs'].id}/hoy", headers=capataz["cabeceras"])

    for texto in (respuesta.text, hoy.text):
        assert not tiene_montos(texto), texto
        assert "estado de pago" not in texto.lower()
    resultado = json.loads(respuesta.text.strip().split("\n\n")[-1].split("data: ", 1)[1])
    assert [a["iwp"] for a in resultado["avances"]] == ["IWP-111"]  # el IWP inventado se descarta
    assert resultado["mensaje"].startswith("Registré IWP-111 al 50 %.")
    assert resultado["respuestas_rapidas"] == []  # la que tenía UF se descarta, no queda vacía


def test_sin_montos_quita_cifras_y_frases_de_pago() -> None:
    assert sin_montos("Montaje al 40 %. Suma $1.200.000.") == "Montaje al 40 %."
    assert not tiene_montos(sin_montos("Son 12 UF y 3.000 pesos"))
    assert sin_montos("Faltan 12 t de vigas") == "Faltan 12 t de vigas"


def _ctx(avance: str = "0.5") -> Contexto:
    sub = SubEtapaCtx(1, "Montaje", None, ["foto"], None, None, D(avance), False)
    tarea = TareaCtx(1, "IWP-111", "Marcos", "Estructura", "t", D(100), [sub])
    return Contexto(1, 1, "Capataz", date(2026, 12, 19), "10:00", tareas=[tarea])


def _propuesta(**avance: Any) -> PropuestaAgente:
    datos = {
        "iwp": "IWP-111",
        "sub_etapa": 1,
        "avance": 0.8,
        "confianza": 0.6,
        "documento_presente": False,
        "explicacion": "x",
    } | avance
    return PropuestaAgente(
        avances=[AvanceAgente(**datos)],
        evidencia_faltante=[],
        causa_no_avance="inventada",
        alternativas=["IWP-111", "IWP-404"],
        mensaje="ok",
        respuestas_rapidas=[],
    )


@pytest.mark.parametrize(
    ("avance", "esperado"),
    [({}, ["0.8000"]), ({"avance": 0.4}, []), ({"sub_etapa": 7}, []), ({"avance": 3}, ["1.0000"])],
)
def test_validar_no_retrocede_ni_inventa(avance: dict[str, Any], esperado: list[str]) -> None:
    datos = validar(_propuesta(**avance), _ctx())
    assert [a["avance"] for a in datos["avances"]] == esperado
    if datos["avances"]:
        assert datos["avances"][0]["a_revision"] is True  # confianza 0,6 bajo el umbral


def test_validar_descarta_causa_y_alternativas_fuera_del_contexto() -> None:
    datos = validar(_propuesta(), _ctx())
    assert datos["causa_no_avance"] is None  # sin catálogo no hay causa
    assert [a["iwp"] for a in datos["alternativas"]] == ["IWP-111"]


def test_persona_sin_cuadrilla_recibe_aviso(cliente, crear_persona, firmar, obra) -> None:  # noqa: F811
    persona: Persona = crear_persona("sin.cuadrilla@prueba.example", {"PCS": "capataz"})
    cabeceras = auth(firmar(sub=persona.auth_uid, email=persona.correo))
    reporte = _reportar(cliente, cabeceras, obra["pcs"].id, "IWP-111 listo").json()
    eventos = _eventos(cliente, cabeceras, reporte["id"])
    assert eventos[0] == ("paso", {"texto": "No encontré una cuadrilla tuya en este proyecto"})
    assert eventos[-1][1]["avances"] == []


def test_con_claude_usa_su_propuesta_y_reenvia_latidos(
    cliente,
    db,
    obra,  # noqa: F811
    capataz,
    monkeypatch,
) -> None:
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "clave-de-prueba")

    def claude_falso(texto, fotos, ctx, settings):
        yield {"tipo": "latido"}
        yield {"tipo": "propuesta", "propuesta": simulado_proponer(texto, len(fotos), ctx)}

    monkeypatch.setattr(servicio.claude, "proponer", claude_falso)
    reporte = _reportar(cliente, capataz["cabeceras"], obra["pcs"].id, "IWP-111 20 %").json()

    eventos = _eventos(cliente, capataz["cabeceras"], reporte["id"])

    assert ("latido", {}) in eventos
    assert eventos[-1][1]["avances"][0]["avance"] == "0.2000"
    assert db.get(Reporte, reporte["id"]).resultado["modo"] == "claude"


def test_si_claude_falla_responde_con_las_reglas(cliente, db, obra, capataz, monkeypatch) -> None:  # noqa: F811
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "clave-de-prueba")

    def claude_caido(texto, fotos, ctx, settings):
        raise servicio.claude.ErrorAgente("sin conexión")
        yield  # pragma: no cover

    monkeypatch.setattr(servicio.claude, "proponer", claude_caido)
    reporte = _reportar(cliente, capataz["cabeceras"], obra["pcs"].id, "IWP-111 20 %").json()

    eventos = _eventos(cliente, capataz["cabeceras"], reporte["id"])

    pasos = [d["texto"] for t, d in eventos if t == "paso"]
    assert "Me demoré más de lo normal; revisé con las reglas básicas" in pasos
    assert eventos[-1][0] == "resultado"
    assert db.get(Reporte, reporte["id"]).resultado["modo"] == "simulado"


def test_oficina_tecnica_ve_las_fotos_del_reporte_en_el_edp(
    cliente,
    db,
    obra,  # noqa: F811
    capataz,
    como,
    crear_persona,
    firmar,
) -> None:
    """La foto del capataz respalda la línea del EDP para OT; el mandante no la recibe
    (add-edp-review 3.1; RF-EDP-02 y RF-EDP-07)."""
    pcs = obra["pcs"]
    creado = _reportar(
        cliente, capataz["cabeceras"], pcs.id, "IWP-111 montaje: 30 de 100 listos", foto=True
    ).json()
    _eventos(cliente, capataz["cabeceras"], creado["id"])
    [foto] = creado["adjuntos"]
    avance = db.scalar(select(AvancePropuesto).where(AvancePropuesto.reporte_id == creado["id"]))
    avance.fecha = date(2026, 11, 20)
    db.flush()

    ot = como("oficina_tecnica")
    edp = cliente.post(
        f"/contratos/{obra['contrato'].id}/edp", json={"corte": "2026-11-25"}, headers=ot
    ).json()
    [detalle] = [d for linea in edp["lineas"] for d in linea["detalle"] if d.get("fotos")]
    assert detalle["fotos"] == [foto["id"]]
    assert cliente.get(f"/evidencia/{foto['id']}", headers=ot).status_code == 200

    mandante = crear_persona("mandante.fotos@prueba.example", {"PCS": "mandante"})
    mandante.empresa_id = obra["minera"].id
    db.flush()
    cabeceras = auth(firmar(sub=mandante.auth_uid, email=mandante.correo))
    assert cliente.get(f"/evidencia/{foto['id']}", headers=cabeceras).status_code in (403, 404)
    linea = next(lin for lin in edp["lineas"] if lin["detalle"])
    cliente.post(
        f"/edp/{edp['id']}/lineas/{linea['id']}/decision", json={"accion": "validar"}, headers=ot
    )
    assert cliente.post(f"/edp/{edp['id']}/enviar", headers=ot).status_code == 200
    visto = cliente.get(f"/edp/{edp['id']}", headers=cabeceras).json()
    for detalle in (d for lin in visto["lineas"] for d in lin["detalle"]):
        assert not {"fotos", "reporte_id", "avance_id", "explicacion"} & set(detalle)
