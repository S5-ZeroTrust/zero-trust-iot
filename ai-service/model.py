"""Loading the trained detectors and combining them into one verdict."""
from pathlib import Path

import joblib
import numpy as np

from baseline import check_baseline
from features import FEATURE_NAMES, build_features

MODEL_PATH = Path(__file__).parent / "models" / "isolation_forest.joblib"

UNUSUAL_PATTERN = "Unusual sensor measurement pattern"


def score_to_confidence(raw, threshold: float, median: float) -> np.ndarray:
    """Map raw Isolation Forest scores to 0–1.

    The median normal score maps to 1.0 and the decision threshold to 0.5,
    linearly, clipped to [0, 1]. This is a trust score, not a probability.
    """
    raw = np.asarray(raw, dtype=float)
    conf = 0.5 + 0.5 * (raw - threshold) / (median - threshold)
    return np.clip(conf, 0.0, 1.0)


class AnomalyModel:
    def __init__(self, bundle: dict):
        if bundle.get("features") != FEATURE_NAMES:
            raise ValueError("Model was trained with different features; retrain with train.py")
        if "baseline" not in bundle:
            raise ValueError("Model file has no baseline; retrain with train.py")
        self.forest = bundle["model"]
        self.threshold = float(bundle["threshold"])
        self.median = float(bundle["median_score"])
        self.baseline = bundle["baseline"]
        self.metadata = {k: v for k, v in bundle.items() if k != "model"}

    @classmethod
    def load(cls, path: Path = MODEL_PATH) -> "AnomalyModel":
        return cls(joblib.load(path))

    def assess(self, temperature: float, humidity: float, air_quality: float,
               timestamp: int) -> tuple[float, bool, list[str]]:
        """Return (confidence, is_anomaly, reasons) for one reading."""
        x = build_features(temperature, humidity, air_quality, timestamp)
        raw = float(self.forest.score_samples(x)[0])
        forest_conf = float(score_to_confidence(raw, self.threshold, self.median))

        base_conf, reasons = check_baseline(self.baseline, temperature, humidity,
                                            air_quality, timestamp)
        if raw < self.threshold:
            reasons.append(UNUSUAL_PATTERN)

        # A reading is only as trustworthy as its weakest check.
        confidence = min(forest_conf, base_conf)
        return confidence, bool(reasons), reasons