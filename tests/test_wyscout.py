import json

import pytest

from ratingcheck import wyscout


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


EVENT = {
    "id": 1,
    "matchId": 10,
    "teamId": 100,
    "playerId": 7,
    "eventId": 8,
    "eventName": "Pass",
    "subEventId": 85,
    "subEventName": "Simple pass",
    "matchPeriod": "1H",
    "eventSec": 2.5,
    "positions": [{"x": 49, "y": 50}, {"x": 31, "y": 78}],
    "tags": [{"id": 1801}],
}

MATCH = {
    "wyId": 10,
    "competitionId": 364,
    "seasonId": 181150,
    "dateutc": "2018-05-13 14:00:00",
    "duration": "Regular",
    "teamsData": {
        "100": {
            "formation": {
                "lineup": [{"playerId": 7}, {"playerId": 8}],
                "bench": [{"playerId": 9}],
                "substitutions": [{"playerIn": 9, "playerOut": 8, "minute": 61}],
            }
        },
    },
}


def test_load_events_splits_positions_and_tags(tmp_path):
    _write(tmp_path / "events" / "events_Test.json", [EVENT])
    df = wyscout.load_events(tmp_path, "Test")
    row = df.iloc[0]
    assert (row.x_start, row.y_start, row.x_end, row.y_end) == (49, 50, 31, 78)
    assert row.tag_ids == [1801]
    assert row.area == "Test"


def test_load_events_handles_single_position(tmp_path):
    one = dict(EVENT, positions=[{"x": 10, "y": 20}])
    _write(tmp_path / "events" / "events_Test.json", [one])
    row = wyscout.load_events(tmp_path, "Test").iloc[0]
    assert row.x_start == 10
    assert row.x_end is None


def test_missing_field_raises(tmp_path):
    bad = {k: v for k, v in EVENT.items() if k != "playerId"}
    _write(tmp_path / "events" / "events_Test.json", [bad])
    with pytest.raises(ValueError, match="playerId"):
        wyscout.load_events(tmp_path, "Test")


def test_load_lineups_marks_substitutions(tmp_path):
    _write(tmp_path / "matches" / "matches_Test.json", [MATCH])
    df = wyscout.load_lineups(tmp_path, "Test").set_index("playerId")
    assert df.loc[7, "starter"] and df.loc[8, "starter"]
    assert not df.loc[9, "starter"]
    assert df.loc[8, "sub_out_minute"] == 61
    assert df.loc[9, "sub_in_minute"] == 61


def test_load_matches_one_row_per_match(tmp_path):
    _write(tmp_path / "matches" / "matches_Test.json", [MATCH])
    df = wyscout.load_matches(tmp_path, "Test")
    assert len(df) == 1
    assert df.iloc[0].competitionId == 364


def test_minutes_played(tmp_path):
    _write(tmp_path / "matches" / "matches_Test.json", [MATCH])
    lineups = wyscout.load_lineups(tmp_path, "Test")
    mins = dict(zip(lineups["playerId"], wyscout.minutes_played(lineups)))
    assert mins == {7: 90, 8: 61, 9: 29}


def test_minutes_played_red_card(tmp_path):
    match = json.loads(json.dumps(MATCH))
    team = match["teamsData"]["100"]["formation"]
    team["lineup"][0]["redCards"] = "40"  # player 7 sent off
    team["bench"][0]["redCards"] = "88"  # substitute 9 sent off after coming on at 61
    _write(tmp_path / "matches" / "matches_Test.json", [match])
    lineups = wyscout.load_lineups(tmp_path, "Test")
    mins = dict(zip(lineups["playerId"], wyscout.minutes_played(lineups)))
    assert mins == {7: 40, 8: 61, 9: 27}


def test_red_card_in_stoppage_time_counts_full_match(tmp_path):
    match = json.loads(json.dumps(MATCH))
    match["teamsData"]["100"]["formation"]["lineup"][0]["redCards"] = "94"
    _write(tmp_path / "matches" / "matches_Test.json", [match])
    lineups = wyscout.load_lineups(tmp_path, "Test")
    mins = dict(zip(lineups["playerId"], wyscout.minutes_played(lineups)))
    assert mins[7] == 90
