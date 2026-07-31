from uuid import UUID

from fastapi.testclient import TestClient

from app.main import create_app

client = TestClient(create_app())
ONE = "00000000-0000-0000-0000-000000000001"
TWO = "00000000-0000-0000-0000-000000000002"
MISSING = "00000000-0000-0000-0000-000000000099"


def test_compare_requires_two_unique_variants():
    assert client.get(f"/api/v1/compare?variant_id={ONE}").status_code == 400
    assert client.get(f"/api/v1/compare?variant_id={ONE}&variant_id={ONE}").status_code == 400


def test_compare_rejects_more_than_four_variants():
    ids = [str(UUID(int=index)) for index in range(1, 6)]
    response = client.get("/api/v1/compare?" + "&".join(f"variant_id={value}" for value in ids))
    assert response.status_code == 400


def test_compare_deduplicates_and_returns_missing_ids():
    response = client.get(f"/api/v1/compare?variant_id={ONE}&variant_id={TWO}&variant_id={ONE}&variant_id={MISSING}")
    assert response.status_code == 200
    body = response.json()
    assert [item["variant_id"] for item in body["items"]] == [ONE, TWO]
    assert body["invalid_variant_ids"] == [MISSING]
    assert body["items"][0]["specs"]["panel_type"] is None
    assert body["items"][0]["price_summary"]["current_lowest_price"] == "6499.00"
