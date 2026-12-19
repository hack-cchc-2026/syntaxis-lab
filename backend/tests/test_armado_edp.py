"""Armado del EDP al corte, BMP congelada e inmutabilidad (add-edp-review 1.3; RF-EDP-01, -05)."""

from datetime import date
from decimal import Decimal as D
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    AvancePropuesto,
    Bmp,
    Contrato,
    Cuadrilla,
    Cwa,
    Cwp,
    Edp,
    Empresa,
    IndiceUf,
    Iwp,
    Partida,
    Proyecto,
    SubEtapa,
)
from tests.conftest import auth

CORTE_1 = date(2026, 11, 25)
CORTE_2 = date(2026, 12, 25)


@pytest.fixture
def ot(como) -> dict[str, str]:
    return como("oficina_tecnica")


def _bmp(db: Session, partida: Partida, version: int, desde: date, montaje: int) -> Bmp:
    bmp = Bmp(
        proyecto_id=partida.proyecto_id,
        partida_id=partida.id,
        version=version,
        vigente_desde=desde,
        criterio_medicion="Peso teórico por marca",
        unidad="t",
        sub_etapas=[
            SubEtapa(orden=1, nombre="Montaje", pct_fisico=montaje, pct_pago=montaje, evidencia=[]),
            SubEtapa(
                orden=2,
                nombre="Apernado y torque",
                pct_fisico=100 - montaje,
                pct_pago=100 - montaje,
                evidencia=["foto", "documento"],
                documento_exigido="Protocolo de torque firmado",
                pct_pago_sin_documento=D(70),
            ),
        ],
    )
    db.add(bmp)
    db.flush()
    return bmp


@pytest.fixture
def obra(db: Session, proyectos: dict[str, Proyecto]) -> dict[str, Any]:
    pcs = proyectos["PCS"]
    minera = Empresa(rut="77777777-7", razon_social="Minera ficticia", tipo="mandante")
    otra = Empresa(rut="66666666-6", razon_social="Otra minera ficticia", tipo="mandante")
    db.add_all([minera, otra])
    db.flush()
    contrato = Contrato(
        proyecto_id=pcs.id,
        mandante_id=minera.id,
        codigo="CT-1",
        nombre="Montaje",
        tipo="precio_unitario",
        moneda="CLP",
        reajuste="uf",
        uf_base=D(38_000),
        retencion_pct=D(5),
        anticipo_pct=D(10),
        amortizacion_pct=D(10),
    )
    db.add(contrato)
    db.flush()
    partida = Partida(
        proyecto_id=pcs.id,
        contrato_id=contrato.id,
        codigo="E-01",
        descripcion="Montaje de estructura metálica",
        unidad="t",
        cantidad=D(1000),
        precio_unitario=D(1_850_000),
    )
    cuadrilla = Cuadrilla(proyecto_id=pcs.id, codigo="C1", nombre="Estructuras", especialidad="E")
    cwa = Cwa(proyecto_id=pcs.id, codigo="CWA-1", nombre="Área 1")
    db.add_all([partida, cuadrilla, cwa])
    db.flush()
    cwp = Cwp(proyecto_id=pcs.id, cwa_id=cwa.id, codigo="CWP-1", nombre="Estructura")
    db.add(cwp)
    db.flush()
    iwp = Iwp(
        proyecto_id=pcs.id,
        cwp_id=cwp.id,
        partida_id=partida.id,
        cuadrilla_id=cuadrilla.id,
        codigo="IWP-111",
        nombre="Marcos eje 1 a 4",
        cantidad=D(100),
    )
    db.add_all(
        [iwp, IndiceUf(fecha=CORTE_1, valor=D(38_000)), IndiceUf(fecha=CORTE_2, valor=D(38_760))]
    )
    db.flush()
    bmp = _bmp(db, partida, 1, date(2026, 10, 5), montaje=60)
    return {
        "contrato": contrato,
        "partida": partida,
        "iwp": iwp,
        "bmp": bmp,
        "pcs": pcs,
        "minera": minera,
        "otra": otra,
    }


@pytest.fixture
def mandante_de(crear_persona, firmar, db: Session):
    """Cabeceras de una persona mandante de PCS que pertenece a `empresa`."""

    def _mandante(empresa: Empresa) -> dict[str, str]:
        persona = crear_persona(f"mandante.{empresa.id}@prueba.example", {"PCS": "mandante"})
        persona.empresa_id = empresa.id
        db.flush()
        return auth(firmar(sub=persona.auth_uid, email=persona.correo))

    return _mandante


def _avance(db: Session, obra: dict[str, Any], orden: int, fecha: date, avance: str, **extra: Any):
    db.add(
        AvancePropuesto(
            proyecto_id=obra["pcs"].id,
            iwp_id=obra["iwp"].id,
            sub_etapa_orden=orden,
            fecha=fecha,
            avance=D(avance),
            **({"estado": "validado"} | extra),
        )
    )
    db.flush()


def _armar(cliente: TestClient, cabeceras: dict[str, str], contrato: Contrato, corte: date):
    return cliente.post(
        f"/contratos/{contrato.id}/edp", json={"corte": corte.isoformat()}, headers=cabeceras
    )


def test_arma_el_edp_con_montos_del_codigo(cliente, ot, obra, db) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1")
    _avance(db, obra, 2, date(2026, 11, 24), "0.5", estado="propuesto", confianza=D("0.92"))

    respuesta = _armar(cliente, ot, obra["contrato"], CORTE_1)

    assert respuesta.status_code == 201, respuesta.text
    edp = respuesta.json()
    assert (edp["numero"], edp["revision"], edp["estado"]) == (1, 0, "en_revision")
    [linea] = edp["lineas"]
    assert linea["bmp_id"] == obra["bmp"].id
    # 100 t montadas al 60 % y torque al 50 % sin protocolo: se paga el 70 % de esa parte.
    assert linea["cantidad_periodo"] == 74
    assert linea["monto_periodo"] == 136_900_000
    assert linea["pendiente_documento"] == 6
    assert linea["requiere_revision"] is True
    assert linea["motivo_revision"] == "Falta Protocolo de torque firmado"
    assert edp["bruto"] == 136_900_000
    assert edp["reajuste"] == 0  # UF del corte igual a la base
    assert edp["retencion"] == 6_845_000
    assert edp["amortizacion"] == 13_690_000
    assert edp["neto"] == 116_365_000


def test_avance_bajo_el_umbral_va_a_revision(cliente, ot, obra, db) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "0.5", estado="propuesto", confianza=D("0.6"))

    linea = _armar(cliente, ot, obra["contrato"], CORTE_1).json()["lineas"][0]

    assert linea["monto_periodo"] == 55_500_000  # se arma igual; OT decide en la bandeja
    assert linea["motivo_revision"] == "Avance propuesto con confianza 60 %, bajo el umbral"


def test_volver_a_armar_en_revision_reemplaza_el_borrador(cliente, ot, obra, db) -> None:
    _armar(cliente, ot, obra["contrato"], CORTE_1)
    _avance(db, obra, 1, date(2026, 11, 22), "1")

    primero_id = db.scalar(select(Edp.id).where(Edp.contrato_id == obra["contrato"].id))
    segundo = _armar(cliente, ot, obra["contrato"], CORTE_1).json()

    assert segundo["id"] == primero_id
    assert segundo["numero"] == 1
    assert segundo["lineas"][0]["monto_periodo"] == 111_000_000
    total = db.scalar(
        select(func.count()).select_from(Edp).where(Edp.contrato_id == obra["contrato"].id)
    )
    assert total == 1


def test_enviado_queda_inmutable_con_su_bmp(cliente, ot, obra, db) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1")
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()

    enviado = cliente.post(f"/edp/{edp['id']}/enviar", headers=ot)
    assert enviado.status_code == 200, enviado.text
    assert enviado.json()["estado"] == "enviado"

    # Cambia la BMP y llega más avance: el EDP enviado no cambia.
    _bmp(db, obra["partida"], 2, date(2026, 11, 1), montaje=50)
    _avance(db, obra, 2, date(2026, 11, 24), "1", documento_presente=True)
    otra_vez = _armar(cliente, ot, obra["contrato"], CORTE_1)
    assert otra_vez.status_code == 409
    assert "ya se envió" in otra_vez.json()["detail"]["mensaje"]
    assert cliente.post(f"/edp/{edp['id']}/enviar", headers=ot).status_code == 409

    guardado = cliente.get(f"/edp/{edp['id']}", headers=ot).json()
    assert guardado["lineas"][0]["bmp_id"] == obra["bmp"].id
    assert guardado["lineas"][0]["monto_periodo"] == 111_000_000
    assert guardado["neto"] == edp["neto"]


def test_siguiente_edp_paga_la_diferencia(cliente, ot, obra, db) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1")
    _avance(db, obra, 2, date(2026, 11, 24), "0.5")
    primero = _armar(cliente, ot, obra["contrato"], CORTE_1).json()
    cliente.post(f"/edp/{primero['id']}/enviar", headers=ot)

    _avance(db, obra, 2, date(2026, 12, 20), "1", documento_presente=True)
    segundo = _armar(cliente, ot, obra["contrato"], CORTE_2)

    assert segundo.status_code == 201, segundo.text
    edp = segundo.json()
    assert (edp["numero"], edp["periodo_desde"]) == (2, "2026-11-26")
    linea = edp["lineas"][0]
    assert (linea["cantidad_anterior"], linea["cantidad_periodo"]) == (74, 26)
    assert linea["monto_periodo"] == 48_100_000
    assert linea["monto_acumulado"] == 185_000_000
    assert linea["requiere_revision"] is False
    assert edp["reajuste"] == 962_000  # 48.100.000 × (38.760 / 38.000 − 1)


def test_sin_uf_al_corte_no_se_arma(cliente, ot, obra, db) -> None:
    respuesta = _armar(cliente, ot, obra["contrato"], date(2026, 11, 1))

    assert respuesta.status_code == 409
    assert respuesta.json()["detail"]["mensaje"] == "Falta el valor de la UF al 01-11-2026."


def test_capataz_no_ve_el_edp(cliente, ot, como, obra, db) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1")
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()
    capataz = como("capataz")

    assert cliente.get(f"/edp/{edp['id']}", headers=capataz).status_code == 403
    assert cliente.get(f"/contratos/{obra['contrato'].id}/edp", headers=capataz).status_code == 403
    assert _armar(cliente, capataz, obra["contrato"], CORTE_1).status_code == 403
    assert cliente.post(f"/edp/{edp['id']}/enviar", headers=capataz).status_code == 403


def test_mandante_ve_solo_los_edp_de_su_empresa(cliente, ot, mandante_de, obra, db) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1")
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()
    propio = mandante_de(obra["minera"])
    ajeno = mandante_de(obra["otra"])
    assert cliente.post(f"/edp/{edp['id']}/enviar", headers=ot).status_code == 200

    assert cliente.get(f"/edp/{edp['id']}", headers=propio).status_code == 200
    assert _armar(cliente, propio, obra["contrato"], CORTE_1).status_code == 403
    # Otro mandante en el mismo proyecto no ve el EDP: se responde como inexistente.
    assert cliente.get(f"/edp/{edp['id']}", headers=ajeno).status_code == 404
    assert cliente.get(f"/contratos/{obra['contrato'].id}/edp", headers=ajeno).status_code == 404
    assert cliente.get(f"/proyectos/{obra['pcs'].id}/edp", headers=ajeno).json() == []


def test_mandante_no_ve_el_borrador_ni_lo_interno(cliente, ot, mandante_de, obra, db) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1", estado="propuesto", confianza=D("0.6"))
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()
    mandante = mandante_de(obra["minera"])

    # En revisión es un borrador de oficina técnica: para el mandante no existe todavía.
    assert cliente.get(f"/edp/{edp['id']}", headers=mandante).status_code == 404
    assert cliente.get(f"/contratos/{obra['contrato'].id}/edp", headers=mandante).json() == []
    assert cliente.get(f"/proyectos/{obra['pcs'].id}/edp", headers=mandante).json() == []

    edp = _decidir(cliente, ot, edp, accion="observar", comentario="Interno de OT").json()
    assert _decidir(cliente, ot, edp, accion="validar").status_code == 200
    assert cliente.post(f"/edp/{edp['id']}/enviar", headers=ot).status_code == 200

    visto = cliente.get(f"/edp/{edp['id']}", headers=mandante).json()
    detalle = visto["lineas"][0]["detalle"][0]
    assert not {"confianza", "comentario", "explicacion", "estado", "avance_id", "fotos"} & set(
        detalle
    )
    assert visto["lineas"][0]["motivo_revision"] is None
    assert len(cliente.get(f"/proyectos/{obra['pcs'].id}/edp", headers=mandante).json()) == 1


def _decidir(cliente, cabeceras, edp: dict[str, Any], **datos: Any):
    linea = edp["lineas"][0]["id"]
    return cliente.post(f"/edp/{edp['id']}/lineas/{linea}/decision", json=datos, headers=cabeceras)


def test_validar_parcial_paga_el_70_y_deja_el_resto(cliente, ot, obra, db) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1", estado="propuesto", confianza=D("0.6"))
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()
    assert edp["lineas"][0]["requiere_revision"] is True

    respuesta = _decidir(cliente, ot, edp, accion="validar_parcial", porcentaje=70)

    assert respuesta.status_code == 200, respuesta.text
    linea = respuesta.json()["lineas"][0]
    assert linea["cantidad_periodo"] == 42  # 60 t × 70 %
    assert linea["monto_periodo"] == 77_700_000
    assert linea["requiere_revision"] is False
    assert linea["detalle"][0]["estado"] == "validado_parcial"
    assert linea["detalle"][0]["pendiente_validacion"] == "18.000"


def test_pedir_respaldo_necesita_comentario_y_deja_la_partida_en_la_bandeja(
    cliente, ot, obra, db
) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1", estado="propuesto", confianza=D("0.6"))
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()

    sin_comentario = _decidir(cliente, ot, edp, accion="pedir_respaldo")
    assert sin_comentario.status_code == 409
    assert sin_comentario.json()["detail"]["campo"] == "comentario"

    con_comentario = _decidir(
        cliente, ot, edp, accion="pedir_respaldo", comentario="Falta foto de pernos"
    )
    linea = con_comentario.json()["lineas"][0]
    assert linea["motivo_revision"] == "Respaldo pedido al capataz"
    assert linea["detalle"][0]["comentario"] == "Falta foto de pernos"


def test_no_se_envia_con_partidas_por_revisar(cliente, ot, obra, db) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1", estado="propuesto", confianza=D("0.6"))
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()

    respuesta = cliente.post(f"/edp/{edp['id']}/enviar", headers=ot)

    assert respuesta.status_code == 409
    assert respuesta.json()["detail"]["mensaje"] == (
        "Hay partidas por revisar antes de enviar: E-01."
    )


def test_validar_en_lote_sobre_el_umbral(cliente, ot, obra, db) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1", estado="propuesto", confianza=D("0.92"))
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()

    respuesta = cliente.post(f"/edp/{edp['id']}/validar-lote", headers=ot)

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["validados"] == 1
    assert respuesta.json()["edp"]["lineas"][0]["detalle"][0]["estado"] == "validado"


def test_enviar_valida_lo_que_esta_sobre_el_umbral(cliente, ot, obra, db) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1", estado="propuesto", confianza=D("0.92"))
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()

    enviado = cliente.post(f"/edp/{edp['id']}/enviar", headers=ot).json()

    assert enviado["estado"] == "enviado"
    assert enviado["lineas"][0]["detalle"][0]["estado"] == "validado"
    estado = db.scalar(select(AvancePropuesto.estado))
    assert estado == "validado"


def test_capataz_no_decide(cliente, ot, como, obra, db) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1", estado="propuesto", confianza=D("0.6"))
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()

    assert _decidir(cliente, como("capataz"), edp, accion="validar").status_code == 403
    assert _decidir(cliente, como("mandante"), edp, accion="validar").status_code == 403


def test_lista_del_proyecto_para_el_mandante(cliente, ot, como, mandante_de, obra, db) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1", estado="propuesto", confianza=D("0.6"))
    armado = _armar(cliente, ot, obra["contrato"], CORTE_1).json()

    interna = cliente.get(f"/proyectos/{obra['pcs'].id}/edp", headers=ot).json()
    resumen = [(e["contrato_codigo"], e["numero"], e["por_revisar"]) for e in interna]
    assert resumen == [("CT-1", 1, 1)]

    _decidir(cliente, ot, armado, accion="validar")
    cliente.post(f"/edp/{armado['id']}/enviar", headers=ot)
    lista = cliente.get(f"/proyectos/{obra['pcs'].id}/edp", headers=mandante_de(obra["minera"]))

    assert lista.status_code == 200, lista.text
    [edp] = lista.json()
    assert (edp["contrato_codigo"], edp["numero"], edp["estado"]) == ("CT-1", 1, "enviado")
    capataz = cliente.get(f"/proyectos/{obra['pcs'].id}/edp", headers=como("capataz"))
    assert capataz.status_code == 403


def test_validacion_parcial_no_se_repite_en_el_siguiente_periodo(cliente, ot, obra, db) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1", estado="propuesto", confianza=D("0.6"))
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()
    edp = _decidir(cliente, ot, edp, accion="validar_parcial", porcentaje=70).json()
    assert edp["lineas"][0]["cantidad_periodo"] == 42
    cliente.post(f"/edp/{edp['id']}/enviar", headers=ot)

    # Sin avance nuevo, el EDP siguiente paga completo el 30 % que quedó pendiente.
    siguiente = _armar(cliente, ot, obra["contrato"], CORTE_2).json()

    linea = siguiente["lineas"][0]
    assert (linea["cantidad_anterior"], linea["cantidad_periodo"]) == (42, 18)
    assert linea["cantidad_acumulada"] == 60
