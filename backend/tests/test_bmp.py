"""BMP por partida (add-master-data 1.4 y 1.5; RF-BMP-01 a RF-BMP-05)."""

from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy.orm import Session

from app.maestros.bmp import bmp_vigente
from app.models import Contrato, Partida, PlantillaBmp, Proyecto
from app.seed_obra import sembrar_plantillas


@pytest.fixture
def ot(como) -> dict[str, str]:
    return como("oficina_tecnica")


@pytest.fixture
def partida(db: Session, proyectos: dict[str, Proyecto]) -> Partida:
    pcs = proyectos["PCS"]
    contrato = Contrato(proyecto_id=pcs.id, codigo="CT-1", nombre="C", tipo="precio_unitario")
    db.add(contrato)
    db.flush()
    partida = Partida(
        proyecto_id=pcs.id,
        contrato_id=contrato.id,
        codigo="E-01",
        descripcion="Estructura metálica",
        unidad="t",
        cantidad=Decimal(1000),
        precio_unitario=Decimal(1850000),
    )
    db.add(partida)
    db.flush()
    return partida


def _etapa(nombre: str, pago: float, **extra: Any) -> dict[str, Any]:
    return {"nombre": nombre, "pct_fisico": pago, "pct_pago": pago, "evidencia": ["foto"]} | extra


def _estructura(montaje: float = 40, **extra: Any) -> dict[str, Any]:
    return {
        "criterio_medicion": "Peso teórico por marca",
        "unidad": "t",
        "vigente_desde": "2026-10-05",
        "sub_etapas": [
            _etapa("Suministro", 30),
            _etapa("Prearmado", 20),
            _etapa(
                "Montaje",
                montaje,
                documento_exigido="Protocolo de torque",
                pct_pago_sin_documento=70,
            ),
            _etapa("Entrega", 100 - 30 - 20 - montaje),
        ],
    } | extra


def test_definir_bmp_de_estructura_metalica(cliente, ot, partida) -> None:
    respuesta = cliente.put(f"/partidas/{partida.id}/bmp", json=_estructura(), headers=ot)

    assert respuesta.status_code == 200, respuesta.text
    bmp = respuesta.json()
    assert bmp["version"] == 1
    assert [(s["orden"], s["nombre"], s["pct_pago"]) for s in bmp["sub_etapas"]] == [
        (1, "Suministro", 30),
        (2, "Prearmado", 20),
        (3, "Montaje", 40),
        (4, "Entrega", 10),
    ]
    montaje = bmp["sub_etapas"][2]
    assert montaje["documento_exigido"] == "Protocolo de torque"
    assert montaje["pct_pago_sin_documento"] == 70
    assert cliente.get(f"/partidas/{partida.id}/bmp", headers=ot).json() == bmp


@pytest.mark.parametrize(
    ("montaje", "mensaje"),
    [
        (35, "Los % de pago suman 95 %; faltan 5 % para 100 %."),
        (42.5, "Los % de pago suman 102,5 %; sobran 2,5 %."),
    ],
)
def test_pago_que_no_suma_cien_no_se_guarda(cliente, ot, partida, montaje, mensaje) -> None:
    datos = _estructura()
    datos["sub_etapas"][2]["pct_pago"] = montaje

    respuesta = cliente.put(f"/partidas/{partida.id}/bmp", json=datos, headers=ot)

    assert respuesta.status_code == 422
    error = respuesta.json()["detail"][0]
    assert error["campo"] == "sub_etapas"
    assert error["mensaje"] == mensaje
    assert cliente.get(f"/partidas/{partida.id}/bmp", headers=ot).json() is None


def test_documento_sin_porcentaje_paga_cero_y_sin_documento_no_aplica(cliente, ot, partida) -> None:
    datos = _estructura()
    datos["sub_etapas"][2].pop("pct_pago_sin_documento")
    datos["sub_etapas"][0]["pct_pago_sin_documento"] = 50

    bmp = cliente.put(f"/partidas/{partida.id}/bmp", json=datos, headers=ot).json()

    assert bmp["sub_etapas"][2]["pct_pago_sin_documento"] == 0
    assert bmp["sub_etapas"][0]["pct_pago_sin_documento"] is None


def test_cambio_crea_version_y_conserva_la_anterior(cliente, ot, partida, db: Session) -> None:
    v1 = cliente.put(f"/partidas/{partida.id}/bmp", json=_estructura(), headers=ot).json()
    v2 = cliente.put(
        f"/partidas/{partida.id}/bmp",
        json=_estructura(montaje=45, vigente_desde="2026-12-01"),
        headers=ot,
    ).json()

    assert (v1["version"], v2["version"]) == (1, 2)
    versiones = cliente.get(f"/partidas/{partida.id}/bmp/versiones", headers=ot).json()
    assert [v["version"] for v in versiones] == [2, 1]
    assert versiones[1] == v1
    # El EDP de noviembre usa la versión 1 y el de diciembre la 2.
    assert bmp_vigente(db, partida.id, date(2026, 11, 25)).id == v1["id"]
    assert bmp_vigente(db, partida.id, date(2026, 12, 25)).id == v2["id"]
    assert bmp_vigente(db, partida.id, date(2026, 9, 1)) is None


def test_vigencia_anterior_a_la_ultima_version_se_rechaza(cliente, ot, partida) -> None:
    cliente.put(f"/partidas/{partida.id}/bmp", json=_estructura(), headers=ot)
    respuesta = cliente.put(
        f"/partidas/{partida.id}/bmp",
        json=_estructura(vigente_desde="2026-09-01"),
        headers=ot,
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["campo"] == "vigente_desde"


def test_plantilla_se_copia_y_queda_independiente(cliente, ot, partida, db: Session) -> None:
    sembrar_plantillas(db)
    plantillas = cliente.get(f"/proyectos/{partida.proyecto_id}/plantillas-bmp", headers=ot).json()
    assert {p["codigo"] for p in plantillas} == {
        "estructura_metalica",
        "piping",
        "electrico",
        "equipos",
        "obras_civiles",
    }
    piping = next(p for p in plantillas if p["codigo"] == "piping")

    copia = cliente.post(
        f"/partidas/{partida.id}/bmp/plantilla", json={"plantilla_id": piping["id"]}, headers=ot
    )
    assert copia.status_code == 200, copia.text
    assert copia.json()["plantilla_id"] == piping["id"]
    assert copia.json()["unidad"] == "t"  # la unidad es la de la partida

    plantilla = db.get(PlantillaBmp, piping["id"])
    plantilla.sub_etapas = [_etapa("Todo", 100)]
    db.flush()
    actual = cliente.get(f"/partidas/{partida.id}/bmp", headers=ot).json()
    assert [s["nombre"] for s in actual["sub_etapas"]] == [
        s["nombre"] for s in piping["sub_etapas"]
    ]


@pytest.mark.parametrize(
    ("rol", "ver", "editar"),
    [
        ("oficina_tecnica", 200, 200),
        ("admin", 200, 200),
        ("mandante", 200, 403),
        ("lectura", 200, 403),
        ("capataz", 403, 403),
    ],
)
def test_permisos_del_modulo_bmp(cliente, como, partida, rol, ver, editar) -> None:
    cabeceras = como(rol)
    assert cliente.get(f"/partidas/{partida.id}/bmp", headers=cabeceras).status_code == ver
    respuesta = cliente.put(f"/partidas/{partida.id}/bmp", json=_estructura(), headers=cabeceras)
    assert respuesta.status_code == editar


def test_partida_de_otro_proyecto_es_inexistente(cliente, como, partida) -> None:
    ajeno = como("oficina_tecnica", "ACN")
    assert cliente.get(f"/partidas/{partida.id}/bmp", headers=ajeno).status_code == 404


def test_resumen_de_bmp_del_proyecto_sin_precios(cliente, ot, como, partida) -> None:
    cliente.put(f"/partidas/{partida.id}/bmp", json=_estructura(), headers=ot)
    ruta = f"/proyectos/{partida.proyecto_id}/bmp"

    resumen = cliente.get(ruta, headers=como("mandante"))

    assert resumen.status_code == 200
    assert resumen.json() == [
        {
            "partida_id": partida.id,
            "contrato_id": partida.contrato_id,
            "codigo": "E-01",
            "descripcion": "Estructura metálica",
            "unidad": "t",
            "activo": True,
            "version": 1,
            "vigente_desde": "2026-10-05",
            "sub_etapas": 4,
        }
    ]
    assert cliente.get(ruta, headers=como("capataz")).status_code == 403
