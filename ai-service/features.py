"""Feature extraction, shared by training (train.py) and serving (main.py).

Never compute features anywhere else: if training and serving differ,
the model silently gives wrong scores.
"""
import numpy as np

UTC_OFFSET_HOURS = 4  # Armenia, no daylight saving time

FEATURE_NAMES = ["temperature", "humidity", "air_quality", "hour_sin", "hour_cos"]


def local_hour(ts) -> np.ndarray:
    """Hour of day (0–24, fractional) in Armenian local time."""
    ts = np.asarray(ts, dtype=np.int64)
    return ((ts + UTC_OFFSET_HOURS * 3600) % 86400) / 3600.0


def build_features(temperature, humidity, air_quality, timestamp) -> np.ndarray:
    """Return an (n_readings, 5) array. Accepts single values or arrays."""
    t = np.atleast_1d(np.asarray(temperature, dtype=float))
    h = np.atleast_1d(np.asarray(humidity, dtype=float))
    a = np.atleast_1d(np.asarray(air_quality, dtype=float))
    angle = 2 * np.pi * local_hour(np.atleast_1d(timestamp)) / 24
    return np.column_stack([t, h, a, np.sin(angle), np.cos(angle)])


def features_from_frame(df) -> np.ndarray:
    return build_features(df["temperature"].to_numpy(), df["humidity"].to_numpy(),
                          df["air_quality"].to_numpy(), df["timestamp"].to_numpy())