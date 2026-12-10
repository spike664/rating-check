"""One table with every hypothesis cell: primary result, label and all checks beside it.

Reads the result files of run_analysis.py, run_sensitivity.py and run_replication.py and
writes results/results_table.csv. Labels come from the primary analysis only.
"""

from pathlib import Path

import pandas as pd

RESULTS = Path("results")
KEY = ["id", "group"]


def main() -> None:
    primary = pd.read_csv(RESULTS / "primary_cells.csv")
    cols = ["id", "attribute", "metric", "group", "n", "rho", "ci_low", "ci_high", "ceiling"]
    cols += ["rho_corrected", "p_holm", "label", "opposite_sign"]
    table = primary[cols]

    launch = pd.read_csv(RESULTS / "launch_cells.csv")[[*KEY, "rho", "label"]]
    table = table.merge(launch.add_prefix("launch_").rename(columns=_unprefix), on=KEY)

    sens = pd.read_csv(RESULTS / "sensitivity_cells.csv")
    wide = sens[sens["analysis"] != "primary"].pivot_table(
        index=KEY, columns="analysis", values="rho"
    )
    wide = wide.drop(columns="launch", errors="ignore").add_suffix("_rho").reset_index()
    table = table.merge(wide, on=KEY, how="left")

    reg = pd.read_csv(RESULTS / "primary_regression.csv")[[*KEY, "beta", "beta_low", "beta_high"]]
    table = table.merge(reg, on=KEY, how="left")

    lolo = pd.read_csv(RESULTS / "lolo_summary.csv")[[*KEY, "leagues_positive", "replicated"]]
    table = table.merge(lolo, on=KEY, how="left")

    table.to_csv(RESULTS / "results_table.csv", index=False, float_format="%.4f")
    show = ["id", "group", "n", "rho", "ceiling", "label", "launch_label", "team_centred_rho"]
    show += ["leagues_positive", "replicated"]
    print(table[show].round(3).to_string(index=False))
    print()
    print(table["label"].value_counts().to_string())


def _unprefix(name: str) -> str:
    return name.removeprefix("launch_") if name in ("launch_id", "launch_group") else name


if __name__ == "__main__":
    main()
