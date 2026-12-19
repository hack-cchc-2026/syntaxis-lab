"""PDF del estado de pago: mismos montos que el EDP, permisos por rol y anexo fotográfico
(add-edp-review 3.2; RF-EDP-04, RF-EDP-07, RF-ROL-07)."""

from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest
from sqlalchemy import select

from app.edp import pdf
from app.edp.pdf import html_del_edp, lector_seguro, monto, numero
from app.models import AvancePropuesto, Edp, Iwp
from tests.test_agente import _eventos, _reportar, capataz, sin_claude  # noqa: F401
from tests.test_armado_edp import (  # noqa: F401
    CORTE_1,
    _armar,
    _avance,
    _decidir,
    mandante_de,
    obra,
    ot,
)


def test_formato_chileno() -> None:
    assert numero(D("1234567.5")) == "1.234.567,5"
    assert numero(D("303.4020")) == "303,402"
    assert numero(D("0.35")) == "0,35"
    assert numero(D("1000")) == "1.000"
    assert numero(D("38981.3"), 2, fijos=True) == "38.981,30"
    assert monto(D("935149331.4")) == "$935.149.331"
    assert monto(D("-54853881")) == "−$54.853.881"
    assert monto(D("1234.5"), "UF") == "UF 1.234,50"


def test_pdf_lleva_los_montos_del_edp(cliente, ot, obra, db) -> None:  # noqa: F811
    _avance(db, obra, 1, date(2026, 11, 20), "0.5")
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()

    respuesta = cliente.get(f"/edp/{edp['id']}/pdf", headers=ot)
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.headers["content-type"] == "application/pdf"
    assert respuesta.content.startswith(b"%PDF-")
    assert 'filename="EDP-1-CT-1.pdf"' in respuesta.headers["content-disposition"]

    html = html_del_edp(db, db.get(Edp, edp["id"]))
    assert monto(D(str(edp["neto"]))) in html
    assert monto(D(str(edp["bruto"]))) in html
    for linea in edp["lineas"]:
        assert monto(D(str(linea["monto_periodo"]))) in html
    assert "Borrador en revisión" in html
    # Nada interno de oficina técnica en el documento del mandante.
    assert "confianza" not in html.lower()


def test_capataz_no_baja_el_pdf(cliente, ot, como, obra, db) -> None:  # noqa: F811
    _avance(db, obra, 1, date(2026, 11, 20), "0.5")
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()
    assert cliente.get(f"/edp/{edp['id']}/pdf", headers=como("capataz")).status_code == 403


def test_mandante_baja_solo_el_pdf_enviado_de_su_contrato(
    cliente,
    ot,  # noqa: F811
    mandante_de,  # noqa: F811
    obra,  # noqa: F811
    db,
) -> None:
    _avance(db, obra, 1, date(2026, 11, 20), "1", estado="propuesto", confianza=D("0.6"))
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()
    propio, ajeno = mandante_de(obra["minera"]), mandante_de(obra["otra"])

    assert cliente.get(f"/edp/{edp['id']}/pdf", headers=propio).status_code == 404
    edp = _decidir(cliente, ot, edp, accion="validar").json()
    assert cliente.post(f"/edp/{edp['id']}/enviar", headers=ot).status_code == 200

    assert cliente.get(f"/edp/{edp['id']}/pdf", headers=propio).status_code == 200
    assert cliente.get(f"/edp/{edp['id']}/pdf", headers=ajeno).status_code == 404
    assert "Borrador en revisión" not in html_del_edp(db, db.get(Edp, edp["id"]))


def test_anexo_con_la_foto_del_reporte(cliente, db, obra, capataz, como) -> None:  # noqa: F811
    pcs = obra["pcs"]
    creado = _reportar(
        cliente, capataz["cabeceras"], pcs.id, "IWP-111 montaje: 30 de 100 listos", foto=True
    ).json()
    _eventos(cliente, capataz["cabeceras"], creado["id"])
    avance = db.scalar(select(AvancePropuesto).where(AvancePropuesto.reporte_id == creado["id"]))
    avance.fecha = date(2026, 11, 20)
    # El mismo reporte respalda también un segundo IWP de la partida.
    otro = Iwp(
        proyecto_id=pcs.id,
        cwp_id=obra["iwp"].cwp_id,
        partida_id=obra["partida"].id,
        cuadrilla_id=obra["iwp"].cuadrilla_id,
        codigo="IWP-112",
        nombre="Marcos eje 5 a 8",
        cantidad=D(50),
    )
    db.add(otro)
    db.flush()
    db.add(
        AvancePropuesto(
            proyecto_id=pcs.id,
            iwp_id=otro.id,
            sub_etapa_orden=1,
            fecha=date(2026, 11, 20),
            avance=D("0.2"),
            reporte_id=creado["id"],
            estado="validado",
        )
    )
    db.flush()
    jefe = como("oficina_tecnica")
    edp = _armar(cliente, jefe, obra["contrato"], CORTE_1).json()

    html = html_del_edp(db, db.get(Edp, edp["id"]))
    assert '<span class="codigo">E-01 · IWP-111</span> Marcos eje 1 a 4' in html
    assert '<span class="codigo">E-01 · IWP-112</span> Marcos eje 5 a 8' in html
    assert html.count("<img ") == 1
    assert "Reportado el " in html
    assert cliente.get(f"/edp/{edp['id']}/pdf", headers=jefe).content.startswith(b"%PDF-")


def test_el_pdf_no_lee_archivos_fuera_de_sus_carpetas(tmp_path: Path) -> None:
    permitida = tmp_path / "permitida"
    permitida.mkdir()
    (tmp_path / "secreto.txt").write_text("no")
    lector = lector_seguro([permitida])
    with pytest.raises(ValueError, match="no permitido"):
        lector.fetch((tmp_path / "secreto.txt").as_uri())
    with pytest.raises(ValueError):
        lector.fetch("http://ejemplo.invalid/x.png")


def test_ruta_de_url_file_decodifica_espacios() -> None:
    assert pdf._ruta_de("file:///tmp/con%20espacio/a.png") == Path("/tmp/con espacio/a.png")


def test_sin_pango_la_api_responde_503(cliente, ot, obra, db, monkeypatch) -> None:  # noqa: F811
    _avance(db, obra, 1, date(2026, 11, 20), "0.5")
    edp = _armar(cliente, ot, obra["contrato"], CORTE_1).json()

    def sin_pango():  # noqa: ANN202
        raise pdf.PdfNoDisponible("Este equipo no tiene las librerías Pango")

    monkeypatch.setattr(pdf, "_weasyprint", sin_pango)
    respuesta = cliente.get(f"/edp/{edp['id']}/pdf", headers=ot)
    assert respuesta.status_code == 503
    assert "Pango" in respuesta.json()["detail"]
