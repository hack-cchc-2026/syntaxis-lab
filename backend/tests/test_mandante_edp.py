"""Decisión del mandante, revisión del EDP devuelto y memoria de sus observaciones
(add-edp-review 3.3 y 3.4; RF-EDP-05, RF-EDP-06, RF-EDP-08, RF-ROL-05)."""

from datetime import date
from decimal import Decimal as D
from typing import Any

from tests.test_armado_edp import (  # noqa: F401
    CORTE_1,
    CORTE_2,
    _armar,
    _avance,
    _decidir,
    mandante_de,
    obra,
    ot,
)

PROTOCOLO = "Falta el protocolo de torque firmado de los pernos"


def _enviado(cliente, ot, db, obra) -> dict[str, Any]:  # noqa: F811
    _avance(db, obra, 1, date(2026, 11, 20), "1")
    _avance(db, obra, 2, date(2026, 11, 24), "0.5")  # sin protocolo: queda pendiente
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()
    respuesta = cliente.post(f"/edp/{edp['id']}/enviar", headers=ot)
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def _decide(cliente, cabeceras, edp: dict[str, Any], decision: str, comentario: str | None = None):
    linea = edp["lineas"][0]["id"]
    return cliente.post(
        f"/edp/{edp['id']}/lineas/{linea}/mandante",
        json={"decision": decision, "comentario": comentario},
        headers=cabeceras,
    )


def test_mandante_aprueba_el_edp_completo(cliente, ot, obra, db, mandante_de) -> None:  # noqa: F811
    propio = mandante_de(obra["minera"])  # antes de las requests: un 409 deshace lo no guardado
    edp = _enviado(cliente, ot, db, obra)

    respuesta = cliente.post(f"/edp/{edp['id']}/aprobar", headers=propio)

    assert respuesta.status_code == 200, respuesta.text
    aprobado = respuesta.json()
    assert aprobado["estado"] == "aprobado"
    assert {linea["decision_mandante"] for linea in aprobado["lineas"]} == {"aprobada"}
    assert aprobado["neto"] == edp["neto"]
    otra_vez = cliente.post(f"/edp/{edp['id']}/aprobar", headers=propio)
    assert otra_vez.status_code == 409


def test_solo_el_mandante_del_contrato_decide(
    cliente,
    ot,  # noqa: F811
    obra,  # noqa: F811
    db,
    mandante_de,  # noqa: F811
    como,
) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1")
    borrador = _armar(cliente, ot, obra["contrato"], CORTE_1).json()
    propio, ajeno = mandante_de(obra["minera"]), mandante_de(obra["otra"])
    # El borrador en revisión no existe para el mandante.
    assert _decide(cliente, propio, borrador, "aprobada").status_code == 404

    edp = cliente.post(f"/edp/{borrador['id']}/enviar", headers=ot).json()
    assert _decide(cliente, ajeno, edp, "aprobada").status_code == 404
    assert cliente.post(f"/edp/{edp['id']}/aprobar", headers=ajeno).status_code == 404
    assert _decide(cliente, ot, edp, "aprobada").status_code == 403
    assert _decide(cliente, como("gerencia"), edp, "aprobada").status_code == 403
    assert _decide(cliente, como("capataz"), edp, "aprobada").status_code == 403
    assert cliente.post(f"/edp/{edp['id']}/devolver", headers=como("gerencia")).status_code == 403


def test_observar_exige_comentario_y_bloquea_la_aprobacion(
    cliente,
    ot,  # noqa: F811
    obra,  # noqa: F811
    db,
    mandante_de,  # noqa: F811
) -> None:
    propio = mandante_de(obra["minera"])  # antes de las requests: un 409 deshace lo no guardado
    edp = _enviado(cliente, ot, db, obra)

    sin_comentario = _decide(cliente, propio, edp, "rechazada")
    assert sin_comentario.status_code == 409
    assert sin_comentario.json()["detail"]["campo"] == "comentario"
    assert cliente.post(f"/edp/{edp['id']}/devolver", headers=propio).status_code == 409

    respuesta = _decide(cliente, propio, edp, "rechazada", PROTOCOLO)
    assert respuesta.status_code == 200, respuesta.text
    [linea] = respuesta.json()["lineas"]
    assert (linea["decision_mandante"], linea["comentario_mandante"]) == ("rechazada", PROTOCOLO)
    # La respuesta al mandante no trae lo interno de oficina técnica.
    assert linea["motivo_revision"] is None
    assert all("estado" not in d and "confianza" not in d for d in linea["detalle"])

    bloqueo = cliente.post(f"/edp/{edp['id']}/aprobar", headers=propio)
    assert bloqueo.status_code == 409
    assert "E-01" in bloqueo.json()["detail"]["mensaje"]


def test_devuelto_vuelve_a_la_bandeja_en_una_revision(
    cliente,
    ot,  # noqa: F811
    obra,  # noqa: F811
    db,
    mandante_de,  # noqa: F811
) -> None:
    propio = mandante_de(obra["minera"])  # antes de las requests: un 409 deshace lo no guardado
    edp = _enviado(cliente, ot, db, obra)
    _decide(cliente, propio, edp, "rechazada", PROTOCOLO)
    devuelto = cliente.post(f"/edp/{edp['id']}/devolver", headers=propio)
    assert devuelto.json()["estado"] == "observado"

    # No se arma el siguiente sin corregir el observado.
    siguiente = _armar(cliente, ot, obra["contrato"], CORTE_2)
    assert siguiente.status_code == 409
    assert siguiente.json()["detail"]["campo"] == "corte"

    respuesta = cliente.post(f"/edp/{edp['id']}/revision", headers=ot)
    assert respuesta.status_code == 201, respuesta.text
    revision = respuesta.json()
    assert (revision["numero"], revision["revision"], revision["estado"]) == (1, 1, "en_revision")
    assert revision["neto"] == edp["neto"]
    [linea] = revision["lineas"]
    assert linea["requiere_revision"] is True
    assert linea["motivo_revision"].startswith(
        f"El mandante rechazó esta partida en el EDP 1: «{PROTOCOLO}»"
    )
    assert "Avance observado por el mandante" in linea["motivo_revision"]
    assert "Riesgo de rechazo" not in linea["motivo_revision"]
    assert cliente.post(f"/edp/{edp['id']}/revision", headers=ot).status_code == 409

    # Oficina técnica resuelve (aquí valida igual) y la revisión se envía y se aprueba.
    validada = _decidir(cliente, ot, revision, accion="validar").json()
    assert validada["lineas"][0]["requiere_revision"] is False
    enviada = cliente.post(f"/edp/{revision['id']}/enviar", headers=ot)
    assert enviada.status_code == 200, enviada.text
    aprobada = cliente.post(f"/edp/{revision['id']}/aprobar", headers=propio)
    assert aprobada.json()["estado"] == "aprobado"


def test_memoria_marca_riesgo_en_el_siguiente_edp(
    cliente,
    ot,  # noqa: F811
    obra,  # noqa: F811
    db,
    mandante_de,  # noqa: F811
) -> None:
    propio = mandante_de(obra["minera"])  # antes de las requests: un 409 deshace lo no guardado
    edp = _enviado(cliente, ot, db, obra)
    _decide(cliente, propio, edp, "rechazada", PROTOCOLO)
    cliente.post(f"/edp/{edp['id']}/devolver", headers=propio)
    revision = cliente.post(f"/edp/{edp['id']}/revision", headers=ot).json()
    _decidir(cliente, ot, revision, accion="validar")
    cliente.post(f"/edp/{revision['id']}/enviar", headers=ot)
    cliente.post(f"/edp/{revision['id']}/aprobar", headers=propio)

    # En diciembre llega más torque, otra vez sin protocolo, con confianza alta.
    _avance(db, obra, 2, date(2026, 12, 10), "0.8", estado="propuesto", confianza=D("0.95"))
    siguiente = _armar(cliente, ot, obra["contrato"], CORTE_2).json()

    [linea] = siguiente["lineas"]
    assert linea["requiere_revision"] is True
    assert linea["motivo_revision"].startswith(
        f"Riesgo de rechazo: el mandante rechazó esta partida en el EDP 1 por «{PROTOCOLO}»"
    )
    # Sin documentos pendientes no hay riesgo que anticipar.
    _decidir(cliente, ot, siguiente, accion="validar")
    resuelto = cliente.get(f"/edp/{siguiente['id']}", headers=ot).json()
    assert resuelto["lineas"][0]["requiere_revision"] is False


def test_la_revision_conserva_la_validacion_parcial(
    cliente,
    ot,  # noqa: F811
    obra,  # noqa: F811
    db,
    mandante_de,  # noqa: F811
) -> None:
    propio = mandante_de(obra["minera"])
    _avance(db, obra, 1, date(2026, 11, 20), "1", estado="propuesto", confianza=D("0.6"))
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()
    edp = _decidir(cliente, ot, edp, accion="validar_parcial", porcentaje=70).json()
    enviado = cliente.post(f"/edp/{edp['id']}/enviar", headers=ot).json()
    _decide(cliente, propio, enviado, "observada", "Mostrar la foto del eje 4")
    cliente.post(f"/edp/{enviado['id']}/devolver", headers=propio)

    revision = cliente.post(f"/edp/{enviado['id']}/revision", headers=ot).json()

    assert revision["neto"] == enviado["neto"]
    assert revision["lineas"][0]["monto_periodo"] == enviado["lineas"][0]["monto_periodo"]
