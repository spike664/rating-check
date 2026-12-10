import numpy as np
import pandas as pd
import pytest

from ratingcheck import season

COUNT_COLS = [
    "minutes",
    "shots",
    "np_goals",
    "np_xg",
    "fouls",
    "short_passes",
    "short_completed",
    "short_xp",
    "long_passes",
    "long_completed",
    "long_xp",
    "cross_passes",
    "cross_completed",
    "cross_xp",
    "gatt_won",
    "gatt_lost",
    "gdef_won",
    "gdef_lost",
    "air_won",
    "air_lost",
]


def _row(player, match, **counts):
    row = {c: 0 for c in COUNT_COLS}
    row.update(playerId=player, matchId=match, teamId=1, league="Test", **counts)
    return row


def test_season_metric_formulas():
    pm = pd.DataFrame(
        [
            _row(
                1,
                1,
                minutes=90,
                shots=6,
                np_goals=2,
                np_xg=1.0,
                fouls=1,
                gdef_won=6,
                gdef_lost=4,
                short_passes=60,
                short_completed=55,
                short_xp=50.0,
            ),
            _row(
                1,
                2,
                minutes=90,
                shots=6,
                np_goals=0,
                np_xg=0.4,
                fouls=2,
                gdef_won=4,
                gdef_lost=6,
                short_passes=60,
                short_completed=50,
                short_xp=51.0,
            ),
        ]
    )
    m = season.season_metrics(pm).loc[1]
    assert m.finishing == pytest.approx((2 - 1.4) / 12)
    assert m.fouls_p90 == pytest.approx(1.5)
    assert m.gdef_win == pytest.approx(0.5)
    assert m.short_passing == pytest.approx((105 - 101) / 120)


def test_too_few_opportunities_is_missing():
    pm = pd.DataFrame([_row(1, 1, minutes=90, shots=3, np_goals=1, np_xg=0.5)])
    m = season.season_metrics(pm).loc[1]
    assert np.isnan(m.finishing) and m.finishing_n == 3


def test_eligibility_minutes_and_goalkeepers():
    pm = pd.DataFrame([_row(1, 1, minutes=900), _row(2, 1, minutes=899), _row(3, 1, minutes=950)])
    roles = pd.Series({1: "DF", 2: "MD", 3: "GK"})
    elig = season.eligible_players(pm, roles)
    assert elig.to_dict() == {1: "defender"}


def test_split_halves_alternate_by_date():
    pm = pd.DataFrame([_row(1, m, minutes=90) for m in (10, 11, 12, 13)])
    dates = pd.Series({10: "2018-01-04", 11: "2018-01-01", 12: "2018-01-03", 13: "2018-01-02"})
    odd, even = season.split_halves(pm, dates)
    assert odd["matchId"].tolist() == [11, 12] and even["matchId"].tolist() == [13, 10]


def test_spearman_brown():
    assert season.spearman_brown(0.5) == pytest.approx(2 / 3)


def test_reliability_high_for_stable_metric_and_low_for_noise():
    rng = np.random.default_rng(0)
    rows = []
    for p in range(200):
        skill = rng.uniform(0.5, 3.0)  # fouls per match
        for m in range(30):
            rows.append(
                _row(
                    p,
                    m,
                    minutes=90,
                    fouls=rng.poisson(skill),
                    gatt_won=rng.binomial(4, 0.5),
                    gatt_lost=2,
                )
            )
    pm = pd.DataFrame(rows)
    dates = pd.Series({m: f"2018-01-{m + 1:02d}" for m in range(30)})
    odd, even = season.split_halves(pm, dates)
    rel = season.reliability(odd, even, pd.Index(range(200))).set_index("metric")
    assert rel.loc["fouls_p90", "reliability"] > 0.8
    assert abs(rel.loc["gatt_win", "reliability"]) < 0.3
