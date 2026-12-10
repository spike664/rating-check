import pandas as pd
import pytest

from ratingcheck import events as ev
from ratingcheck import metrics


def _ev(player, event_id, sub, tags=(), match=1):
    return {
        "playerId": player,
        "matchId": match,
        "eventId": event_id,
        "subEventId": sub,
        "tag_ids": list(tags),
    }


def test_duel_counts_ignore_neutral_and_loose_ball():
    events = pd.DataFrame(
        [
            _ev(7, ev.DUEL, ev.AIR_DUEL, [ev.WON]),
            _ev(7, ev.DUEL, ev.AIR_DUEL, [ev.LOST]),
            _ev(7, ev.DUEL, ev.AIR_DUEL, [ev.NEUTRAL]),
            _ev(7, ev.DUEL, ev.GROUND_DEFENDING_DUEL, [ev.WON, ev.SLIDING_TACKLE]),
            _ev(7, ev.DUEL, ev.GROUND_LOOSE_BALL_DUEL, [ev.WON]),
        ]
    )
    row = metrics.duel_counts(events).iloc[0]
    assert (row.air_won, row.air_lost, row.gdef_won, row.gdef_lost) == (1, 1, 1, 0)
    assert "loose" not in " ".join(metrics.duel_counts(events).columns)


def test_foul_counts_only_aggression_types():
    events = pd.DataFrame(
        [
            _ev(7, ev.FOUL, ev.FOUL_PLAIN),
            _ev(7, ev.FOUL, ev.VIOLENT_FOUL),
            _ev(7, ev.FOUL, ev.HAND_FOUL),
            _ev(7, ev.FOUL, ev.SIMULATION),
            _ev(7, ev.FOUL, ev.PROTEST),
        ]
    )
    assert metrics.foul_counts(events).iloc[0].fouls == 2


def test_pass_categories():
    p = pd.DataFrame(
        {
            "subEventId": [ev.SIMPLE_PASS, ev.HIGH_PASS, ev.CROSS, ev.HEAD_PASS, ev.CROSS],
            "length": [12.0, 35.0, 30.0, 10.0, float("nan")],
        }
    )
    cats = metrics.pass_category(p)
    assert cats.isna().tolist() == [False, False, False, True, False]
    assert cats.dropna().tolist() == ["short", "long", "cross", "cross"]


def test_player_match_table_fills_zero_and_drops_unused():
    minutes = pd.DataFrame(
        {"playerId": [7, 8, 9], "matchId": [1, 1, 1], "teamId": [1, 1, 1], "minutes": [90, 30, 0]}
    )
    events = pd.DataFrame([_ev(7, ev.FOUL, ev.FOUL_PLAIN), _ev(0, ev.DUEL, ev.AIR_DUEL, [ev.WON])])
    shots = pd.DataFrame({"playerId": [7], "matchId": [1], "goal": [1], "xg": [0.3]})
    passes = pd.DataFrame(
        {
            "playerId": [8, 8],
            "matchId": [1, 1],
            "subEventId": [ev.SIMPLE_PASS, ev.SIMPLE_PASS],
            "length": [10.0, 12.0],
            "completed": [1, 0],
            "xp": [0.9, 0.8],
        }
    )
    t = metrics.player_match_table(minutes, events, shots, passes).set_index("playerId")
    assert list(t.index) == [7, 8]  # player 9 had no minutes
    assert t.loc[7, "fouls"] == 1 and t.loc[8, "fouls"] == 0
    assert t.loc[7, "np_xg"] == pytest.approx(0.3)
    assert t.loc[8, "short_passes"] == 2 and t.loc[8, "short_completed"] == 1
    assert t.loc[8, "short_xp"] == pytest.approx(1.7)
