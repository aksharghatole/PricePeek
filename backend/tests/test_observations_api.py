from fastapi.testclient import TestClient

from pricepeek import api


def test_observations_rejects_invalid_barcode_before_fetch(monkeypatch):
    called = False

    async def unexpected_fetch(client, barcode):
        nonlocal called
        called = True
        return []

    monkeypatch.setattr(api.openprices, "fetch", unexpected_fetch)
    monkeypatch.setattr(api, "open_next", 0.0)

    with TestClient(api.app) as client:
        response = client.get("/v1/observations", params={"barcode": "4006381333932"})

    assert response.status_code == 422
    assert called is False


def test_observations_keeps_historical_data_separate_and_rate_limited(monkeypatch):
    async def fake_fetch(client, barcode):
        assert barcode == "4006381333931"
        return [{"price": 12500, "currency": "INR", "date": "2026-01-01"}]

    monkeypatch.setattr(api.openprices, "fetch", fake_fetch)
    monkeypatch.setattr(api, "open_next", 0.0)

    with TestClient(api.app) as client:
        response = client.get("/v1/observations", params={"barcode": "4006381333931"})
        limited = client.get("/v1/observations", params={"barcode": "4006381333931"})

    assert response.status_code == 200
    data = response.json()
    assert data["barcode"] == "4006381333931"
    assert data["observations"] == [
        {"price": 12500, "currency": "INR", "date": "2026-01-01"}
    ]
    assert data["attribution"]
    assert data["license"].endswith("/odbl/1-0/")
    assert "not current offers" in data["notice"]
    assert limited.status_code == 429
