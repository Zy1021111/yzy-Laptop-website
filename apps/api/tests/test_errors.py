from fastapi import Query
from fastapi.testclient import TestClient

from app.core.exceptions import APIError
from app.main import create_app


def test_domain_error_uses_unified_envelope():
    application = create_app()

    async def raise_error() -> None:
        raise APIError(status_code=404, code="LAPTOP_NOT_FOUND", message="未找到指定笔记本")

    application.add_api_route("/test-error", raise_error)
    response = TestClient(application).get("/test-error")

    assert response.status_code == 404
    body = response.json()["error"]
    assert body["code"] == "LAPTOP_NOT_FOUND"
    assert body["message"] == "未找到指定笔记本"
    assert body["request_id"] == response.headers["X-Request-ID"]


def test_validation_error_uses_unified_envelope():
    application = create_app()

    async def validate(limit: int = Query(ge=1)) -> dict[str, int]:
        return {"limit": limit}

    application.add_api_route("/test-validation", validate)
    response = TestClient(application).get("/test-validation?limit=0")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["request_id"] == response.headers["X-Request-ID"]
