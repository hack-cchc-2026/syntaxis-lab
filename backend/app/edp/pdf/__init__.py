"""PDF del estado de pago: resumen, detalle por partida y anexo fotográfico (add-edp-review 3.2).

El PDF muestra los montos guardados en el EDP; no calcula nada nuevo (RF-EDP-04). Es el documento
que se entrega al mandante, así que no lleva nada interno de oficina técnica: ni confianza del
agente, ni comentarios, ni motivos de revisión. Estilo con los tokens de design/tokens.json
(`tokens.css` lo genera scripts/tokens.mjs).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from urllib.request import url2pathname
from zoneinfo import ZoneInfo

from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import (
    Contrato,
    Edp,
    Empresa,
    Iwp,
    Persona,
    Proyecto,
    Reporte,
    TipoAdjunto,
)

CARPETA = Path(__file__).parent
CHILE = ZoneInfo("America/Santiago")
ESTADOS = {
    "en_revision": "En revisión",
    "enviado": "Enviado al mandante",
    "aprobado": "Aprobado",
    "observado": "Observado por el mandante",
    "rechazado": "Rechazado",
}


def _agrupar(entero: str) -> str:
    grupos = []
    while len(entero) > 3:
        grupos.insert(0, entero[-3:])
        entero = entero[:-3]
    return ".".join([entero, *grupos])


def numero(valor: Decimal | float | int | str, decimales: int = 3, fijos: bool = False) -> str:
    """Formato chileno: 1234.5 -> "1.234,5". Con `fijos`, siempre `decimales` decimales."""
    d = Decimal(str(valor)).quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)
    signo = "−" if d < 0 else ""
    entero, _, fraccion = f"{abs(d):f}".partition(".")
    if not fijos:
        fraccion = fraccion.rstrip("0")
    return f"{signo}{_agrupar(entero)}{',' + fraccion if fraccion else ''}"


def monto(valor: Decimal | float | int | str, moneda: str = "CLP") -> str:
    """$1.234.567 en pesos; UF 1.234,50 en UF (igual que la pantalla)."""
    d = Decimal(str(valor))
    if moneda == "UF":
        return f"UF {numero(d, 2, fijos=True)}"
    texto = numero(d, 0)
    return f"−${texto[1:]}" if texto.startswith("−") else f"${texto}"


def rut(valor: str) -> str:
    """77777777-7 -> 77.777.777-7"""
    cuerpo, _, dv = valor.replace(".", "").partition("-")
    return f"{_agrupar(cuerpo)}-{dv}" if dv else valor


def fecha(valor: object) -> str:
    texto = valor.isoformat() if hasattr(valor, "isoformat") else str(valor)
    a, m, d = texto[:10].split("-")
    return f"{d}-{m}-{a}"


@dataclass
class Foto:
    ruta: Path | None
    alt: str


@dataclass
class IwpRespaldado:
    """Un IWP que el reporte respalda: partida, código, nombre y avance por sub-etapa."""

    codigos: str
    nombre: str
    avances: list[str]


@dataclass
class Respaldo:
    """Un reporte de terreno del anexo: sus fotos y cada IWP que respalda en este EDP."""

    iwps: list[IwpRespaldado]
    reportado: str
    fotos: list[Foto]


class PdfNoDisponible(RuntimeError):
    """WeasyPrint no puede cargar Pango en este equipo (típico en Windows sin GTK)."""


def _weasyprint():  # noqa: ANN202
    """Se importa al generar el PDF: sin Pango la API arranca igual y solo falla el PDF."""
    try:
        import weasyprint
        import weasyprint.urls
    except OSError as error:
        raise PdfNoDisponible(
            "Este equipo no tiene las librerías Pango que necesita el PDF (WeasyPrint)."
        ) from error
    return weasyprint


def _ruta_de(url: str) -> Path:
    """Ruta local de una URL file://, también con unidad de Windows (file:///R:/...)."""
    return Path(url2pathname(urlsplit(url).path)).resolve()


def lector_seguro(permitidas: list[Path]):  # noqa: ANN201
    """URL fetcher de WeasyPrint que solo lee sus fuentes, su CSS y las fotos de evidencia."""
    weasyprint = _weasyprint()
    carpetas = [p.resolve() for p in permitidas]

    class SoloArchivosPropios(weasyprint.urls.URLFetcher):
        def fetch(self, url, headers=None):  # noqa: ANN001, ANN201 (firma de WeasyPrint)
            ruta = _ruta_de(url)
            if not any(ruta.is_relative_to(p) for p in carpetas):
                raise ValueError(f"Recurso no permitido en el PDF: {url}")
            return super().fetch(url, headers)

    return SoloArchivosPropios(allowed_protocols={"file"})


def _evidencia() -> Path:
    return Path(get_settings().evidencia_dir).resolve()


def _anexo(db: Session, edp: Edp) -> list[Respaldo]:
    """Una tarjeta por reporte con foto, en el orden de las partidas; cada foto aparece una vez."""
    base = _evidencia()
    grupos: dict[int, dict[str, Any]] = {}
    for linea in sorted(edp.lineas, key=lambda x: x.codigo):
        for d in linea.detalle:
            if not d.get("fotos") or d.get("reporte_id") is None:
                continue
            iwps = grupos.setdefault(d["reporte_id"], {})
            avances = iwps.setdefault((linea.codigo, d["iwp"]), [])
            avances.append(f"{d['nombre']} {numero(Decimal(d['avance']) * 100, 1)} %")
    if not grupos:
        return []
    reportes = {r.id: r for r in db.scalars(select(Reporte).where(Reporte.id.in_(grupos)))}
    nombres = dict(
        db.execute(
            select(Iwp.codigo, Iwp.nombre).where(
                Iwp.proyecto_id == edp.proyecto_id,
                Iwp.codigo.in_({iwp for iwps in grupos.values() for _, iwp in iwps}),
            )
        ).all()
    )
    respaldos = []
    for reporte_id, iwps in grupos.items():
        reporte = reportes.get(reporte_id)
        if reporte is None:
            continue
        respaldados = [
            IwpRespaldado(f"{linea} · {iwp}", nombres.get(iwp, ""), avances)
            for (linea, iwp), avances in iwps.items()
        ]
        que = "; ".join(f"{i.codigos} {i.nombre}".strip() for i in respaldados)
        fotos = [a for a in reporte.adjuntos if a.tipo == TipoAdjunto.FOTO]
        cuando = reporte.recibido_en.astimezone(CHILE).strftime("%d-%m-%Y %H:%M")
        lista = []
        for n, a in enumerate(fotos, 1):
            ruta = (base / a.ruta).resolve()
            valida = ruta.is_relative_to(base) and ruta.is_file()
            lista.append(Foto(ruta if valida else None, f"{que}, foto {n} de {len(fotos)}"))
        respaldos.append(Respaldo(respaldados, f"Reportado el {cuando}", lista))
    return respaldos


def html_del_edp(db: Session, edp: Edp, ahora: datetime | None = None) -> str:
    contrato = db.get(Contrato, edp.contrato_id)
    proyecto = db.get(Proyecto, edp.proyecto_id)
    mandante = db.get(Empresa, contrato.mandante_id) if contrato and contrato.mandante_id else None
    enviado_por = db.get(Persona, edp.enviado_por_id) if edp.enviado_por_id else None
    entorno = Environment(
        loader=FileSystemLoader(CARPETA), autoescape=select_autoescape(["html"]), trim_blocks=True
    )
    entorno.filters |= {"numero": numero, "monto": monto, "fecha": fecha, "rut": rut}
    lineas = sorted(edp.lineas, key=lambda x: x.codigo)
    deducciones = [
        ("Reajuste UF", edp.reajuste, False),
        ("Retención", edp.retencion, True),
        ("Amortización del anticipo", edp.amortizacion, True),
    ]
    if edp.descuentos:
        deducciones.append(("Descuentos", edp.descuentos, True))
    return entorno.get_template("plantilla.html").render(
        edp=edp,
        estado=ESTADOS.get(edp.estado, edp.estado),
        borrador=edp.estado == "en_revision",
        contrato=contrato,
        proyecto=proyecto,
        mandante=mandante,
        enviado_por=enviado_por,
        lineas=lineas,
        total_periodo=sum((x.monto_periodo for x in lineas), Decimal(0)),
        total_acumulado=sum((x.monto_acumulado for x in lineas), Decimal(0)),
        deducciones=deducciones,
        anexo=_anexo(db, edp),
        carpeta=CARPETA.resolve().as_uri(),
        generado=(ahora or datetime.now(CHILE)).astimezone(CHILE).strftime("%d-%m-%Y %H:%M"),
    )


def generar_pdf(db: Session, edp: Edp, ahora: datetime | None = None) -> bytes:
    lector = lector_seguro([CARPETA, _evidencia()])
    html = _weasyprint().HTML(
        string=html_del_edp(db, edp, ahora),
        base_url=CARPETA.resolve().as_uri() + "/",
        url_fetcher=lector,
    )
    # Con etiquetas: el texto alternativo y los encabezados de tabla llegan al lector de pantalla.
    return html.write_pdf(pdf_tags=True)
