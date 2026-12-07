import pytest

from baseline import Z_MAX, Z_WARN, check_baseline, fit_baseline, z_to_confidence
from dataset import generate_normal
from features import local_hour


@pytest.fixture(scope="module")
def data():
    return generate_normal(n_sensors=5, days=3)


@pytest.fixture(scope="module")
def baseline(data):
    return fit_baseline(data)


def check(baseline, row, **changes):
    values = {"temperature": row.temperature, "humidity": row.humidity,
              "air_quality": row.air_quality, **changes}
    return check_baseline(baseline, values["temperature"], values["humidity"],
                          values["air_quality"], row.timestamp)


def test_z_to_confidence_anchors():
    assert z_to_confidence(0.0) == 1.0
    assert z_to_confidence(Z_WARN) == 1.0
    assert z_to_confidence(Z_MAX) == pytest.approx(0.5)
    assert z_to_confidence(-Z_MAX) == pytest.approx(0.5)
    assert z_to_confidence(10.0) == 0.0


def test_normal_readings_pass(data, baseline):
    flagged = sum(check(baseline, r)[1] != [] for r in data.itertuples())
    assert flagged / len(data) < 0.01


def test_warm_spike_is_explained(data, baseline):
    row = data.iloc[100]
    confidence, reasons = check(baseline, row, temperature=row.temperature + 15)
    assert confidence < 0.5
    assert reasons[0].startswith("Temperature")
    assert "above" in reasons[0]


def test_cold_spike_says_below(data, baseline):
    row = data.iloc[100]
    _, reasons = check(baseline, row, temperature=row.temperature - 15)
    assert "below" in reasons[0]


def test_humidity_mismatch_is_explained(data, baseline):
    row = data.iloc[200]
    _, reasons = check(baseline, row, humidity=min(row.humidity + 35, 100.0))
    assert any(r.startswith("Humidity") for r in reasons)


def test_training_data_must_cover_all_hours(data):
    morning_only = data[local_hour(data["timestamp"].to_numpy()) < 12]
    with pytest.raises(ValueError):
        fit_baseline(morning_only)