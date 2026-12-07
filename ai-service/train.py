"""Train the detectors once and save them to models/.

Run:  python train.py
Uses data/synthetic/train.csv (run dataset.py first), or generates it in memory.
"""
import json
import sys
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import IsolationForest

from baseline import check_baseline, fit_baseline
from dataset import OUT_DIR, generate_normal, make_evaluation
from features import FEATURE_NAMES, features_from_frame
from model import MODEL_PATH

VALIDATION_DAYS = 2        # last days of training data, held out to set the threshold
FALSE_ALARM_RATE = 0.002   # 0.2 % of normal readings may be flagged by the forest
RANDOM_STATE = 42


def load_csv_or_generate(name: str, generator) -> pd.DataFrame:
    path = OUT_DIR / name
    if path.exists():
        return pd.read_csv(path)
    print(f"{path} not found, generating it in memory")
    return generator()


def baseline_flags(df: pd.DataFrame, baseline: dict) -> np.ndarray:
    return np.array([
        check_baseline(baseline, r.temperature, r.humidity, r.air_quality, r.timestamp)[1] != []
        for r in df.itertuples()
    ])


def main() -> None:
    df = load_csv_or_generate("train.csv", generate_normal)
    if (df["label"] != "normal").any():
        sys.exit("Training data must contain only normal readings.")

    # Split by time, never randomly: validation is the most recent period.
    cutoff = df["timestamp"].max() - VALIDATION_DAYS * 86400
    train_df = df[df["timestamp"] <= cutoff]
    val_df = df[df["timestamp"] > cutoff]

    forest = IsolationForest(n_estimators=200, max_samples=256, contamination="auto",
                             random_state=RANDOM_STATE, n_jobs=-1)
    forest.fit(features_from_frame(train_df))
    forest.set_params(n_jobs=1)  # single readings at serving time: parallelism only adds overhead

    val_scores = forest.score_samples(features_from_frame(val_df))
    threshold = float(np.quantile(val_scores, FALSE_ALARM_RATE))
    median = float(np.median(val_scores))
    if not median > threshold:
        sys.exit("Invalid calibration: median score must be above the threshold.")

    baseline = fit_baseline(train_df)

    bundle = {
        "model": forest,
        "features": FEATURE_NAMES,
        "threshold": threshold,
        "median_score": median,
        "baseline": baseline,
        "false_alarm_rate_target": FALSE_ALARM_RATE,
        "n_train": int(len(train_df)),
        "n_validation": int(len(val_df)),
        "sklearn_version": sklearn.__version__,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, MODEL_PATH)
    metadata = {k: v for k, v in bundle.items() if k != "model"}
    (MODEL_PATH.parent / "metadata.json").write_text(json.dumps(metadata, indent=2))

    val_flags = (val_scores < threshold) | baseline_flags(val_df, baseline)
    print(f"Trained on {len(train_df)} readings, validated on {len(val_df)}")
    print(f"Forest threshold: {threshold:.4f}   Median normal score: {median:.4f}")
    print(f"False alarms on validation (forest + baseline): {val_flags.mean() * 100:.2f}%")
    print(f"Saved: {MODEL_PATH}")

    # Quick preview only. The full evaluation (with history checks) is a Day 3 task.
    ev = load_csv_or_generate("eval.csv", make_evaluation)
    forest_flags = forest.score_samples(features_from_frame(ev)) < threshold
    base_flags = baseline_flags(ev, baseline)
    preview = pd.DataFrame({
        "label": ev["label"],
        "forest": forest_flags,
        "baseline": base_flags,
        "combined": forest_flags | base_flags,
    }).groupby("label").mean().mul(100).round(1)
    print("\nPreview on eval data (% of readings flagged):")
    print(preview.to_string())


if __name__ == "__main__":
    main()