"""Mantenedores de datos maestros (add-master-data 1.1 y 1.2; RF-MAN-01 a RF-MAN-10).

Incluye los permisos: el capataz no accede a contratos ni partidas porque traen precios
(RF-ROL-07).
"""

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.maestros.turnos import asignacion_del_capataz
from app.models import Auditoria, Contrato, Iwp, Partida, Proyecto

Cabeceras = dict[str, str]
CHILE = ZoneInfo("America/Santiago")


@pytest.fixture
def ot(como) -> Cabeceras:
    return como("oficina_tecnica")


@pytest.fixture
def admin(como) -> Cabeceras:
    return como("admin")


@pytest.fixture
def pcs(proyectos: dict[str, Proyecto]) -> int:
    return proyectos["PCS"].id


def _contrato(cliente: TestClient, cabeceras: Cabeceras, proyecto_id: int, **extra: Any):
    datos = {"codigo": "CT-1", "nombre": "Contrato de prueba", "tipo": "precio_unitario"}
    return cliente.post(
        f"/proyectos/{proyecto_id}/contratos", json=datos | extra, headers=cabeceras
    )


def _partida(cliente: TestClient, cabeceras: Cabeceras, contrato_id: int, **extra: Any):
    datos = {
        "codigo": "E-01",
        "descripcion": "Montaje de estructura metálica",
        "unidad": "t",
        "cantidad": 1000,
        "precio_unitario": 1850000,
    }
    return cliente.post(f"/contratos/{contrato_id}/partidas", json=datos | extra, headers=cabeceras)


def test_ot_crea_contrato_a_precio_unitario(cliente, ot, pcs, db: Session) -> None:
    respuesta = _contrato(
        cliente, ot, pcs, retencion_pct=5, anticipo_pct=10, reajuste="uf", dia_corte=25
    )

    assert respuesta.status_code == 201, respuesta.text
    contrato = respuesta.json()
    assert contrato["retencion_pct"] == 5
    assert contrato["anticipo_pct"] == 10
    assert contrato["reajuste"] == "uf"
    lista = cliente.get(f"/proyectos/{pcs}/contratos", headers=ot).json()
    assert [c["codigo"] for c in lista] == ["CT-1"]
    auditoria = db.scalar(
        select(Auditoria).where(
            Auditoria.entidad == "contrato", Auditoria.entidad_id == str(contrato["id"])
        )
    )
    assert auditoria is not None and auditoria.accion == "crear"


@pytest.mark.parametrize(("retencion", "mensaje"), [(120, "menor o igual a 100"), (-1, "mayor")])
def test_retencion_invalida_no_se_guarda(cliente, ot, pcs, retencion, mensaje) -> None:
    respuesta = _contrato(cliente, ot, pcs, retencion_pct=retencion)

    assert respuesta.status_code == 422
    error = respuesta.json()["detail"][0]
    assert error["campo"] == "retencion_pct"
    assert mensaje in error["mensaje"]
    assert cliente.get(f"/proyectos/{pcs}/contratos", headers=ot).json() == []


def test_campo_obligatorio_en_espanol(cliente, ot, pcs) -> None:
    respuesta = cliente.post(
        f"/proyectos/{pcs}/contratos", json={"codigo": "X", "nombre": "Sin tipo"}, headers=ot
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["detail"] == [
        {"loc": ["body", "tipo"], "campo": "tipo", "tipo": "missing", "mensaje": "Es obligatorio"}
    ]


def test_codigo_de_partida_duplicado_indica_cual(cliente, ot, pcs) -> None:
    contrato_id = _contrato(cliente, ot, pcs).json()["id"]
    assert _partida(cliente, ot, contrato_id).status_code == 201

    repetida = _partida(cliente, ot, contrato_id, descripcion="Otra descripción")

    assert repetida.status_code == 409
    assert repetida.json()["detail"] == {
        "codigo": "duplicado",
        "campo": "codigo",
        "mensaje": "Ya existe la partida E-01: Montaje de estructura metálica",
    }
    otro_contrato = _contrato(cliente, ot, pcs, codigo="CT-2").json()["id"]
    assert _partida(cliente, ot, otro_contrato).status_code == 201


def test_total_de_la_partida_lo_calcula_el_codigo(cliente, ot, pcs) -> None:
    contrato_id = _contrato(cliente, ot, pcs).json()["id"]
    partida = _partida(cliente, ot, contrato_id, cantidad=1000.5, precio_unitario=1850000).json()
    assert partida["total"] == 1_850_925_000.0


@pytest.mark.parametrize(
    ("rol", "ver", "crear"),
    [
        ("admin", 200, 201),
        ("oficina_tecnica", 200, 201),
        ("gerencia", 200, 403),
        ("planificacion", 200, 403),
        ("lectura", 200, 403),
        ("mandante", 403, 403),
        ("capataz", 403, 403),
    ],
)
def test_permisos_del_modulo_mantenedores(cliente, como, pcs, rol, ver, crear) -> None:
    cabeceras = como(rol)
    assert cliente.get(f"/proyectos/{pcs}/contratos", headers=cabeceras).status_code == ver
    assert _contrato(cliente, cabeceras, pcs).status_code == crear


def test_capataz_no_ve_precios_de_partidas(cliente, ot, como, pcs) -> None:
    contrato_id = _contrato(cliente, ot, pcs).json()["id"]
    partida_id = _partida(cliente, ot, contrato_id).json()["id"]
    capataz = como("capataz")

    for ruta in (
        f"/contratos/{contrato_id}/partidas",
        f"/partidas/{partida_id}",
        f"/proyectos/{pcs}/partidas",
        f"/contratos/{contrato_id}",
    ):
        respuesta = cliente.get(ruta, headers=capataz)
        assert respuesta.status_code == 403, ruta
        assert "precio" not in respuesta.text


def test_otro_proyecto_se_responde_como_inexistente(
    cliente, ot, como, proyectos, db: Session
) -> None:
    acn = proyectos["ACN"].id
    contrato_acn = _contrato(cliente, como("admin", "ACN"), acn).json()["id"]

    assert cliente.get(f"/proyectos/{acn}/contratos", headers=ot).status_code == 404
    assert cliente.get(f"/contratos/{contrato_acn}", headers=ot).status_code == 404
    editar = cliente.patch(f"/contratos/{contrato_acn}", json={"nombre": "X"}, headers=ot)
    assert editar.status_code == 404
    assert db.get(Contrato, contrato_acn).nombre == "Contrato de prueba"


def test_referencia_a_otro_proyecto_se_rechaza(cliente, ot, como, proyectos, pcs) -> None:
    admin_acn = como("admin", "ACN")
    contrato_acn = _contrato(cliente, admin_acn, proyectos["ACN"].id).json()["id"]
    partida_acn = _partida(cliente, admin_acn, contrato_acn).json()["id"]
    cwa = cliente.post(
        f"/proyectos/{pcs}/cwas", json={"codigo": "CWA-1", "nombre": "A"}, headers=ot
    )
    cwp = cliente.post(
        f"/proyectos/{pcs}/cwps",
        json={"codigo": "CWP-1", "nombre": "P", "cwa_id": cwa.json()["id"]},
        headers=ot,
    )

    respuesta = cliente.post(
        f"/proyectos/{pcs}/iwps",
        json={
            "codigo": "IWP-1",
            "nombre": "I",
            "cwp_id": cwp.json()["id"],
            "partida_id": partida_acn,
        },
        headers=ot,
    )

    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["campo"] == "partida_id"


def _cuadrilla_con_iwp(cliente: TestClient, cabeceras: Cabeceras, pcs: int) -> tuple[int, int]:
    cuadrilla = cliente.post(
        f"/proyectos/{pcs}/cuadrillas",
        json={"codigo": "C1", "nombre": "Estructuras A", "especialidad": "Estructuras"},
        headers=cabeceras,
    ).json()["id"]
    cwa = cliente.post(
        f"/proyectos/{pcs}/cwas", json={"codigo": "CWA-1", "nombre": "A"}, headers=cabeceras
    ).json()["id"]
    cwp = cliente.post(
        f"/proyectos/{pcs}/cwps",
        json={"codigo": "CWP-1", "nombre": "P", "cwa_id": cwa},
        headers=cabeceras,
    ).json()["id"]
    iwp = cliente.post(
        f"/proyectos/{pcs}/iwps",
        json={"codigo": "IWP-1", "nombre": "I", "cwp_id": cwp, "cuadrilla_id": cuadrilla},
        headers=cabeceras,
    )
    assert iwp.status_code == 201, iwp.text
    return cuadrilla, iwp.json()["id"]


def test_eliminar_cuadrilla_con_referencias_la_desactiva(cliente, admin, pcs, db) -> None:
    cuadrilla, iwp = _cuadrilla_con_iwp(cliente, admin, pcs)

    respuesta = cliente.delete(f"/cuadrillas/{cuadrilla}", headers=admin)

    assert respuesta.status_code == 200
    assert respuesta.json() == {"resultado": "desactivado"}
    assert cliente.get(f"/proyectos/{pcs}/cuadrillas", headers=admin).json() == []
    todas = cliente.get(
        f"/proyectos/{pcs}/cuadrillas", params={"incluir_inactivos": True}, headers=admin
    ).json()
    assert [(c["id"], c["activo"]) for c in todas] == [(cuadrilla, False)]
    assert db.get(Iwp, iwp).cuadrilla_id == cuadrilla


def test_eliminar_cuadrilla_sin_referencias_la_borra(cliente, admin, pcs) -> None:
    cuadrilla = cliente.post(
        f"/proyectos/{pcs}/cuadrillas",
        json={"codigo": "C9", "nombre": "Temporal", "especialidad": "Civil"},
        headers=admin,
    ).json()["id"]

    assert cliente.delete(f"/cuadrillas/{cuadrilla}", headers=admin).json() == {
        "resultado": "eliminado"
    }
    assert cliente.get(f"/cuadrillas/{cuadrilla}", headers=admin).status_code == 404


def test_oficina_tecnica_no_elimina_pero_puede_desactivar(cliente, ot, pcs) -> None:
    cuadrilla, _ = _cuadrilla_con_iwp(cliente, ot, pcs)

    assert cliente.delete(f"/cuadrillas/{cuadrilla}", headers=ot).status_code == 403
    respuesta = cliente.patch(f"/cuadrillas/{cuadrilla}", json={"activo": False}, headers=ot)
    assert respuesta.status_code == 200
    assert respuesta.json()["activo"] is False


def test_editar_no_acepta_nulo_en_campo_obligatorio(cliente, ot, pcs) -> None:
    contrato_id = _contrato(cliente, ot, pcs).json()["id"]
    respuesta = cliente.patch(f"/contratos/{contrato_id}", json={"nombre": None}, headers=ot)
    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["campo"] == "nombre"


def test_editar_partida_valida_codigo_duplicado(cliente, ot, pcs, db) -> None:
    contrato_id = _contrato(cliente, ot, pcs).json()["id"]
    _partida(cliente, ot, contrato_id)
    otra = _partida(cliente, ot, contrato_id, codigo="E-02").json()["id"]

    respuesta = cliente.patch(f"/partidas/{otra}", json={"codigo": "E-01"}, headers=ot)

    assert respuesta.status_code == 409
    assert db.get(Partida, otra).codigo == "E-02"


def test_rut_de_empresa(cliente, ot, pcs) -> None:
    ruta = f"/proyectos/{pcs}/empresas"
    datos = {"razon_social": "Mandante de prueba SpA", "tipo": "mandante"}

    invalido = cliente.post(ruta, json=datos | {"rut": "77.777.777-6"}, headers=ot)
    assert invalido.status_code == 422
    assert invalido.json()["detail"][0] | {"loc": None} == {
        "loc": None,
        "campo": "rut",
        "tipo": "value_error",
        "mensaje": "RUT inválido",
    }

    valido = cliente.post(ruta, json=datos | {"rut": "77.777.777-7"}, headers=ot)
    assert valido.status_code == 201
    assert valido.json()["rut"] == "77777777-7"

    repetido = cliente.post(ruta, json=datos | {"rut": "77777777-7"}, headers=ot)
    assert repetido.status_code == 409
    empresa_id = valido.json()["id"]
    editar = cliente.patch(f"{ruta}/{empresa_id}", json={"rut": "11.111.111-2"}, headers=ot)
    assert editar.status_code == 422


def test_turno_con_inicio_igual_al_termino(cliente, ot, pcs) -> None:
    respuesta = cliente.post(
        f"/proyectos/{pcs}/turnos",
        json={"codigo": "X", "nombre": "Mal", "inicio": "08:00", "fin": "08:00"},
        headers=ot,
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["campo"] == "fin"


def test_capataz_por_turno(cliente, ot, pcs, crear_persona, db: Session) -> None:
    dia = cliente.post(
        f"/proyectos/{pcs}/turnos",
        json={"codigo": "D", "nombre": "Turno día", "inicio": "08:00", "fin": "20:00"},
        headers=ot,
    ).json()["id"]
    noche = cliente.post(
        f"/proyectos/{pcs}/turnos",
        json={"codigo": "N", "nombre": "Turno noche", "inicio": "20:00", "fin": "08:00"},
        headers=ot,
    ).json()["id"]
    cuadrilla = cliente.post(
        f"/proyectos/{pcs}/cuadrillas",
        json={"codigo": "M2", "nombre": "Montaje 2", "especialidad": "Montaje"},
        headers=ot,
    ).json()["id"]
    capataz_a = crear_persona("a@prueba.example", {"PCS": "capataz"})
    capataz_b = crear_persona("b@prueba.example", {"PCS": "capataz"})
    for turno, capataz in ((dia, capataz_a), (noche, capataz_b)):
        asignacion = cliente.post(
            f"/cuadrillas/{cuadrilla}/asignaciones",
            json={"turno_id": turno, "capataz_id": capataz.id, "dotacion": 12},
            headers=ot,
        )
        assert asignacion.status_code == 201, asignacion.text

    def turno_de(persona, hora: datetime):
        asignacion = asignacion_del_capataz(db, pcs, persona.id, hora)
        return None if asignacion is None else (asignacion.cuadrilla_id, asignacion.turno_id)

    assert turno_de(capataz_a, datetime(2026, 12, 19, 10, 0, tzinfo=CHILE)) == (cuadrilla, dia)
    assert turno_de(capataz_b, datetime(2026, 12, 19, 23, 0, tzinfo=CHILE)) == (cuadrilla, noche)
    assert turno_de(capataz_b, datetime(2026, 12, 20, 3, 0, tzinfo=CHILE)) == (cuadrilla, noche)
    assert turno_de(capataz_a, datetime(2026, 12, 19, 22, 0, tzinfo=CHILE)) is None

    repetida = cliente.post(
        f"/cuadrillas/{cuadrilla}/asignaciones", json={"turno_id": dia}, headers=ot
    )
    assert repetida.status_code == 409


def test_capataz_de_otro_proyecto_no_se_asigna(cliente, ot, pcs, crear_persona) -> None:
    turno = cliente.post(
        f"/proyectos/{pcs}/turnos",
        json={"codigo": "D", "nombre": "Día", "inicio": "08:00", "fin": "20:00"},
        headers=ot,
    ).json()["id"]
    cuadrilla = cliente.post(
        f"/proyectos/{pcs}/cuadrillas",
        json={"codigo": "C1", "nombre": "A", "especialidad": "E"},
        headers=ot,
    ).json()["id"]
    ajeno = crear_persona("ajeno@prueba.example", {"ACN": "capataz"})

    respuesta = cliente.post(
        f"/cuadrillas/{cuadrilla}/asignaciones",
        json={"turno_id": turno, "capataz_id": ajeno.id},
        headers=ot,
    )

    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["campo"] == "capataz_id"


def test_editar_proyecto(cliente, ot, como, pcs) -> None:
    respuesta = cliente.patch(
        f"/proyectos/{pcs}",
        json={
            "direccion": "Camino a planta km 12",
            "inicio": "2026-10-05",
            "termino": "2026-09-01",
        },
        headers=ot,
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["campo"] == "termino"

    ok = cliente.patch(f"/proyectos/{pcs}", json={"direccion": "Camino a planta km 12"}, headers=ot)
    assert ok.status_code == 200
    assert ok.json()["direccion"] == "Camino a planta km 12"
    assert cliente.patch(f"/proyectos/{pcs}", json={}, headers=como("lectura")).status_code == 403


def test_personas_del_proyecto_con_sus_roles(cliente, ot, como, crear_persona, pcs) -> None:
    crear_persona("doble@prueba.example", {"PCS": "capataz"})
    personas = cliente.get(f"/proyectos/{pcs}/personas", headers=ot).json()
    doble = next(p for p in personas if p["correo"] == "doble@prueba.example")
    assert doble["roles"] == ["capataz"]
    assert all(p["correo"].endswith("@prueba.example") for p in personas)
    assert cliente.get(f"/proyectos/{pcs}/personas", headers=como("capataz")).status_code == 403


def test_capataz_por_turno_exige_rol_capataz(cliente, ot, pcs, crear_persona) -> None:
    turno = cliente.post(
        f"/proyectos/{pcs}/turnos",
        json={"codigo": "D", "nombre": "Día", "inicio": "08:00", "fin": "20:00"},
        headers=ot,
    ).json()["id"]
    cuadrilla = cliente.post(
        f"/proyectos/{pcs}/cuadrillas",
        json={"codigo": "C1", "nombre": "A", "especialidad": "E"},
        headers=ot,
    ).json()["id"]
    planificador = crear_persona("plan@prueba.example", {"PCS": "planificacion"})

    respuesta = cliente.post(
        f"/cuadrillas/{cuadrilla}/asignaciones",
        json={"turno_id": turno, "capataz_id": planificador.id},
        headers=ot,
    )

    assert respuesta.status_code == 422
    detalle = respuesta.json()["detail"][0]
    assert detalle["campo"] == "capataz_id"
    assert detalle["mensaje"] == "Debe tener el rol capataz en este proyecto"


def test_precio_maximo_se_devuelve_exacto(cliente, ot, pcs) -> None:
    contrato = _contrato(cliente, ot, pcs).json()["id"]

    maximo = _partida(cliente, ot, contrato, precio_unitario="9999999999999.99")
    assert maximo.status_code == 201, maximo.text
    assert repr(maximo.json()["precio_unitario"]) == "9999999999999.99"

    excedido = _partida(cliente, ot, contrato, codigo="E-02", precio_unitario="10000000000000")
    assert excedido.status_code == 422
    assert excedido.json()["detail"][0]["campo"] == "precio_unitario"
