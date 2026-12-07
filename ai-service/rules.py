"""Physical validity rules.

These limits are a demo policy agreed for this project, not universal
scientific limits. They can be changed with environment variables without
editing code, e.g. TEMP_MAX=55 uvicorn main:app ...
"""
import math
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Range:
    label: str   # name shown in reasons
    unit: str    # appended directly after the value
    low: float
    high: float


def _env_float(key: str, default: float) -> float:
    value = os.getenv(key)
    return float(value) if value is not None else default


def load_limits() -> dict[str, Range]:
    limits = {
        "temperature": Range("Temperature", "°C",
                             _env_float("TEMP_MIN", -50.0), _env_float("TEMP_MAX", 60.0)),
        "humidity": Range("Humidity", "%",
                          _env_float("HUMIDITY_MIN", 0.0), _env_float("HUMIDITY_MAX", 100.0)),
        "air_quality": Range("Air quality", " AQI",
                             _env_float("AQI_MIN", 0.0), _env_float("AQI_MAX", 500.0)),
    }
    for field, r in limits.items():
        if r.low >= r.high:
            raise ValueError(f"Invalid limits for {field}: min {r.low} must be below max {r.high}")
    return limits


LIMITS = load_limits()


def check_physical(reading: dict, limits: dict[str, Range] = LIMITS) -> list[str]:
    """Return a list of human-readable violations. Empty list = physically valid."""
    reasons = []
    for field, r in limits.items():
        value = reading[field]
        if not math.isfinite(value):
            reasons.append(f"{r.label} is not a finite number")
        elif not (r.low <= value <= r.high):
            reasons.append(
                f"{r.label} {value:g}{r.unit} is outside the physical range "
                f"[{r.low:g}, {r.high:g}]{r.unit}"
            )
    return reasons