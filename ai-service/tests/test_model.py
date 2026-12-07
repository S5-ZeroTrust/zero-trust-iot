import pytest

from features import FEATURE_NAMES, build_features, local_hour
from model import AnomalyModel, score_to_confidence

MIDNIGHT_LOCAL = 1796587200  # the team's example timestamp


@pytest.fixture(scope="module")
def model():
    return AnomalyModel.load()


def test_model_loads_with_expected_features(model):
    assert model.metadata["features"] == FEATURE_NAMES
    assert model.median > model.threshold


def test_confidence_anchors():
    threshold, median = -0.60, -0.45
    assert score_to_confidence(threshold, threshold, median) == pytest.approx(0.5)
    assert score_to_confidence(median, threshold, median) == pytest.approx(1.0)


def test_confidence_is_clipped():
    assert score_to_confidence(-1.0, -0.60, -0.45) == 0.0
    assert score_to_confidence(0.0, -0.60, -0.45) == 1.0


def test_hour_encoding_is_cyclic():
    assert local_hour(MIDNIGHT_LOCAL) == 0.0
    midnight = build_features(20, 60, 40, MIDNIGHT_LOCAL)[0, 3:]
    one_min_before = build_features(20, 60, 40, MIDNIGHT_LOCAL - 60)[0, 3:]
    noon = build_features(20, 60, 40, MIDNIGHT_LOCAL + 12 * 3600)[0, 3:]
    assert abs(midnight - one_min_before).sum() < abs(midnight - noon).sum()


def test_assessment_is_deterministic(model):
    a = model.assess(22.0, 60.0, 42.0, MIDNIGHT_LOCAL)
    b = model.assess(22.0, 60.0, 42.0, MIDNIGHT_LOCAL)
    assert a == b