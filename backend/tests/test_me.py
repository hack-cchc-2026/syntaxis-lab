"""GET /me (tarea 3.4, escenarios "Carga inicial" y "Persona con dos proyectos")."""

from tests.conftest import auth


def test_me_entrega_perfiles_y_permisos_del_proyecto_activo(
    cliente, firmar, crear_persona, proyectos
) -> None:
    persona = crear_persona("ot@pcs.example", {"PCS": "oficina_tecnica", "ACN": "lectura"})
    token = firmar(sub=persona.auth_uid)

    en_pcs = cliente.get(f"/me?proyecto_id={proyectos['PCS'].id}", headers=auth(token)).json()
    assert en_pcs["persona"]["correo"] == "ot@pcs.example"
    assert {p["codigo"]: p["roles"] for p in en_pcs["proyectos"]} == {
        "PCS": ["oficina_tecnica"],
        "ACN": ["lectura"],
    }
    assert en_pcs["roles"] == ["oficina_tecnica"]
    permisos_pcs = {p["modulo"]: p["acciones"] for p in en_pcs["permisos"]}
    assert permisos_pcs["revision_edp"] == ["ver", "editar", "aprobar"]

    # Cambia de proyecto sin volver a iniciar sesión: ahora solo lectura.
    en_acn = cliente.get(f"/me?proyecto_id={proyectos['ACN'].id}", headers=auth(token)).json()
    assert en_acn["roles"] == ["lectura"]
    assert all(p["acciones"] == ["ver"] for p in en_acn["permisos"])


def test_me_sin_proyecto_elige_el_primero(cliente, firmar, crear_persona) -> None:
    persona = crear_persona("planificacion@pcs.example", {"PCS": "planificacion"})
    datos = cliente.get("/me", headers=auth(firmar(sub=persona.auth_uid))).json()
    assert datos["proyecto_activo"] == datos["proyectos"][0]["id"]
    assert datos["roles"] == ["planificacion"]


def test_me_con_proyecto_ajeno_responde_404(cliente, firmar, crear_persona, proyectos) -> None:
    persona = crear_persona("capataz@pcs.example", {"PCS": "capataz"})
    url = f"/me?proyecto_id={proyectos['ACN'].id}"
    assert cliente.get(url, headers=auth(firmar(sub=persona.auth_uid))).status_code == 404


def test_me_del_capataz_no_incluye_estado_de_pago(cliente, firmar, crear_persona) -> None:
    persona = crear_persona("capataz@pcs.example", {"PCS": "capataz"})
    datos = cliente.get("/me", headers=auth(firmar(sub=persona.auth_uid))).json()
    modulos = {p["modulo"] for p in datos["permisos"]}
    assert modulos == {"programa", "reportes"}
    assert not {"edp", "revision_edp", "bmp"} & modulos
