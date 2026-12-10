import numpy as np
import pandas as pd
import pytest

from ratingcheck import analysis, explorer, explorer_html, season


def _sample_explorer_inputs():
    attrs = sorted({a for _, a, _ in analysis.HYPOTHESES})
    rows = []
    for i, group in enumerate(analysis.GROUP_ORDER):
        for j in range(12):
            pid = i * 20 + j + 1
            row = {
                "playerId": pid,
                "group": group,
                "league": "England",
                "minutes": 1000 + j * 100,
                "display_name": f"Player {pid}",
            }
            for k, a in enumerate(attrs):
                row[a] = 50 + j * 2 + k
            for k, m in enumerate(season.METRICS):
                row[m] = np.nan if (i == 0 and j == 0 and m == "crossing") else 0.1 * (j + 1) + 0.01 * k
                row[f"{m}_n"] = 5 if (i == 0 and j == 0 and m == "crossing") else 50
            rows.append(row)
    table = pd.DataFrame(rows).set_index("playerId")

    cell_rows = []
    for pid, attr, metric in analysis.HYPOTHESES:
        for group in analysis.GROUP_ORDER:
            cell_rows.append(
                {
                    "id": pid,
                    "attribute": attr,
                    "metric": metric,
                    "group": group,
                    "rho": 0.40,
                    "ceiling": 0.80,
                    "label": "supported",
                    "opposite_sign": False,
                }
            )
    return table, pd.DataFrame(cell_rows)


def test_player_profile_computes_within_group_percentiles():
    table, cells = _sample_explorer_inputs()
    prof = explorer.player_profile(table, cells, 1).set_index("id")
    assert len(prof) == len(analysis.HYPOTHESES)
    # Player 1 has the lowest attribute and metric scores in the defender group (size 12).
    assert round(prof.loc["H2", "attr_pct"], 2) == round(100.0 / 12.0, 2)
    assert round(prof.loc["H2", "metric_pct"], 2) == round(100.0 / 12.0, 2)
    # Missing metric (below opportunity threshold) stays NaN in metric_pct.
    assert np.isnan(prof.loc["H4", "metric_pct"])
    assert prof.loc["H4", "opportunities"] == 5


def test_player_profile_unknown_id_raises():
    table, cells = _sample_explorer_inputs()
    with pytest.raises(KeyError):
        explorer.player_profile(table, cells, 9999)


def test_decile_bins_splits_into_ten_balanced_groups():
    table, _ = _sample_explorer_inputs()
    bins = explorer.decile_bins(table, "attacking_short_passing", "short_passing", "defender", 10)
    assert len(bins) == 10
    assert int(bins["count"].sum()) == 12
    assert bins["x_mean"].is_monotonic_increasing


def test_plain_sentence_and_robustness_checks():
    row = pd.Series(
        {
            "id": "H9",
            "attribute": "attacking_heading_accuracy",
            "metric": "air_win",
            "group": "defender",
            "rho": 0.52,
            "launch_rho": 0.50,
            "team_centred_rho": 0.55,
            "min_1500_rho": 0.56,
            "min_600_rho": 0.51,
            "label": "supported",
            "opposite_sign": False,
        }
    )
    assert explorer.plain_sentence(row).startswith("Yes.")
    checks = explorer.robustness_checks(row, pd.Series([0.6, 0.5, 0.6, 0.4, 0.4]))
    assert len(checks) == 5
    assert all(c["status"] == "Holds" for c in checks)

    opp_row = row.copy()
    opp_row["rho"] = -0.31
    opp_row["label"] = "no evidence"
    opp_row["opposite_sign"] = True
    assert explorer.plain_sentence(opp_row).startswith("The opposite.")


def test_explorer_html_renders_records_and_players():
    table, _ = _sample_explorer_inputs()
    table["long_name"] = table["display_name"]
    table["overall"] = 85

    summary_rows = []
    lolo_rows = []
    for pid, attr, metric in analysis.HYPOTHESES:
        for grp in analysis.GROUP_ORDER:
            summary_rows.append(
                {
                    "id": pid,
                    "attribute": attr,
                    "metric": metric,
                    "group": grp,
                    "n": 120,
                    "rho": 0.4,
                    "ci_low": 0.25,
                    "ci_high": 0.55,
                    "ceiling": 0.8,
                    "rho_corrected": 0.5,
                    "p_holm": 0.003,
                    "label": "supported",
                    "opposite_sign": False,
                    "launch_rho": 0.35,
                    "launch_label": "supported",
                    "exact_dob_only_rho": 0.4,
                    "min_1500_rho": 0.42,
                    "min_600_rho": 0.38,
                    "team_centred_rho": 0.36,
                }
            )
            for lg in ("England", "France", "Germany", "Italy", "Spain"):
                lolo_rows.append({"id": pid, "group": grp, "league": lg, "rho": 0.35})

    records = explorer_html.build_rating_records(
        pd.DataFrame(summary_rows), pd.DataFrame(lolo_rows), table
    )
    players = explorer_html.build_player_records(table)
    html = explorer_html.render_explorer_html(records, players)
    assert len(records) == 33
    assert len(records[0]["bins"]) == 10
    assert len(players) == len(table)
    assert "__DATA_JSON__" not in html
    assert "__PLAYERS_JSON__" not in html
    assert "Do FIFA ratings match what players actually do?" in html

