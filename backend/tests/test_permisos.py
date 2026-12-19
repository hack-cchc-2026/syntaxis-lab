"""Permisos por módulo y acción aplicados en la API (tareas 3.1 y 3.2, RF-ROL-02/03/07)."""

from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.acceso import ContextoAcceso, requiere
from app.matriz import MODULOS, ROLES, permisos_iniciales
from app.models import Accion, Permiso
from tests.conftest import auth


def _agregar_rutas_de_prueba(app: FastAPI) -> None:
    """Una ruta por (módulo, acción), protegida con requiere()."""
    for modulo in MODULOS:
        for accion in Accion:

            def ruta(
                ctx: Annotated[ContextoAcceso, Depends(requiere(modulo, accion))],
            ) -> dict[str, object]:
                return {"proyecto": ctx.proyecto_id, "roles": ctx.roles}

            app.add_api_route(
                f"/proyectos/{{proyecto_id}}/prueba/{modulo}/{accion.value}", ruta, methods=["GET"]
            )


@pytest.fixture
def cliente_con_rutas(app: FastAPI) -> TestClient:
    _agregar_rutas_de_prueba(app)
    return TestClient(app)


@pytest.mark.parametrize("rol", list(ROLES))
def test_matriz_se_aplica_en_la_api(rol, cliente_con_rutas, firmar, crear_persona, proyectos):
    persona = crear_persona(f"{rol}@pcs.example", {"PCS": rol})
    token = firmar(sub=persona.auth_uid)
    esperado = {(m, a) for r, m, a in permisos_iniciales() if r == rol}

    errores = []
    for modulo in MODULOS:
        for accion in Accion:
            url = f"/proyectos/{proyectos['PCS'].id}/prueba/{modulo}/{accion.value}"
            obtenido = cliente_con_rutas.get(url, headers=auth(token)).status_code
            debe = 200 if (modulo, accion.value) in esperado else 403
            if obtenido != debe:
                errores.append(f"{modulo}/{accion.value}: {obtenido} (esperaba {debe})")
    assert errores == []


def test_capataz_no_valida_avances(cliente_con_rutas, firmar, crear_persona, proyectos) -> None:
    """Escenario "Capataz intenta validar avance"."""
    capataz = crear_persona("capataz@pcs.example", {"PCS": "capataz"})
    url = f"/proyectos/{proyectos['PCS'].id}/prueba/reportes/aprobar"
    respuesta = cliente_con_rutas.get(url, headers=auth(firmar(sub=capataz.auth_uid)))
    assert respuesta.status_code == 403
    assert respuesta.json()["detail"]["codigo"] == "sin_permiso"


def test_capataz_sin_acceso_al_estado_de_pago(
    cliente_con_rutas, firmar, crear_persona, proyectos
) -> None:
    """Escenario "Capataz pide un EDP" (RF-ROL-07)."""
    capataz = crear_persona("capataz@pcs.example", {"PCS": "capataz"})
    token = firmar(sub=capataz.auth_uid)
    for modulo in ("edp", "revision_edp"):
        for accion in Accion:
            url = f"/proyectos/{proyectos['PCS'].id}/prueba/{modulo}/{accion.value}"
            assert cliente_con_rutas.get(url, headers=auth(token)).status_code == 403


def test_proyecto_ajeno_responde_404(cliente_con_rutas, firmar, crear_persona, proyectos) -> None:
    ot = crear_persona("ot@pcs.example", {"PCS": "oficina_tecnica"})
    url = f"/proyectos/{proyectos['ACN'].id}/prueba/bmp/ver"
    assert cliente_con_rutas.get(url, headers=auth(firmar(sub=ot.auth_uid))).status_code == 404


def test_cambio_de_permiso_rige_en_la_request_siguiente(
    cliente_con_rutas, firmar, crear_persona, proyectos, roles, db
) -> None:
    """Escenario "Administrador cambia un permiso" (efecto inmediato)."""
    ot = crear_persona("ot@pcs.example", {"PCS": "oficina_tecnica"})
    token = firmar(sub=ot.auth_uid)
    url = f"/proyectos/{proyectos['PCS'].id}/prueba/bmp/aprobar"
    assert cliente_con_rutas.get(url, headers=auth(token)).status_code == 200

    db.execute(
        delete(Permiso).where(
            Permiso.rol_id == roles["oficina_tecnica"].id,
            Permiso.modulo == "bmp",
            Permiso.accion == "aprobar",
        )
    )
    db.flush()
    assert cliente_con_rutas.get(url, headers=auth(token)).status_code == 403
