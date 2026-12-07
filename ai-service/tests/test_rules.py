import math

import pytest

from rules import LIMITS, Range, check_physical, load_limits

NORMAL = {"temperature": 24.5, "humidity": 60.0, "air_quality": 42.0}


def test_normal_reading_has_no_violations():
    assert check_physical(NORMAL) == []


@pytest.mark.parametrize("field, value", [
    ("temperature", -50.1),
    ("temperature", 60.1),
    ("humidity", -0.1),
    ("humidity", 100.1),
    ("air_quality", -1.0),
    ("air_quality", 500.1),
])
def test_out_of_range_is_rejected(field, value):
    reasons = check_physical({**NORMAL, field: value})
    assert len(reasons) == 1
    assert "outside the physical range" in reasons[0]


@pytest.mark.parametrize("field, value", [
    ("temperature", -50.0),
    ("temperature", 60.0),
    ("humidity", 0.0),
    ("humidity", 100.0),
    ("air_quality", 0.0),
    ("air_quality", 500.0),
])
def test_boundaries_are_valid(field, value):
    assert check_physical({**NORMAL, field: value}) == []


def test_multiple_violations_are_all_reported():
    reasons = check_physical({"temperature": 99.0, "humidity": 150.0, "air_quality": 42.0})
    assert len(reasons) == 2
    assert reasons[0].startswith("Temperature")
    assert reasons[1].startswith("Humidity")


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_non_finite_is_rejected(value):
    reasons = check_physical({**NORMAL, "humidity": value})
    assert reasons == ["Humidity is not a finite number"]


def test_reason_is_readable():
    reasons = check_physical({**NORMAL, "humidity": 120.0})
    assert reasons == ["Humidity 120% is outside the physical range [0, 100]%"]


def test_limits_configurable_from_environment(monkeypatch):
    monkeypatch.setenv("TEMP_MAX", "40")
    limits = load_limits()
    assert check_physical({**NORMAL, "temperature": 45.0}, limits) != []
    assert check_physical({**NORMAL, "temperature": 45.0}, LIMITS) == []


def test_inverted_limits_refused(monkeypatch):
    monkeypatch.setenv("HUMIDITY_MIN", "80")
    monkeypatch.setenv("HUMIDITY_MAX", "20")
    with pytest.raises(ValueError):
        load_limits()
