from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

VALID = {
    "sensor_id": "sensor-001",
    "timestamp": 1796587200,
    "nonce": "unique-message-001",
    "temperature": 24.5,
    "humidity": 60.0,
    "air_quality": 42.0,
}


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_predict_returns_exact_contract():
    r = client.post("/predict", json=VALID)
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"confidence", "is_anomaly", "reasons"}
    assert 0.0 <= body["confidence"] <= 1.0
    assert isinstance(body["is_anomaly"], bool)
    assert body["reasons"] == []


def test_integer_values_accepted():
    r = client.post("/predict", json={**VALID, "humidity": 60})
    assert r.status_code == 200


def test_missing_field_rejected():
    bad = {k: v for k, v in VALID.items() if k != "humidity"}
    assert client.post("/predict", json=bad).status_code == 422


def test_wrong_type_rejected():
    assert client.post("/predict", json={**VALID, "temperature": "hot"}).status_code == 422


def test_numeric_string_rejected():
    assert client.post("/predict", json={**VALID, "temperature": "24.5"}).status_code == 422

def test_physically_invalid_reading_is_anomaly():
    r = client.post("/predict", json={**VALID, "humidity": 120.0, "temperature": 75.0})
    assert r.status_code == 200
    body = r.json()
    assert body["is_anomaly"] is True
    assert body["confidence"] == 0.0
    assert len(body["reasons"]) == 2