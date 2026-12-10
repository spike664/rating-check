import numpy as np
import pandas as pd
import pytest

from ratingcheck import events as ev
from ratingcheck import xg


def _event(i, x, y, tags=(), event_id=ev.SHOT, sub=100, match=1):
    return {
        "id": i,
        "matchId": match,
        "teamId": 1,
        "playerId": 7,
        "area": "Test",
        "eventId": event_id,
        "subEventId": sub,
        "x_start": x,
        "y_start": y,
        "tag_ids": list(tags),
    }


def test_penalty_spot_geometry():
    # Penalty spot: 11 m out, central. Wyscout x = (105 - 11) / 105 * 100.
    shots = xg.shots_table(pd.DataFrame([_event(1, 94 / 105 * 100, 50)]))
    assert shots.loc[0, "distance"] == pytest.approx(11.0)
    assert shots.loc[0, "angle"] == pytest.approx(2 * np.arctan(3.66 / 11))


def test_flags_and_penalties_excluded():
    rows = [
        _event(1, 90, 50, tags=[ev.HEAD_BODY, ev.GOAL]),
        _event(2, 70, 40, event_id=ev.FREE_KICK, sub=ev.FREE_KICK_SHOT),
        _event(3, 89, 50, event_id=ev.FREE_KICK, sub=ev.PENALTY, tags=[ev.GOAL]),
        _event(4, 50, 50, event_id=ev.PASS, sub=ev.SIMPLE_PASS),
    ]
    shots = xg.shots_table(pd.DataFrame(rows)).set_index("id")
    assert list(shots.index) == [1, 2]
    assert shots.loc[1, "header"] == 1 and shots.loc[1, "goal"] == 1
    assert shots.loc[2, "free_kick"] == 1 and shots.loc[2, "goal"] == 0


def test_wide_shot_has_smaller_angle_than_central():
    shots = xg.shots_table(pd.DataFrame([_event(1, 85, 50), _event(2, 85, 10)]))
    assert shots.loc[0, "angle"] > shots.loc[1, "angle"]


def _synthetic_shots(n=2000, seed=0):
    rng = np.random.default_rng(seed)
    x = rng.uniform(60, 99, n)
    y = rng.uniform(20, 80, n)
    shots = xg.shots_table(pd.DataFrame([_event(i, x[i], y[i], match=i % 100) for i in range(n)]))
    p = 1 / (1 + np.exp(-(1.5 - 0.15 * shots["distance"])))
    shots["goal"] = (rng.uniform(size=n) < p).astype(int)
    return shots


def test_out_of_fold_xg_is_calibrated_on_synthetic_data():
    shots = _synthetic_shots()
    pred = xg.out_of_fold_xg(shots)
    assert pred.notna().all()
    assert pred.sum() == pytest.approx(shots["goal"].sum(), rel=0.1)
    assert xg.summary(shots["goal"], pred)["auc"] > 0.7


def test_calibration_table_bins_cover_all_shots():
    shots = _synthetic_shots()
    table = xg.calibration_table(shots["goal"], xg.out_of_fold_xg(shots), bins=5)
    assert table["shots"].sum() == len(shots)
    assert table["mean_xg"].is_monotonic_increasing
