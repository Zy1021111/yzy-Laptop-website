from fastapi.testclient import TestClient

from app.main import create_app


def test_health_reports_process_status():
    response = TestClient(create_app()).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_reports_adapter_neutral_status():
    response = TestClient(create_app()).get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_request_id_is_returned_and_can_be_provided():
    request_id = "request-123"
    response = TestClient(create_app()).get("/health", headers={"X-Request-ID": request_id})

    assert response.headers["X-Request-ID"] == request_id
