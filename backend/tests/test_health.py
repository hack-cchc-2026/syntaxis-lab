from fastapi.testclient import TestClient

from app.main import app


def test_health_responde_ok() -> None:
    respuesta = TestClient(app).get("/health")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok"}


def test_openapi_disponible() -> None:
    respuesta = TestClient(app).get("/openapi.json")
    assert respuesta.status_code == 200
    assert respuesta.json()["info"]["title"] == "EDP 0 HH API"
