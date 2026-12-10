"""Expected pass completion (xP) model built from Wyscout open-play passes.

Every pass gets the probability that an average player completes a pass like it, from its
start and end location, length, direction and type. A player's passing over expected is
completed passes minus the sum of xP.

Wyscout records the end of some unsuccessful passes, mostly blocked or overhit crosses, at
the placeholder corners (0, 0) or (100, 100). Those end coordinates are set to missing and
the model handles them as a separate case instead of treating them as real locations.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import GroupKFold

from ratingcheck import events as ev

PITCH_LENGTH, PITCH_WIDTH = 105.0, 68.0
PASS_TYPES = [
    ev.CROSS,
    ev.HAND_PASS,
    ev.HEAD_PASS,
    ev.HIGH_PASS,
    ev.LAUNCH,
    ev.SIMPLE_PASS,
    ev.SMART_PASS,
]
FEATURES = ["x_start", "y_start", "x_end", "y_end", "length", "forward", "angle", "pass_type"]


def passes_table(events: pd.DataFrame) -> pd.DataFrame:
    """Open-play passes in metres, with type, outcome and an unknown-end flag."""
    p = events[events["eventId"] == ev.PASS].copy()
    corner = ((p["x_end"] == 0) & (p["y_end"] == 0)) | ((p["x_end"] == 100) & (p["y_end"] == 100))
    p["end_unknown"] = corner.astype(int)
    p["x_start"] = p["x_start"] / 100 * PITCH_LENGTH
    p["y_start"] = p["y_start"] / 100 * PITCH_WIDTH
    p["x_end"] = (p["x_end"] / 100 * PITCH_LENGTH).where(~corner)
    p["y_end"] = (p["y_end"] / 100 * PITCH_WIDTH).where(~corner)
    dx = p["x_end"] - p["x_start"]
    dy = p["y_end"] - p["y_start"]
    p["length"] = np.hypot(dx, dy)
    p["forward"] = dx
    p["angle"] = np.arctan2(dy.abs(), dx)  # 0 = straight forward, pi = straight back
    p["pass_type"] = p["subEventId"].map({t: i for i, t in enumerate(PASS_TYPES)})
    p["completed"] = p["tag_ids"].map(lambda t: ev.ACCURATE in t).astype(int)
    keep = [
        "id",
        "matchId",
        "teamId",
        "playerId",
        "area",
        "subEventId",
        "end_unknown",
        *FEATURES,
        "completed",
    ]
    return p[keep].reset_index(drop=True)


def new_model() -> HistGradientBoostingClassifier:
    # Fixed settings and no early stopping, so the fit is deterministic.
    return HistGradientBoostingClassifier(
        max_iter=300,
        learning_rate=0.1,
        max_leaf_nodes=31,
        categorical_features=[FEATURES.index("pass_type")],
        early_stopping=False,
        random_state=0,
    )


def out_of_fold_xp(passes: pd.DataFrame, n_splits: int = 5) -> pd.Series:
    """xP for every pass from a model that never saw that pass's match (grouped K-fold)."""
    pred = pd.Series(np.nan, index=passes.index)
    for train, test in GroupKFold(n_splits=n_splits).split(passes, groups=passes["matchId"]):
        model = new_model().fit(passes.iloc[train][FEATURES], passes.iloc[train]["completed"])
        pred.iloc[test] = model.predict_proba(passes.iloc[test][FEATURES])[:, 1]
    return pred


def calibration_table(completed: pd.Series, xp: pd.Series, bins: int = 10) -> pd.DataFrame:
    df = pd.DataFrame({"completed": completed.values, "xp": xp.values})
    df["bin"] = pd.qcut(df["xp"], bins, labels=False, duplicates="drop")
    return df.groupby("bin").agg(
        passes=("completed", "size"), mean_xp=("xp", "mean"), completion=("completed", "mean")
    )


def summary(completed: pd.Series, xp: pd.Series) -> dict:
    return {
        "passes": int(len(completed)),
        "completed": int(completed.sum()),
        "xp_total": float(xp.sum()),
        "brier": float(brier_score_loss(completed, xp)),
        "log_loss": float(log_loss(completed, xp)),
        "auc": float(roc_auc_score(completed, xp)),
    }
