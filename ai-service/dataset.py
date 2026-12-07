"""Synthetic sensor dataset: Day 1 stand-in for ClimateNet data.

Produces the same columns the ClimateNet loader will produce later:
sensor_id, timestamp (Unix seconds), temperature (°C), humidity (%),
air_quality (AQI), plus a `label` column ("normal" or an anomaly type).

Run:  python dataset.py
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

UTC_OFFSET_HOURS = 4          # Armenia, no daylight saving time
INTERVAL_SECONDS = 300        # one reading every 5 minutes
STEPS_PER_DAY = 86400 // INTERVAL_SECONDS
START_TS = 1796587200         # same timestamp as the team's example payload
SENSOR_OFFSET_SEED = 1000     # fixed, so each sensor keeps its offset in every dataset

OUT_DIR = Path(__file__).parent / "data" / "synthetic"

ANOMALY_TYPES = ("spike", "stuck", "drift", "spoof", "inconsistent", "physical")


@dataclass(frozen=True)
class Profile:
    """Normal behavior. Centered on the team's example reading (24.5 °C, 60 %, AQI 42)."""
    temp_mean: float = 22.0
    temp_daily_amp: float = 4.0        # ± °C over the day, peak at 15:00
    temp_noise: float = 0.3
    hum_mean: float = 60.0
    hum_per_degree: float = -2.0       # humidity falls 2 % per +1 °C
    hum_noise: float = 1.5
    aqi_mean: float = 42.0
    aqi_amp: float = 12.0              # two daily peaks (traffic-like)
    aqi_noise: float = 3.0
    sensor_temp_spread: float = 1.5    # permanent per-sensor differences
    sensor_hum_spread: float = 4.0
    sensor_aqi_spread: float = 6.0


def local_hour(ts) -> np.ndarray:
    """Hour of day (0–24, fractional) in Armenian local time."""
    ts = np.asarray(ts, dtype=np.int64)
    return ((ts + UTC_OFFSET_HOURS * 3600) % 86400) / 3600.0


def generate_normal(n_sensors: int = 10, days: int = 14, start_ts: int = START_TS,
                    seed: int = 42, profile: Profile = Profile()) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    steps = days * STEPS_PER_DAY
    ts = start_ts + np.arange(steps, dtype=np.int64) * INTERVAL_SECONDS
    hour = local_hour(ts)
    p = profile

    frames = []
    for i in range(n_sensors):
        # Per-sensor offsets come from their own fixed seed, so sensor-003 has the
        # same character in the training data and in the evaluation data.
        off = np.random.default_rng([SENSOR_OFFSET_SEED, i])
        t_off = off.normal(0, p.sensor_temp_spread)
        h_off = off.normal(0, p.sensor_hum_spread)
        a_off = off.normal(0, p.sensor_aqi_spread)

        daily = p.temp_daily_amp * np.sin(2 * np.pi * (hour - 9) / 24)
        temp = p.temp_mean + t_off + daily + rng.normal(0, p.temp_noise, steps)
        hum = (p.hum_mean + h_off
               + p.hum_per_degree * (temp - p.temp_mean - t_off)
               + rng.normal(0, p.hum_noise, steps))
        aqi = (p.aqi_mean + a_off
               + p.aqi_amp * np.sin(2 * np.pi * (hour - 8) / 12)
               + rng.normal(0, p.aqi_noise, steps))

        frames.append(pd.DataFrame({
            "sensor_id": f"sensor-{i + 1:03d}",
            "timestamp": ts,
            "temperature": temp.round(2),
            "humidity": np.clip(hum, 0, 100).round(2),
            "air_quality": np.clip(aqi, 0, 500).round(1),
            "label": "normal",
        }))
    return pd.concat(frames, ignore_index=True)


def inject(df: pd.DataFrame, sensor_id: str, kind: str, start: int, length: int,
           rng: np.random.Generator) -> None:
    """Modify `length` consecutive readings of one sensor in place and label them."""
    idx = df.index[df["sensor_id"] == sensor_id][start:start + length]
    p = Profile()
    if kind == "spike":
        df.loc[idx, "temperature"] += 12.0
    elif kind == "stuck":
        df.loc[idx, "temperature"] = df.loc[idx[0], "temperature"]
    elif kind == "drift":
        df.loc[idx, "temperature"] += np.linspace(0.0, 6.0, len(idx)).round(2)
    elif kind == "spoof":
        df.loc[idx, "temperature"] = rng.uniform(p.temp_mean - 6, p.temp_mean + 6, len(idx)).round(2)
        df.loc[idx, "humidity"] = rng.uniform(40, 80, len(idx)).round(2)
        df.loc[idx, "air_quality"] = rng.uniform(20, 70, len(idx)).round(1)
    elif kind == "inconsistent":
        df.loc[idx, "humidity"] = np.minimum(df.loc[idx, "humidity"] + 25.0, 100.0)
    elif kind == "physical":
        df.loc[idx, "humidity"] = 120.0
    else:
        raise ValueError(f"Unknown anomaly type: {kind}")
    df.loc[idx, "label"] = kind


# How long each anomaly lasts, in readings (one reading = 5 minutes).
ANOMALY_LENGTHS = {"spike": 3, "stuck": 36, "drift": 288, "spoof": 24,
                   "inconsistent": 12, "physical": 1}


def make_evaluation(days: int = 4, seed: int = 7) -> pd.DataFrame:
    """Normal data for the days right after training, with labeled anomalies.

    Sensors 1–6 each get one anomaly type, injected twice (first and third day).
    Sensors 7–10 stay fully normal, to measure false alarms.
    """
    start = START_TS + 14 * 86400
    df = generate_normal(days=days, start_ts=start, seed=seed)
    rng = np.random.default_rng(seed + 1)
    for i, kind in enumerate(ANOMALY_TYPES):
        sensor = f"sensor-{i + 1:03d}"
        for window_start in (200, 700):
            inject(df, sensor, kind, window_start, ANOMALY_LENGTHS[kind], rng)
    return df


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    train = generate_normal()
    evaluation = make_evaluation()
    train.to_csv(OUT_DIR / "train.csv", index=False)
    evaluation.to_csv(OUT_DIR / "eval.csv", index=False)

    print(f"train.csv: {len(train)} rows, {train['sensor_id'].nunique()} sensors")
    print(f"eval.csv:  {len(evaluation)} rows")
    print("\nEval labels:")
    print(evaluation["label"].value_counts().to_string())
    print("\nTraining value ranges:")
    print(train[["temperature", "humidity", "air_quality"]].describe().round(1).to_string())


if __name__ == "__main__":
    main()