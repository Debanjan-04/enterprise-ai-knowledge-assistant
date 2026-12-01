from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_root_returns_application_message() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Enterprise AI Knowledge Assistant API is running"
    }


def test_health_endpoint_returns_healthy_status() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
