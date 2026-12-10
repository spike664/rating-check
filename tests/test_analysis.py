import numpy as np
import pandas as pd

from ratingcheck import analysis


def _cell(status, p, rho_corrected, ci_high=0.5):
    return {"status": status, "p": p, "rho_corrected": rho_corrected, "ci_high": ci_high}


def test_labels_follow_protocol_rules():
    cells = pd.DataFrame(
        [
            _cell("testable", 0.0001, 0.45),
            _cell("testable", 0.0001, 0.20),
            _cell("testable", 0.30, 0.05),
            _cell("testable", 0.90, -0.30, ci_high=-0.05),
            _cell("noise-limited", np.nan, 0.9),
            _cell("not enough data", np.nan, 0.9),
        ]
    )
    out = analysis.label_cells(cells)
    assert list(out["label"]) == [
        "supported",
        "weak",
        "no evidence",
        "no evidence",
        "noise-limited",
        "not enough data",
    ]
    assert list(out["opposite_sign"]) == [False, False, False, True, False, False]
    assert out.attrs["tests"] == 4
    assert out["p_holm"].iloc[0] == 0.0004


def _table(n=150, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for group in analysis.GROUP_ORDER:
        skill = rng.normal(size=n)
        row = pd.DataFrame({a: rng.normal(size=n) for a in analysis.ATTRIBUTES})
        row["attacking_short_passing"] = skill
        row["short_passing"] = skill + rng.normal(0, 0.5, n)
        row["group"] = group
        rows.append(row)
    return pd.concat(rows, ignore_index=True)


def test_run_cells_marks_noise_limited_and_small_cells():
    table = _table()
    table.loc[table["group"] == "forward", "short_passing"] = np.nan
    ceilings = {("defender", "short_passing"): 0.9, ("midfielder", "short_passing"): 0.4}
    pairs = [("H2", "attacking_short_passing", "short_passing")]
    cells = analysis.run_cells(table, pairs, ceilings, n_boot=200, n_perm=199).set_index("group")
    assert cells.loc["defender", "status"] == "testable"
    assert cells.loc["defender", "rho"] > 0.7
    assert cells.loc["defender", "p"] == 1 / 200
    assert cells.loc["midfielder", "status"] == "noise-limited"
    assert np.isnan(cells.loc["midfielder", "p"])
    assert cells.loc["forward", "status"] == "not enough data"


def test_shuffle_keeps_values_within_group_and_breaks_link():
    table = _table()
    shuffled = analysis.shuffle_attributes(table, seed=1)
    for group in analysis.GROUP_ORDER:
        a = table.loc[table["group"] == group, "attacking_short_passing"]
        b = shuffled.loc[shuffled["group"] == group, "attacking_short_passing"]
        assert sorted(a) == sorted(b)
    assert shuffled["short_passing"].equals(table["short_passing"])
    r = np.corrcoef(shuffled["attacking_short_passing"], shuffled["short_passing"])[0, 1]
    assert abs(r) < 0.2


def test_player_table_joins_links_and_main_league():
    season = pd.DataFrame(
        {"group": ["defender", "forward", "midfielder"], "minutes": [1000, 950, 1200]},
        index=pd.Index([1, 2, 3], name="playerId"),
    )
    pm = pd.DataFrame(
        {
            "playerId": [1, 1, 2, 3],
            "matchId": [10, 11, 12, 13],
            "teamId": [100, 200, 300, 400],
            "minutes": [300, 700, 950, 1200],
            "league": ["Spain", "Italy", "France", "England"],
        }
    )
    links = pd.DataFrame(
        {"playerId": [1, 2, 3], "player_id": [11.0, 22.0, np.nan], "status": ["matched"] * 3}
    )
    ratings = pd.DataFrame({"player_id": [11, 22], **{a: [50, 60] for a in analysis.ATTRIBUTES}})
    table = analysis.player_table(season, pm, links, ratings)
    assert list(table.index) == [1, 2]
    assert table.loc[1, "league"] == "Italy"
    assert table.loc[1, "team"] == 200
    assert table.loc[2, "attacking_finishing"] == 60


def test_team_centring_removes_team_effect_and_drops_singletons():
    table = pd.DataFrame(
        {
            "group": ["defender"] * 5,
            "team": [1, 1, 2, 2, 3],
            "attacking_short_passing": [80.0, 70.0, 60.0, 50.0, 99.0],
            "short_passing": [0.10, 0.00, 0.50, 0.40, 0.9],
        }
    )
    c = analysis.team_centred(table, "attacking_short_passing", "short_passing", "defender")
    assert len(c) == 4
    assert list(c["attacking_short_passing"]) == [5.0, -5.0, 5.0, -5.0]
    assert c["short_passing"].round(6).tolist() == [0.05, -0.05, 0.05, -0.05]


def test_range_restriction_ratio_and_goalkeepers_excluded():
    snap = pd.DataFrame(
        {
            "player_positions": ["GK", "CB, RB", "ST", "CM"],
            **{a: [0.0, 40.0, 60.0, 50.0] for a in analysis.ATTRIBUTES},
        }
    )
    table = pd.DataFrame(
        {"group": ["defender"] * 2, **{a: [45.0, 55.0] for a in analysis.ATTRIBUTES}}
    )
    spread = analysis.range_restriction(table, snap).set_index(["attribute", "group"])
    row = spread.loc[("attacking_finishing", "defender")]
    assert row["sd_all_outfield"] == 10.0
    assert round(row["sd_ratio"], 4) == round(pd.Series([45.0, 55.0]).std() / 10.0, 4)
