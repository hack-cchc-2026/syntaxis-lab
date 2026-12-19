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
    IndiceUf,
    Iwp,
    Partida,
    Proyecto,
    SubEtapa,
)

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
    contrato = Contrato(
        proyecto_id=pcs.id,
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
    return {"contrato": contrato, "partida": partida, "iwp": iwp, "bmp": bmp, "pcs": pcs}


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

    segundo = _armar(cliente, ot, obra["contrato"], CORTE_1).json()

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


def test_mandante_ve_pero_no_arma(cliente, ot, como, obra, db) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1")
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()
    mandante = como("mandante")

    assert cliente.get(f"/edp/{edp['id']}", headers=mandante).status_code == 200
    assert _armar(cliente, mandante, obra["contrato"], CORTE_1).status_code == 403
