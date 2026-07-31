from fastapi.testclient import TestClient

from app.main import create_app

client = TestClient(create_app())


def test_laptop_list_returns_paginated_contract():
    response = client.get("/api/v1/laptops?page=1&page_size=24")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"items", "pagination"}
    assert body["pagination"] == {
        "page": 1,
        "page_size": 24,
        "total": 1,
        "total_pages": 1,
    }
    assert body["items"][0]["slug"] == "demo-laptop"


def test_laptop_list_accepts_search_sort_and_filters():
    response = client.get(
        "/api/v1/laptops?q=demo&sort=price_asc&brand=lenovo&category=%E8%BD%BB%E8%96%84%E6%9C%AC"
    )

    assert response.status_code == 200
    assert response.json()["items"][0]["slug"] == "demo-laptop"


def test_laptop_detail_returns_product_contract():
    response = client.get("/api/v1/laptops/demo-laptop")

    assert response.status_code == 200
    assert response.json()["brand"]["slug"] == "lenovo"
    assert response.json()["status"] == "published"


def test_missing_laptop_returns_error_contract():
    response = client.get("/api/v1/laptops/missing")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "LAPTOP_NOT_FOUND"


def test_brand_list_returns_items():
    response = client.get("/api/v1/brands")

    assert response.status_code == 200
    assert response.json()["items"][0]["slug"] == "lenovo"
