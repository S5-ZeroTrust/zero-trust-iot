"""Expected-value baseline learned from normal training data.

Complements the Isolation Forest, which has two known blind spots:
- Saturation: values far outside the training range score about the same as
  the most extreme training values, so a +15 °C spike may not stand out.
- Its splits look at one feature at a time, so a broken relationship between
  features (humidity that does not match temperature) is hard for it to see.

The baseline measures how far each value is from what is expected, in units
of typical variation (a z-score), and explains which value is off.
"""
import numpy as np
import pandas as pd

from features import local_hour

Z_WARN = 2.0   # up to this deviation: fully trusted (confidence 1.0)
Z_MAX = 4.0    # beyond this deviation: anomaly (confidence below 0.5)


def z_to_confidence(z: float) -> float:
    """|z| <= 2 -> 1.0, |z| = 4 -> 0.5, |z| >= 6 -> 0.0, linear in between."""
    return float(np.clip(1.0 - 0.5 * (abs(z) - Z_WARN) / (Z_MAX - Z_WARN), 0.0, 1.0))


def _hour_bin(ts) -> np.ndarray:
    return np.floor(local_hour(ts)).astype(int)


def fit_baseline(df: pd.DataFrame) -> dict:
    """Learn expected values and their typical variation from normal data."""
    hours = _hour_bin(df["timestamp"].to_numpy())
    temp_by_hour = df["temperature"].groupby(hours).mean().reindex(range(24))
    aqi_by_hour = df["air_quality"].groupby(hours).mean().reindex(range(24))
    if temp_by_hour.isna().any() or aqi_by_hour.isna().any():
        raise ValueError("Training data must cover all 24 hours of the day")

    temperature = df["temperature"].to_numpy()
    slope, intercept = np.polyfit(temperature, df["humidity"].to_numpy(), 1)

    temp_res = temperature - temp_by_hour.to_numpy()[hours]
    aqi_res = df["air_quality"].to_numpy() - aqi_by_hour.to_numpy()[hours]
    hum_res = df["humidity"].to_numpy() - (intercept + slope * temperature)

    # Stored as plain numbers (not a custom class) so the saved model stays
    # loadable even if this file is refactored later.
    return {
        "temp_by_hour": temp_by_hour.round(4).tolist(),
        "aqi_by_hour": aqi_by_hour.round(4).tolist(),
        "hum_intercept": float(intercept),
        "hum_slope": float(slope),
        "temp_scale": float(temp_res.std()),
        "hum_scale": float(hum_res.std()),
        "aqi_scale": float(aqi_res.std()),
    }


def check_baseline(b: dict, temperature: float, humidity: float, air_quality: float,
                   timestamp: int) -> tuple[float, list[str]]:
    """Return (confidence, reasons). Reasons are empty when the reading is normal."""
    h = int(_hour_bin(timestamp))
    expected_t = b["temp_by_hour"][h]
    expected_h = b["hum_intercept"] + b["hum_slope"] * temperature
    expected_a = b["aqi_by_hour"][h]

    z_t = (temperature - expected_t) / b["temp_scale"]
    z_h = (humidity - expected_h) / b["hum_scale"]
    z_a = (air_quality - expected_a) / b["aqi_scale"]

    reasons = []
    if abs(z_t) > Z_MAX:
        diff = temperature - expected_t
        direction = "above" if diff > 0 else "below"
        reasons.append(f"Temperature {temperature:g}°C is {abs(diff):.1f}°C {direction} "
                       f"the expected value for this hour")
    if abs(z_h) > Z_MAX:
        reasons.append(f"Humidity {humidity:g}% does not match the temperature "
                       f"(expected about {expected_h:.0f}%)")
    if abs(z_a) > Z_MAX:
        reasons.append(f"Air quality {air_quality:g} AQI is unusual for this hour "
                       f"(expected about {expected_a:.0f})")

    confidence = min(z_to_confidence(z) for z in (z_t, z_h, z_a))
    return confidence, reasons