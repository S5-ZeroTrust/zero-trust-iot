import pytest
from fastapi.testclient import TestClient

import main
from dataset import generate_normal

client = TestClient(main.app)

VALID = {
    "sensor_id": "sensor-001",
    "timestamp": 1796587200,
    "nonce": "unique-message-001",
    "temperature": 24.5,
    "humidity": 60.0,
    "air_quality": 42.0,
}


def to_payload(row: dict, i: int) -> dict:
    return {
        "sensor_id": row["sensor_id"],
        "timestamp": int(row["timestamp"]),
        "nonce": f"test-{i}",
        "temperature": float(row["temperature"]),
        "humidity": float(row["humidity"]),
        "air_quality": float(row["air_quality"]),
    }


@pytest.fixture(scope="module")
def normal_payloads():
    # Normal readings the model never trained on (different seed), spread over a day.
    df = generate_normal(n_sensors=2, days=1, seed=123)
    return [to_payload(r, i) for i, r in enumerate(df.iloc[::12].to_dict("records"))]


# --- Contract and input validation ---

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "model_loaded": True}


def test_predict_returns_exact_contract():
    r = client.post("/predict", json=VALID)
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"confidence", "is_anomaly", "reasons"}
    assert 0.0 <= body["confidence"] <= 1.0
    assert isinstance(body["is_anomaly"], bool)
    assert isinstance(body["reasons"], list)
    assert body["is_anomaly"] == (body["reasons"] != [])


def test_integer_values_accepted():
    assert client.post("/predict", json={**VALID, "humidity": 60}).status_code == 200


def test_missing_field_rejected():
    bad = {k: v for k, v in VALID.items() if k != "humidity"}
    assert client.post("/predict", json=bad).status_code == 422


def test_wrong_type_rejected():
    assert client.post("/predict", json={**VALID, "temperature": "hot"}).status_code == 422


def test_numeric_string_rejected():
    assert client.post("/predict", json={**VALID, "temperature": "24.5"}).status_code == 422


# --- Rules ---

def test_physically_invalid_reading_is_anomaly():
    r = client.post("/predict", json={**VALID, "humidity": 120.0, "temperature": 75.0})
    body = r.json()
    assert r.status_code == 200
    assert body["is_anomaly"] is True
    assert body["confidence"] == 0.0
    assert len(body["reasons"]) == 2


# --- Model ---

def test_normal_readings_are_mostly_accepted(normal_payloads):
    results = [client.post("/predict", json=p).json() for p in normal_payloads]
    flagged = sum(r["is_anomaly"] for r in results)
    assert flagged <= 2, f"{flagged} of {len(results)} normal readings flagged"


def test_temperature_spike_is_flagged(normal_payloads):
    p = {**normal_payloads[10], "temperature": normal_payloads[10]["temperature"] + 15}
    body = client.post("/predict", json=p).json()
    assert body["is_anomaly"] is True
    assert body["confidence"] < 0.5
    assert body["reasons"][0].startswith("Temperature")
    assert "above" in body["reasons"][0]


def test_inconsistent_humidity_is_flagged(normal_payloads):
    base = normal_payloads[20]
    p = {**base, "humidity": min(base["humidity"] + 35, 100.0)}
    body = client.post("/predict", json=p).json()
    assert body["is_anomaly"] is True
    assert any(r.startswith("Humidity") for r in body["reasons"])


# --- Model missing: fail closed, but rules still work ---

def test_health_degraded_without_model(monkeypatch):
    monkeypatch.setattr(main, "MODEL", None)
    r = client.get("/health")
    assert r.status_code == 503
    assert r.json()["model_loaded"] is False


def test_predict_unavailable_without_model(monkeypatch):
    monkeypatch.setattr(main, "MODEL", None)
    assert client.post("/predict", json=VALID).status_code == 503


def test_rules_still_apply_without_model(monkeypatch):
    monkeypatch.setattr(main, "MODEL", None)
    r = client.post("/predict", json={**VALID, "humidity": 120.0})
    assert r.status_code == 200
    assert r.json()["is_anomaly"] is True