import numpy as np
import pandas as pd
import pytest

from ratingcheck import events as ev
from ratingcheck import passes


def _pass(i, xs, ys, xe, ye, sub=ev.SIMPLE_PASS, accurate=True, match=1):
    return {
        "id": i,
        "matchId": match,
        "teamId": 1,
        "playerId": 7,
        "area": "Test",
        "eventId": ev.PASS,
        "subEventId": sub,
        "x_start": xs,
        "y_start": ys,
        "x_end": xe,
        "y_end": ye,
        "tag_ids": [ev.ACCURATE if accurate else ev.NOT_ACCURATE],
    }


def test_geometry_and_outcome():
    rows = [_pass(1, 50, 50, 60, 50), _pass(2, 50, 50, 40, 50, accurate=False)]
    p = passes.passes_table(pd.DataFrame(rows)).set_index("id")
    assert p.loc[1, "length"] == pytest.approx(10.5)
    assert p.loc[1, "forward"] == pytest.approx(10.5)
    assert p.loc[1, "angle"] == pytest.approx(0)
    assert p.loc[2, "angle"] == pytest.approx(np.pi)
    assert p.loc[1, "completed"] == 1 and p.loc[2, "completed"] == 0


def test_corner_placeholder_end_is_missing():
    rows = [
        _pass(1, 80, 10, 0, 0, sub=ev.CROSS, accurate=False),
        _pass(2, 80, 90, 100, 100, sub=ev.CROSS, accurate=False),
    ]
    p = passes.passes_table(pd.DataFrame(rows))
    assert p["end_unknown"].tolist() == [1, 1]
    assert p["x_end"].isna().all() and p["length"].isna().all()


def test_non_passes_are_dropped():
    shot = _pass(1, 90, 50, 100, 50)
    shot["eventId"] = ev.SHOT
    p = passes.passes_table(pd.DataFrame([shot, _pass(2, 50, 50, 60, 50)]))
    assert p["id"].tolist() == [2]


def test_out_of_fold_xp_on_synthetic_data():
    rng = np.random.default_rng(0)
    rows = []
    for i in range(3000):
        xs, ys = rng.uniform(10, 90), rng.uniform(10, 90)
        xe, ye = np.clip(xs + rng.normal(0, 25), 1, 99), np.clip(ys + rng.normal(0, 25), 1, 99)
        length = np.hypot((xe - xs) * 1.05, (ye - ys) * 0.68)
        ok = rng.uniform() < 1 / (1 + np.exp(-(3 - 0.1 * length)))
        rows.append(_pass(i, xs, ys, xe, ye, accurate=ok, match=i % 60))
    p = passes.passes_table(pd.DataFrame(rows))
    xp = passes.out_of_fold_xp(p)
    assert xp.notna().all()
    assert xp.sum() == pytest.approx(p["completed"].sum(), rel=0.05)
    table = passes.calibration_table(p["completed"], xp, bins=5)
    assert table["passes"].sum() == len(p)
