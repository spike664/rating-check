import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from ratingcheck import replication


def test_leave_one_league_out_never_uses_own_league():
    rng = np.random.default_rng(0)
    n = 400
    df = pd.DataFrame({"area": np.repeat(["A", "B"], n // 2), "x": rng.normal(size=n)})
    # League A: y follows x; league B: y is the opposite. A model trained only on the other
    # league must then predict badly in each league.
    df["y"] = np.where(df["area"] == "A", df["x"] > 0, df["x"] < 0).astype(int)
    pred = replication.leave_one_league_out(df, ["x"], "y", LogisticRegression)
    for league in ("A", "B"):
        part = df["area"] == league
        accuracy = ((pred[part] > 0.5) == df.loc[part, "y"]).mean()
        assert accuracy < 0.1


def test_replace_expected_swaps_only_expected_columns():
    pm = pd.DataFrame(
        {
            "playerId": [1, 2],
            "matchId": [10, 10],
            "minutes": [90, 90],
            "shots": [1, 0],
            "np_xg": [0.3, 0.0],
            "short_passes": [2, 0],
            "short_xp": [1.5, 0.0],
        }
    )
    shots = pd.DataFrame({"playerId": [1], "matchId": [10], "goal": [1], "xg": [0.9]})
    passes = pd.DataFrame(
        {
            "playerId": [1, 1],
            "matchId": [10, 10],
            "subEventId": [85, 85],
            "length": [10.0, 12.0],
            "completed": [1, 0],
            "xp": [0.4, 0.4],
        }
    )
    out = replication.replace_expected(pm, shots, passes)
    assert list(out.columns) == list(pm.columns)
    assert out.loc[0, "np_xg"] == 0.9
    assert out.loc[0, "short_xp"] == 0.8
    assert out.loc[0, "shots"] == 1
    assert out.loc[1, "np_xg"] == 0.0


def test_replication_summary_counts_positive_leagues():
    league_cells = pd.DataFrame(
        {
            "league": ["L1", "L2", "L3", "L4", "L5"] * 2,
            "id": ["H1"] * 5 + ["H2"] * 5,
            "group": ["defender"] * 10,
            "rho": [0.1, 0.2, 0.3, 0.1, -0.1, 0.1, -0.2, -0.1, 0.2, np.nan],
        }
    )
    primary = pd.DataFrame(
        {"id": ["H1", "H2"], "group": ["defender", "defender"], "label": ["supported", "weak"]}
    )
    out = replication.replication_summary(league_cells, primary).set_index("id")
    assert out.loc["H1", "leagues_positive"] == 4
    assert out.loc["H1", "replicated"]
    assert out.loc["H2", "leagues_positive"] == 2
    assert not out.loc["H2", "replicated"]


def test_league_offset_recovers_shift():
    rng = np.random.default_rng(1)
    rows = []
    for league, shift in [("England", 0.0), ("Spain", 3.0), ("Italy", -2.0)]:
        m = rng.normal(size=200)
        rows.append(
            pd.DataFrame(
                {
                    "group": "defender",
                    "league": league,
                    "short_passing": m,
                    "attacking_short_passing": 60 + 5 * m + shift + rng.normal(0, 0.5, 200),
                }
            )
        )
    table = pd.concat(rows, ignore_index=True)
    primary = pd.DataFrame({"id": ["H2"], "group": ["defender"], "label": ["supported"]})
    out = replication.league_offset(table, primary, n_boot=200).set_index("league")
    assert abs(out.loc["Spain", "offset"] - 3.0) < 0.3
    assert abs(out.loc["Italy", "offset"] + 2.0) < 0.3
    assert out.loc["Spain", "ci_low"] < 3.0 < out.loc["Spain", "ci_high"]
