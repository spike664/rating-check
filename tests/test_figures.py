import numpy as np
import pandas as pd

from ratingcheck import analysis, figures


def _synthetic_table(n_per_group: int = 40) -> pd.DataFrame:
    rng = np.random.default_rng(1)
    rows = []
    for group in analysis.GROUP_ORDER:
        df = pd.DataFrame(
            {
                "group": group,
                "attacking_finishing": rng.integers(30, 90, size=n_per_group),
                "finishing": rng.normal(0.0, 0.05, size=n_per_group),
            }
        )
        rows.append(df)
    return pd.concat(rows, ignore_index=True)


def _synthetic_cells() -> pd.DataFrame:
    rows = []
    for pid, attr, metric in analysis.HYPOTHESES:
        for group in analysis.GROUP_ORDER:
            rows.append(
                {
                    "id": pid,
                    "attribute": attr,
                    "metric": metric,
                    "group": group,
                    "n": 150,
                    "rho": 0.35,
                    "ci_low": 0.20,
                    "ci_high": 0.48,
                    "ceiling": 0.80,
                    "rho_corrected": 0.4375,
                    "p_holm": 0.0027,
                    "label": "supported",
                    "opposite_sign": False,
                }
            )
    return pd.DataFrame(rows)


def test_plot_pair_writes_png(tmp_path):
    table = _synthetic_table()
    cells = _synthetic_cells()
    out = figures.plot_pair(
        table, cells, "H1", "attacking_finishing", "finishing", tmp_path / "h1.png"
    )
    assert out.exists()
    assert out.stat().st_size > 1000


def test_plot_summary_writes_png(tmp_path):
    cells = _synthetic_cells()
    cells.loc[0, "label"] = "no evidence"
    cells.loc[0, "rho"] = -0.2
    cells.loc[0, "ci_high"] = -0.05
    cells.loc[0, "opposite_sign"] = True
    out = figures.plot_summary(cells, tmp_path / "summary.png")
    assert out.exists()
    assert out.stat().st_size > 1000


def test_plot_calibration_writes_png(tmp_path):
    xg = pd.DataFrame({"mean_xg": [0.05, 0.20], "goal_rate": [0.04, 0.21]})
    xp = pd.DataFrame({"mean_xp": [0.40, 0.90], "completion": [0.39, 0.91]})
    out = figures.plot_calibration(xg, xp, tmp_path / "cal.png")
    assert out.exists()
    assert out.stat().st_size > 1000


def test_plot_checks_and_offset_write_pngs(tmp_path):
    controls = pd.DataFrame(
        [
            {
                "id": "N1",
                "attribute": "skill_fk_accuracy",
                "metric": "gdef_win",
                "group": "defender",
                "rho": -0.20,
                "ci_low": -0.30,
                "ci_high": -0.10,
                "clean": False,
            },
            {
                "id": "N3",
                "attribute": "skill_curve",
                "metric": "fouls_p90",
                "group": "defender",
                "rho": 0.04,
                "ci_low": -0.05,
                "ci_high": 0.13,
                "clean": True,
            },
        ]
    )
    variants = ["primary", "launch", "min_600", "min_1500", "exact_dob_only", "team_centred"]
    sens_rows = []
    lolo_rows = []
    for pid, _, _ in analysis.HYPOTHESES:
        for group in analysis.GROUP_ORDER:
            lolo_rows.append({"id": pid, "group": group, "leagues_positive": 5})
            for var in variants:
                sens_rows.append({"analysis": var, "id": pid, "group": group, "rho": 0.25})

    out_checks = figures.plot_checks(
        controls, pd.DataFrame(sens_rows), pd.DataFrame(lolo_rows), tmp_path / "checks.png"
    )
    assert out_checks.exists()

    offsets = pd.DataFrame(
        [
            {
                "id": "H2",
                "group": "midfielder",
                "label": "supported",
                "league": lg,
                "offset": 1.0,
                "ci_low": -0.5,
                "ci_high": 2.5,
            }
            for lg in ("France", "Germany", "Italy", "Spain")
        ]
    )
    out_offset = figures.plot_league_offset(offsets, tmp_path / "offset.png")
    assert out_offset.exists()
