from fastapi.testclient import TestClient

from app.main import app

# Cliente de prueba: llama a la aplicación sin arrancar un servidor real.
client = TestClient(app)


def test_health_responde_ok():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
