import pandas as pd
import pytest

from dataset import ANOMALY_TYPES, generate_normal, make_evaluation
from rules import check_physical

COLUMNS = ["sensor_id", "timestamp", "temperature", "humidity", "air_quality", "label"]


@pytest.fixture(scope="module")
def small_train():
    return generate_normal(n_sensors=3, days=2)


@pytest.fixture(scope="module")
def evaluation():
    return make_evaluation()


def test_generation_is_reproducible():
    a = generate_normal(n_sensors=2, days=1, seed=1)
    b = generate_normal(n_sensors=2, days=1, seed=1)
    c = generate_normal(n_sensors=2, days=1, seed=2)
    pd.testing.assert_frame_equal(a, b)
    assert not a.equals(c)


def test_training_data_is_clean_and_physically_valid(small_train):
    assert list(small_train.columns) == COLUMNS
    assert (small_train["label"] == "normal").all()
    for row in small_train.to_dict("records"):
        assert check_physical(row) == []


def test_team_example_reading_is_typical():
    train = generate_normal()
    example = {"temperature": 24.5, "humidity": 60.0, "air_quality": 42.0}
    for column, value in example.items():
        low, high = train[column].quantile([0.05, 0.95])
        assert low <= value <= high, f"{column}={value} not typical ({low:.1f}–{high:.1f})"


def test_evaluation_contains_every_anomaly_type(evaluation):
    labels = set(evaluation["label"])
    assert labels == {"normal", *ANOMALY_TYPES}
    assert evaluation["timestamp"].min() > generate_normal(n_sensors=1)["timestamp"].max()


def test_only_physical_anomalies_break_physical_rules(evaluation):
    for row in evaluation.to_dict("records"):
        violates = check_physical(row) != []
        assert violates == (row["label"] == "physical"), row