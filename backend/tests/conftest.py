"""Configura un frontend compilado de mentira para probar la API sin compilar la web."""
import os
import sys
import tempfile
from pathlib import Path

STATIC = Path(tempfile.mkdtemp(prefix="rito-static-"))
(STATIC / "assets").mkdir()
(STATIC / "index.html").write_text("<!doctype html><title>Rito</title>", encoding="utf-8")
(STATIC / "favicon.png").write_bytes(b"\x89PNG\r\n")
(STATIC.parent / "secreto.txt").write_text("no debe salir", encoding="utf-8")
os.environ["EDP_STATIC"] = str(STATIC)
os.environ.pop("ANTHROPIC_API_KEY", None)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
