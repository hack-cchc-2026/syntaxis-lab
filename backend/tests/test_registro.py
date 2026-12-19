"""Registro cerrado (tarea 2.3, RF-AUT-04, escenario "Cuenta de Google no registrada")."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.acceso import MENSAJE_SIN_ACCESO
from app.models import Auditoria, Invitacion, Perfil, Persona
from tests.conftest import auth


def test_cuenta_desconocida_no_entra(cliente, firmar, roles) -> None:
    respuesta = cliente.get("/me", headers=auth(firmar(email="intruso@gmail.example")))
    assert respuesta.status_code == 403
    assert respuesta.json()["detail"] == {"codigo": "sin_acceso", "mensaje": MENSAJE_SIN_ACCESO}


def test_persona_registrada_se_enlaza_en_su_primer_ingreso(cliente, firmar, db, crear_persona):
    persona = crear_persona("mandante@pcs.example", {"PCS": "mandante"}, enlazada=False)
    sub = uuid.uuid4()

    primera = cliente.get("/me", headers=auth(firmar(sub=sub, email="Mandante@PCS.example")))
    assert primera.status_code == 200
    db.refresh(persona)
    assert persona.auth_uid == sub

    # Desde ahora se reconoce por la cuenta, aunque el token no traiga correo.
    assert cliente.get("/me", headers=auth(firmar(sub=sub))).status_code == 200


def test_correo_enlazado_a_otra_cuenta_no_entra(cliente, firmar, crear_persona) -> None:
    crear_persona("ot@pcs.example", {"PCS": "oficina_tecnica"}, enlazada=True)
    respuesta = cliente.get("/me", headers=auth(firmar(email="ot@pcs.example")))
    assert respuesta.status_code == 403


def test_persona_inactiva_no_entra(cliente, firmar, db, crear_persona) -> None:
    persona = crear_persona("lectura@pcs.example", {"PCS": "lectura"})
    persona.activo = False
    db.flush()
    assert cliente.get("/me", headers=auth(firmar(sub=persona.auth_uid))).status_code == 403


def test_invitacion_vigente_crea_persona_y_perfil(cliente, firmar, db, roles, proyectos) -> None:
    invitacion = Invitacion(
        correo="nuevo.capataz@pcs.example",
        nombre="Capataz nuevo",
        proyecto_id=proyectos["PCS"].id,
        rol_id=roles["capataz"].id,
        vence_en=datetime.now(UTC) + timedelta(days=3),
    )
    db.add(invitacion)
    db.flush()

    respuesta = cliente.get("/me", headers=auth(firmar(email="nuevo.capataz@pcs.example")))

    assert respuesta.status_code == 200
    assert respuesta.json()["roles"] == ["capataz"]
    persona = db.scalar(select(Persona).where(Persona.correo == "nuevo.capataz@pcs.example"))
    assert persona is not None and persona.auth_uid is not None
    assert db.scalar(select(Perfil).where(Perfil.persona_id == persona.id)) is not None
    db.refresh(invitacion)
    assert invitacion.aceptada_en is not None
    assert (
        db.scalar(select(Auditoria).where(Auditoria.accion == "crear_por_invitacion")) is not None
    )


def test_invitaciones_repetidas_dan_un_solo_perfil(cliente, firmar, db, roles, proyectos) -> None:
    repetidas = [
        Invitacion(
            correo="doble@pcs.example",
            nombre="Invitada dos veces",
            proyecto_id=proyectos["PCS"].id,
            rol_id=roles["lectura"].id,
            vence_en=datetime.now(UTC) + timedelta(days=3),
        )
        for _ in range(2)
    ]
    db.add_all(repetidas)
    db.flush()

    respuesta = cliente.get("/me", headers=auth(firmar(email="doble@pcs.example")))

    assert respuesta.status_code == 200
    persona = db.scalar(select(Persona).where(Persona.correo == "doble@pcs.example"))
    assert persona is not None
    assert len(db.scalars(select(Perfil).where(Perfil.persona_id == persona.id)).all()) == 1
    for invitacion in repetidas:
        db.refresh(invitacion)
        assert invitacion.aceptada_en is not None


def test_invitacion_vencida_no_sirve(cliente, firmar, db, roles, proyectos) -> None:
    db.add(
        Invitacion(
            correo="tarde@pcs.example",
            nombre="Llegó tarde",
            proyecto_id=proyectos["PCS"].id,
            rol_id=roles["lectura"].id,
            vence_en=datetime.now(UTC) - timedelta(days=1),
        )
    )
    db.flush()
    respuesta = cliente.get("/me", headers=auth(firmar(email="tarde@pcs.example")))
    assert respuesta.status_code == 403
