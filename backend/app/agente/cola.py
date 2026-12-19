"""Ejecución del agente desacoplada de la conexión (add-edp-review 2.3).

El reporte se procesa en segundo plano apenas llega, aunque se corte la señal del capataz. Los
eventos quedan en memoria unos minutos para que el SSE los muestre en vivo o los repita; si el
servidor se reinicia, el SSE vuelve a lanzar el proceso para los reportes que quedaron recibidos.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

from app.agente.servicio import procesar
from app.db import AbrirSesion

CONSERVAR_SEGUNDOS = 15 * 60
LATIDO_SEGUNDOS = 10


@dataclass
class Ejecucion:
    eventos: list[dict[str, Any]] = field(default_factory=list)
    terminada_en: float | None = None
    condicion: threading.Condition = field(default_factory=threading.Condition)

    def agregar(self, evento: dict[str, Any]) -> None:
        with self.condicion:
            self.eventos.append(evento)
            self.condicion.notify_all()

    def terminar(self) -> None:
        with self.condicion:
            self.terminada_en = time.monotonic()
            self.condicion.notify_all()


_ejecuciones: dict[int, Ejecucion] = {}
_candado = threading.Lock()


def _limpiar() -> None:
    limite = time.monotonic() - CONSERVAR_SEGUNDOS
    for reporte_id, e in list(_ejecuciones.items()):
        if e.terminada_en is not None and e.terminada_en < limite:
            del _ejecuciones[reporte_id]


def registrar(reporte_id: int) -> Ejecucion | None:
    """Reserva la ejecución del reporte; None si ya hay una en curso o reciente."""
    with _candado:
        _limpiar()
        if reporte_id in _ejecuciones:
            return None
        ejecucion = Ejecucion()
        _ejecuciones[reporte_id] = ejecucion
        return ejecucion


def ejecutar(reporte_id: int, ejecucion: Ejecucion, abrir: AbrirSesion) -> None:
    try:
        for evento in procesar(reporte_id, abrir):
            ejecucion.agregar(evento)
    except Exception:  # noqa: BLE001  el capataz debe recibir una respuesta igual
        ejecucion.agregar({"tipo": "error", "mensaje": "No pude procesar el reporte."})
        raise
    finally:
        ejecucion.terminar()


def seguir(reporte_id: int, abrir: AbrirSesion) -> Iterator[dict[str, Any]]:
    """Eventos del reporte: los de la ejecución en memoria o, si no hay, una nueva."""
    with _candado:
        ejecucion = _ejecuciones.get(reporte_id)
    if ejecucion is None:
        nueva = registrar(reporte_id)
        if nueva is not None:
            threading.Thread(target=ejecutar, args=(reporte_id, nueva, abrir), daemon=True).start()
        with _candado:
            ejecucion = _ejecuciones[reporte_id]
    leidos = 0
    while True:
        with ejecucion.condicion:
            if leidos == len(ejecucion.eventos) and ejecucion.terminada_en is None:
                ejecucion.condicion.wait(timeout=LATIDO_SEGUNDOS)
            nuevos = ejecucion.eventos[leidos:]
            terminada = ejecucion.terminada_en is not None
        leidos += len(nuevos)
        yield from (dict(e) for e in nuevos)
        if terminada and leidos == len(ejecucion.eventos):
            return
        if not nuevos:
            yield {"tipo": "latido"}
