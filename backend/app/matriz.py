"""Roles y matriz inicial de permisos (docs/SRS.md sección 7).

Es la semilla: después el administrador la edita en la base (RF-ROL-02).
Letras: V ver, C crear, E editar, A aprobar, X eliminar.
"""

from app.models import Accion

ROLES: dict[str, str] = {
    "admin": "Administra usuarios, roles, permisos y mantenedores",
    "gerencia": "Ve el avance, el war room y aprueba EDP enviados",
    "oficina_tecnica": "Revisa reportes, BMP y arma el EDP",
    "planificacion": "Mantiene el programa y la Gantt",
    "capataz": "Informa avances de su cuadrilla; no ve montos",
    "mandante": "Revisa y aprueba los EDP de sus contratos",
    "lectura": "Solo lectura",
}

MODULOS: tuple[str, ...] = (
    "usuarios",
    "mantenedores",
    "bmp",
    "programa",
    "reportes",
    "revision_edp",
    "edp",
    "war_room",
)

LETRAS: dict[str, Accion] = {
    "V": Accion.VER,
    "C": Accion.CREAR,
    "E": Accion.EDITAR,
    "A": Accion.APROBAR,
    "X": Accion.ELIMINAR,
}

# modulo -> rol -> letras
_MATRIZ: dict[str, dict[str, str]] = {
    "usuarios": {"admin": "VCEX", "gerencia": "V"},
    "mantenedores": {
        "admin": "VCEX",
        "gerencia": "V",
        "oficina_tecnica": "VCE",
        "planificacion": "V",
        "lectura": "V",
    },
    "bmp": {
        "admin": "VCEX",
        "gerencia": "V",
        "oficina_tecnica": "VCEA",
        "planificacion": "V",
        "mandante": "V",
        "lectura": "V",
    },
    "programa": {
        "admin": "VCEX",
        "gerencia": "V",
        "oficina_tecnica": "V",
        "planificacion": "VCEX",
        "capataz": "V",
        "lectura": "V",
    },
    "reportes": {
        "admin": "V",
        "gerencia": "V",
        "oficina_tecnica": "VA",
        "planificacion": "V",
        "capataz": "VC",
        "lectura": "V",
    },
    "revision_edp": {"admin": "V", "gerencia": "V", "oficina_tecnica": "VEA", "lectura": "V"},
    "edp": {
        "admin": "V",
        "gerencia": "VA",
        "oficina_tecnica": "VE",
        "mandante": "VA",
        "lectura": "V",
    },
    "war_room": {
        "admin": "V",
        "gerencia": "V",
        "oficina_tecnica": "V",
        "planificacion": "V",
        "lectura": "V",
    },
}


def permisos_iniciales() -> set[tuple[str, str, str]]:
    """Conjunto de (rol, modulo, accion) de la matriz inicial."""
    return {
        (rol, modulo, LETRAS[letra].value)
        for modulo, por_rol in _MATRIZ.items()
        for rol, letras in por_rol.items()
        for letra in letras
    }
