"""Semilla de la obra ficticia (add-master-data 1.5 y 2.1)."""

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.maestros.bmp import ultima_version
from app.models import (
    CuadrillaTurno,
    Iwp,
    Partida,
    Persona,
    PlantillaBmp,
    Proyecto,
)
from app.seed import sembrar_demo


def _contar(db: Session, modelo) -> int:
    return db.scalar(select(func.count()).select_from(modelo))


def test_semilla_crea_la_obra_y_es_idempotente(db: Session) -> None:
    sembrar_demo(db)
    conteos = {m: _contar(db, m) for m in (Partida, Iwp, CuadrillaTurno, PlantillaBmp, Persona)}

    sembrar_demo(db)

    assert {m: _contar(db, m) for m in conteos} == conteos
    assert conteos[Partida] == 8
    assert conteos[Iwp] == 18
    assert conteos[CuadrillaTurno] == 7
    assert conteos[PlantillaBmp] == 5
    pcs = db.scalar(select(Proyecto).where(Proyecto.codigo == "PCS"))
    assert pcs is not None and pcs.mandante_id is not None


def test_cada_partida_de_la_semilla_tiene_bmp_que_suma_cien(db: Session) -> None:
    sembrar_demo(db)
    for partida in db.scalars(select(Partida)).all():
        bmp = ultima_version(db, partida.id)
        assert bmp is not None, partida.codigo
        assert sum((s.pct_pago for s in bmp.sub_etapas), Decimal(0)) == 100, partida.codigo


def test_plantillas_de_la_semilla_suman_cien(db: Session) -> None:
    sembrar_demo(db)
    for plantilla in db.scalars(select(PlantillaBmp)).all():
        assert sum(s["pct_pago"] for s in plantilla.sub_etapas) == 100, plantilla.codigo
