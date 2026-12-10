"""Plot helpers for the primary results, attribute-metric pairs, checks and calibration.

Every figure uses fixed styling and deterministic jitter so reruns produce identical layouts.
"""

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from ratingcheck import analysis

ATTRIBUTE_LABELS = {
    "attacking_finishing": "Finishing",
    "attacking_short_passing": "Short Passing",
    "skill_long_passing": "Long Passing",
    "attacking_crossing": "Crossing",
    "skill_dribbling": "Dribbling",
    "skill_ball_control": "Ball Control",
    "defending_standing_tackle": "Standing Tackle",
    "defending_sliding_tackle": "Sliding Tackle",
    "attacking_heading_accuracy": "Heading Accuracy",
    "power_jumping": "Jumping",
    "mentality_aggression": "Aggression",
    "skill_fk_accuracy": "Free Kick Accuracy",
    "mentality_penalties": "Penalties",
    "skill_curve": "Curve",
}

METRIC_LABELS = {
    "finishing": "Goals - xG per shot",
    "short_passing": "Completed - xP per short pass",
    "long_passing": "Completed - xP per long pass",
    "crossing": "Completed - xP per cross",
    "gatt_win": "Ground attacking duel win rate",
    "gdef_win": "Ground defending duel win rate",
    "air_win": "Air duel win rate",
    "fouls_p90": "Fouls per 90 minutes",
}

MIN_OPP_NOTES = {
    "finishing": "min 10 shots",
    "short_passing": "min 100 short passes",
    "long_passing": "min 30 long passes",
    "crossing": "min 20 crosses",
    "gatt_win": "min 20 duels",
    "gdef_win": "min 20 duels",
    "air_win": "min 20 duels",
    "fouls_p90": "all 900+ min players",
}

RELATIVE_METRICS = {"finishing", "short_passing", "long_passing", "crossing"}

LABEL_STYLE = {
    "supported": {"color": "#0072B2", "marker": "o", "fill": "#0072B2"},
    "weak": {"color": "#E69F00", "marker": "s", "fill": "#E69F00"},
    "no evidence": {"color": "#5C6770", "marker": "o", "fill": "#5C6770"},
    "opposite sign": {"color": "#D55E00", "marker": "D", "fill": "#D55E00"},
    "noise-limited": {"color": "#8C969E", "marker": "o", "fill": "white"},
    "not enough data": {"color": "#B0B7BD", "marker": "x", "fill": "white"},
}

LEAGUE_COLORS = {
    "France": "#0072B2",
    "Germany": "#E69F00",
    "Italy": "#009E73",
    "Spain": "#D55E00",
}

GROUP_TITLES = {"defender": "Defenders", "midfielder": "Midfielders", "forward": "Forwards"}


def _apply_rc() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#CCCCCC",
            "axes.linewidth": 0.8,
            "axes.grid": True,
            "grid.color": "#EEEEEE",
            "grid.linewidth": 0.7,
            "font.size": 9.5,
            "axes.titlesize": 10.5,
            "axes.labelsize": 9.5,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "savefig.facecolor": "white",
        }
    )


def _save(fig: plt.Figure, path: Path, dpi: int = 180) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=dpi, bbox_inches="tight", metadata={"Software": "ratingcheck"})
    plt.close(fig)
    return path


def _display_label(row: pd.Series) -> str:
    if bool(row.get("opposite_sign", False)):
        return "opposite sign"
    return str(row["label"])


def _binned_summary(x: np.ndarray, y: np.ndarray, max_bins: int = 7) -> pd.DataFrame:
    """Quantile bins of x with median and IQR of y (for readable trend overlays)."""
    n_bins = min(max_bins, max(3, len(x) // 35))
    df = pd.DataFrame({"x": x, "y": y})
    df["bin"] = pd.qcut(df["x"], q=n_bins, labels=False, duplicates="drop")
    grouped = df.groupby("bin", observed=True)
    return pd.DataFrame(
        {
            "x_med": grouped["x"].median(),
            "y_med": grouped["y"].median(),
            "y_q25": grouped["y"].quantile(0.25),
            "y_q75": grouped["y"].quantile(0.75),
        }
    )


def _cell_annotation(row: pd.Series) -> str:
    label = _display_label(row)
    parts = [
        f"n = {int(row['n'])}",
        f"rho = {row['rho']:+.2f} [{row['ci_low']:+.2f}, {row['ci_high']:+.2f}]",
        f"ceiling = {row['ceiling']:.2f}" if pd.notna(row["ceiling"]) else "ceiling = n/a",
    ]
    if pd.notna(row.get("rho_corrected")):
        parts.append(f"rho_corr = {row['rho_corrected']:+.2f}")
    if pd.notna(row.get("p_holm")):
        parts.append(f"p_holm = {row['p_holm']:.4f}")
    parts.append(f"label: {label}")
    return "\n".join(parts)


def plot_pair(
    table: pd.DataFrame,
    cells: pd.DataFrame,
    pair_id: str,
    attribute: str,
    metric: str,
    out_path: Path,
    seed: int = analysis.SEED,
) -> Path:
    """Three-panel scatter + binned median figure for one hypothesis across position groups."""
    _apply_rc()
    rng = np.random.default_rng(seed)
    pair_cells = cells[cells["id"] == pair_id].set_index("group")

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), sharey=True)
    attr_name = ATTRIBUTE_LABELS.get(attribute, attribute)
    metric_name = METRIC_LABELS.get(metric, metric)
    opp_note = MIN_OPP_NOTES.get(metric, "")

    # Common y-limits with headroom for the stats box at top.
    all_y = table[metric].dropna().to_numpy(float)
    if len(all_y) > 0:
        lo, hi = np.percentile(all_y, [1, 99])
        span = max(hi - lo, 1e-4)
        y_min = min(all_y.min(), lo - 0.10 * span)
        y_max = max(all_y.max(), hi + 0.12 * span) + 0.34 * span
    else:
        y_min, y_max = -0.1, 1.1

    for ax, group in zip(axes, analysis.GROUP_ORDER):
        sub = table[table["group"] == group][[attribute, metric]].dropna()
        x = sub[attribute].to_numpy(float)
        y = sub[metric].to_numpy(float)
        row = pair_cells.loc[group]
        dlabel = _display_label(row)
        style = LABEL_STYLE.get(dlabel, LABEL_STYLE["no evidence"])

        if metric in RELATIVE_METRICS:
            ax.axhline(0.0, color="#999999", linestyle="--", linewidth=0.9, zorder=1)

        if len(x) >= 3:
            jitter = rng.uniform(-0.3, 0.3, size=len(x))
            ax.scatter(
                x + jitter,
                y,
                s=16,
                alpha=0.28,
                color=style["color"],
                edgecolors="none",
                zorder=2,
            )
            if len(x) >= 20:
                b = _binned_summary(x, y)
                ax.errorbar(
                    b["x_med"],
                    b["y_med"],
                    yerr=[b["y_med"] - b["y_q25"], b["y_q75"] - b["y_med"]],
                    fmt="o-",
                    color="#1B2631",
                    ecolor="#1B2631",
                    elinewidth=1.0,
                    capsize=2.5,
                    markersize=4.5,
                    linewidth=1.5,
                    zorder=4,
                    label="Binned median & IQR",
                )

        ax.set_ylim(y_min, y_max)
        ax.set_title(f"{GROUP_TITLES[group]}", fontweight="bold", pad=6)
        ax.set_xlabel(f"{attr_name} (FIFA 18)")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.text(
            0.03,
            0.97,
            _cell_annotation(row),
            transform=ax.transAxes,
            va="top",
            ha="left",
            fontsize=8.0,
            bbox={
                "boxstyle": "round,pad=0.35",
                "facecolor": "white",
                "edgecolor": style["color"],
                "linewidth": 1.1,
                "alpha": 0.92,
            },
            zorder=5,
        )

    axes[0].set_ylabel(metric_name)
    title = f"{pair_id}: {attr_name} vs {metric_name}"
    if opp_note:
        title += f" ({opp_note})"
    fig.suptitle(title, fontsize=12, fontweight="bold", y=1.02)
    fig.tight_layout()
    return _save(fig, out_path)


def plot_summary(cells: pd.DataFrame, out_path: Path) -> Path:
    """Forest plot of all 33 primary cells with 95% CIs, noise ceilings and outcome labels."""
    _apply_rc()
    ordered = []
    for pair_id, _, _ in analysis.HYPOTHESES:
        for group in analysis.GROUP_ORDER:
            row = cells[(cells["id"] == pair_id) & (cells["group"] == group)]
            if not row.empty:
                ordered.append(row.iloc[0])
    df = pd.DataFrame(ordered).reset_index(drop=True)

    # Reverse order so H1 defender appears at the top.
    n_rows = len(df)
    y_positions = []
    y = 0.0
    for i in range(n_rows):
        y_positions.append(y)
        y += 1.0 if (i % 3) != 2 else 1.75
    max_y = y_positions[-1]
    ys = np.array([max_y - pos for pos in y_positions])

    fig, ax = plt.subplots(figsize=(11.8, 12.2))

    # Alternating background bands per hypothesis.
    for h_idx in range(len(analysis.HYPOTHESES)):
        idx0 = h_idx * 3
        y_top = ys[idx0] + 0.48
        y_bot = ys[idx0 + 2] - 0.48
        if h_idx % 2 == 1:
            ax.axhspan(y_bot, y_top, color="#F7F9FB", zorder=0)

    ax.axvline(0.0, color="#666666", linestyle="-", linewidth=1.0, zorder=1)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color="#E6E6E6", linewidth=0.7, zorder=0)

    group_short = {"defender": "DF", "midfielder": "MD", "forward": "FW"}
    y_labels = []
    for i, row in df.iterrows():
        yi = ys[i]
        dlabel = _display_label(row)
        style = LABEL_STYLE.get(dlabel, LABEL_STYLE["no evidence"])
        rho = float(row["rho"])
        lo, hi = float(row["ci_low"]), float(row["ci_high"])
        ceil = float(row["ceiling"]) if pd.notna(row["ceiling"]) else np.nan

        ax.plot([lo, hi], [yi, yi], color=style["color"], linewidth=2.0, zorder=3)
        ax.scatter(
            [rho],
            [yi],
            s=42,
            marker=style["marker"],
            facecolor=style["fill"],
            edgecolor=style["color"],
            linewidth=1.5,
            zorder=4,
        )
        if np.isfinite(ceil):
            ax.plot(
                [ceil, ceil],
                [yi - 0.28, yi + 0.28],
                color="#2C3E50",
                linewidth=1.6,
                alpha=0.75,
                zorder=3,
            )

        attr_short = ATTRIBUTE_LABELS.get(row["attribute"], row["attribute"])
        prefix = f"{row['id']} {attr_short}" if (i % 3 == 1) else ""
        left_tag = f"{prefix}   [{group_short[row['group']]}]" if prefix else f"[{group_short[row['group']]}]"
        y_labels.append(left_tag)

        ceil_txt = f"{ceil:.2f}" if np.isfinite(ceil) else "n/a"
        right_txt = f"n={int(row['n']):3d}   rho={rho:+.2f}   c={ceil_txt}   {dlabel}"
        ax.text(1.03, yi, right_txt, va="center", ha="left", fontsize=8.3, family="monospace")

    ax.set_yticks(ys)
    ax.set_yticklabels(y_labels, fontsize=8.8)
    ax.set_xlim(-0.50, 1.00)
    ax.set_ylim(ys[-1] - 0.7, ys[0] + 0.7)
    ax.set_xlabel("Spearman correlation (rho) with 95% bootstrap interval; vertical tick = noise ceiling")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    legend_handles = [
        Line2D([0], [0], marker="o", color="#0072B2", lw=2, markersize=6.5, label="Supported"),
        Line2D([0], [0], marker="s", color="#E69F00", lw=2, markersize=6.5, label="Weak"),
        Line2D([0], [0], marker="o", color="#5C6770", lw=2, markersize=6.5, label="No evidence"),
        Line2D([0], [0], marker="D", color="#D55E00", lw=2, markersize=6.5, label="Opposite sign"),
        Line2D(
            [0],
            [0],
            marker="o",
            color="#8C969E",
            markerfacecolor="white",
            lw=2,
            markersize=6.5,
            label="Noise-limited (ceiling < 0.50)",
        ),
        Line2D([0], [0], marker="|", color="#2C3E50", lw=0, markersize=10, markeredgewidth=1.6, label="Noise ceiling"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.68, 1.045),
        ncol=3,
        frameon=False,
        fontsize=8.5,
    )
    fig.suptitle(
        "FIFA 18 attributes vs 2017/18 match metrics across 33 hypothesis cells",
        fontsize=12.5,
        fontweight="bold",
        y=0.985,
    )
    fig.subplots_adjust(left=0.25, right=0.69, top=0.92, bottom=0.05)
    return _save(fig, out_path)


def plot_calibration(xg_cal: pd.DataFrame, xp_cal: pd.DataFrame, out_path: Path) -> Path:
    """Two-panel reliability diagram for the out-of-fold xG and xP models."""
    _apply_rc()
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4))

    ax = axes[0]
    ax.plot([0, 0.45], [0, 0.45], "--", color="#888888", linewidth=1.0, label="Perfect calibration")
    ax.plot(xg_cal["mean_xg"], xg_cal["goal_rate"], "o-", color="#0072B2", linewidth=1.8, markersize=6)
    ax.set_title("Shot model (xG) — 10 decile bins", fontweight="bold")
    ax.set_xlabel("Mean predicted xG")
    ax.set_ylabel("Observed goal rate")
    ax.set_xlim(0, 0.42)
    ax.set_ylim(0, 0.42)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False, loc="upper left")

    ax = axes[1]
    ax.plot([0.2, 1.0], [0.2, 1.0], "--", color="#888888", linewidth=1.0, label="Perfect calibration")
    ax.plot(xp_cal["mean_xp"], xp_cal["completion"], "o-", color="#009E73", linewidth=1.8, markersize=6)
    ax.set_title("Expected pass model (xP) — 10 decile bins", fontweight="bold")
    ax.set_xlabel("Mean predicted xP")
    ax.set_ylabel("Observed completion rate")
    ax.set_xlim(0.22, 1.02)
    ax.set_ylim(0.22, 1.02)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False, loc="upper left")

    fig.suptitle("Out-of-fold calibration of the difficulty models", fontsize=12, fontweight="bold", y=1.02)
    fig.tight_layout()
    return _save(fig, out_path)


def plot_checks(
    controls: pd.DataFrame,
    sensitivity: pd.DataFrame,
    lolo_summary: pd.DataFrame,
    out_path: Path,
) -> Path:
    """Negative controls (left) and sensitivity variants across all 33 cells (right)."""
    _apply_rc()
    fig = plt.figure(figsize=(15.0, 10.6))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.05, 1.85], wspace=0.58)

    # Panel A: Negative controls
    ax1 = fig.add_subplot(gs[0, 0])
    ctrl = controls.copy().reset_index(drop=True)
    ys = np.arange(len(ctrl))[::-1]
    ax1.axvline(0.0, color="#666666", linewidth=1.0)
    labels = []
    for i, row in ctrl.iterrows():
        yi = ys[i]
        clean = bool(row["clean"])
        color = "#009E73" if clean else "#D55E00"
        ax1.plot([row["ci_low"], row["ci_high"]], [yi, yi], color=color, linewidth=2.0)
        ax1.scatter([row["rho"]], [yi], color=color, s=42, zorder=4)
        attr_name = ATTRIBUTE_LABELS.get(row["attribute"], row["attribute"])
        met_name = METRIC_LABELS.get(row["metric"], row["metric"])
        labels.append(f"{row['id']} ({row['group'][:3].upper()})\n{attr_name} vs\n{met_name}")
        status_txt = "clean" if clean else "not clean"
        ax1.text(0.18, yi, f"{row['rho']:+.2f} ({status_txt})", va="center", fontsize=8.0, color=color)

    ax1.set_yticks(ys)
    ax1.set_yticklabels(labels, fontsize=8.0)
    ax1.set_xlim(-0.55, 0.52)
    ax1.set_ylim(-0.6, len(ctrl) - 0.4)
    ax1.set_xlabel("Spearman rho (95% CI)")
    ax1.set_title("A. Negative controls (N1-N3)", fontweight="bold", pad=12)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(
        handles=[
            Patch(facecolor="#009E73", label="Clean (95% CI includes 0)"),
            Patch(facecolor="#D55E00", label="Not clean (confounding)"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.5, -0.07),
        ncol=1,
        frameon=False,
        fontsize=8.3,
    )

    # Panel B: Sensitivity heatmap + LOLO positive count
    ax2 = fig.add_subplot(gs[0, 1])
    variants = ["primary", "launch", "min_600", "min_1500", "exact_dob_only", "team_centred"]
    col_names = ["Primary", "Launch", "600+ min", "1500+ min", "Exact DOB", "Team-centred"]

    wide = sensitivity.pivot_table(index=["id", "group"], columns="analysis", values="rho")
    lolo_idx = lolo_summary.set_index(["id", "group"])

    order_idx = []
    row_labels = []
    g_short = {"defender": "DF", "midfielder": "MD", "forward": "FW"}
    for pair_id, _, _ in analysis.HYPOTHESES:
        for group in analysis.GROUP_ORDER:
            order_idx.append((pair_id, group))
            pos = int(lolo_idx.loc[(pair_id, group), "leagues_positive"])
            row_labels.append(f"{pair_id} {g_short[group]}  (LOLO {pos}/5)")

    mat = wide.reindex(order_idx)[variants].to_numpy(float)
    im = ax2.imshow(mat, cmap="RdBu_r", vmin=-0.6, vmax=0.6, aspect="auto")
    for r in range(mat.shape[0]):
        for c in range(mat.shape[1]):
            val = mat[r, c]
            txt_color = "white" if abs(val) > 0.36 else "#1A1A1A"
            ax2.text(c, r, f"{val:+.2f}", ha="center", va="center", fontsize=7.5, color=txt_color)

    for split in range(3, len(order_idx), 3):
        ax2.axhline(split - 0.5, color="white", linewidth=1.8)

    ax2.set_xticks(np.arange(len(col_names)))
    ax2.set_xticklabels(col_names, rotation=20, ha="right", fontsize=8.8)
    ax2.set_yticks(np.arange(len(row_labels)))
    ax2.set_yticklabels(row_labels, fontsize=8.0, family="monospace")
    ax2.set_title("B. Sensitivity across definitions (Spearman rho)", fontweight="bold", pad=12)
    cbar = fig.colorbar(im, ax=ax2, fraction=0.03, pad=0.03)
    cbar.set_label("Spearman rho", fontsize=8.5)

    fig.suptitle(
        "Confounding check (negative controls) and sensitivity across sample rules",
        fontsize=12.5,
        fontweight="bold",
        y=0.965,
    )
    return _save(fig, out_path)


def plot_league_offset(offsets: pd.DataFrame, out_path: Path) -> Path:
    """Exploratory league offsets (rating points vs England) for supported cells."""
    _apply_rc()
    sup = offsets[offsets["label"] == "supported"].copy()
    cells = list(dict.fromkeys(zip(sup["id"], sup["group"])))
    ys = np.arange(len(cells))[::-1]
    leagues = ["France", "Germany", "Italy", "Spain"]
    shifts = np.linspace(-0.24, 0.24, len(leagues))

    fig, ax = plt.subplots(figsize=(10.4, 8.4))
    ax.axvline(0.0, color="#666666", linestyle="--", linewidth=1.0)

    for idx, (pair_id, group) in enumerate(cells):
        yi = ys[idx]
        if idx % 2 == 1:
            ax.axhspan(yi - 0.48, yi + 0.48, color="#F7F9FB", zorder=0)
        sub = sup[(sup["id"] == pair_id) & (sup["group"] == group)].set_index("league")
        for league, dy in zip(leagues, shifts):
            row = sub.loc[league]
            color = LEAGUE_COLORS[league]
            ax.plot([row["ci_low"], row["ci_high"]], [yi + dy, yi + dy], color=color, lw=1.4)
            ax.scatter([row["offset"]], [yi + dy], color=color, s=28, zorder=4)

    attr_map = {pid: ATTRIBUTE_LABELS.get(attr, attr) for pid, attr, _ in analysis.HYPOTHESES}
    ylabels = [f"{pid} {attr_map[pid]} ({grp[:3].upper()})" for pid, grp in cells]
    ax.set_yticks(ys)
    ax.set_yticklabels(ylabels, fontsize=8.8)
    ax.set_ylim(-0.7, len(cells) - 0.3)
    ax.set_xlabel("Rating points relative to England at the same metric value (95% bootstrap CI)")
    ax.set_title(
        "Exploratory league offset for supported cells (confounded with real player & league quality)",
        fontsize=10.8,
        fontweight="bold",
        pad=26,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(
        handles=[
            Line2D([0], [0], marker="o", color=LEAGUE_COLORS[lg], lw=1.6, markersize=6, label=lg)
            for lg in leagues
        ],
        loc="upper center",
        bbox_to_anchor=(0.5, 1.045),
        ncol=4,
        frameon=False,
    )
    fig.tight_layout()
    return _save(fig, out_path)
