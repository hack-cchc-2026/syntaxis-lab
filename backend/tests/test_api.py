"""Pruebas del puente de la API: la key nunca vuelve al navegador y los archivos servidos no salen de la carpeta."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
KEY_FALSA = "sk-ant-prueba-que-no-debe-volver"


def test_settings_no_devuelve_la_key():
    r = client.post("/api/settings", json={"api_key": KEY_FALSA, "effort": "low"})
    assert r.status_code == 200
    assert r.json()["has_key"] is True
    assert KEY_FALSA not in r.text
    assert KEY_FALSA not in client.get("/api/settings").text
    client.post("/api/settings", json={"borrar_key": True})
    assert client.get("/api/settings").json()["has_key"] is False


def test_esfuerzo_invalido():
    assert client.post("/api/settings", json={"effort": "turbo"}).status_code == 400


def test_llm_sin_key_responde_400():
    r = client.post("/api/llm", json={"system": "s", "user": "u"})
    assert r.status_code == 400


def test_sirve_la_app_y_archivos_de_la_raiz():
    assert "Rito" in client.get("/").text
    assert "Rito" in client.get("/oficina").text
    assert client.get("/favicon.png").headers["content-type"] == "image/png"


def test_no_sale_de_la_carpeta_static():
    r = client.get("/..%2Fsecreto.txt")
    assert "no debe salir" not in r.text


def test_llm_manda_pdf_como_documento(monkeypatch):
    import app.main as M

    visto = {}

    def falso(system, messages, max_tokens):
        visto["content"] = messages[-1]["content"]
        yield ("done", "ok", {"modelo": "prueba"})

    monkeypatch.setattr(M, "stream_text", falso)
    monkeypatch.setattr(type(M.SETTINGS), "has_key", property(lambda self: True))
    r = client.post("/api/llm", json={"system": "s", "user": "Revisa", "documents": [{"nombre": "protocolo.pdf", "data": "JVBERi0x"}]})
    assert r.status_code == 200
    assert '"type": "done"' in r.text
    c = visto["content"]
    assert [b["type"] for b in c] == ["document", "text"]
    assert c[0]["source"]["media_type"] == "application/pdf"
    assert c[0]["title"] == "protocolo.pdf"
