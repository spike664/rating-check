import pandas as pd
import pytest

from ratingcheck import leone


def _row(pid, version, date, finishing, date_col="fifa_update_date"):
    row = {c: None for c in leone.ID_COLUMNS + leone.ATTRIBUTE_COLUMNS}
    row[date_col] = date
    row.update(
        player_id=pid,
        fifa_version=version,
        fifa_update=1,
        short_name=f"P{pid}",
        dob="1990-01-01",
        attacking_finishing=finishing,
    )
    return row


@pytest.fixture
def csv_path(tmp_path):
    rows = [
        _row(1, 18, "2017-09-18", 70),
        _row(1, 18, "2018-03-01", 75),
        _row(1, 18, "2018-07-01", 80),
        _row(2, 18, "2017-09-18", 60),
        _row(1, 19, "2018-09-01", 82),
    ]
    path = tmp_path / "players.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def test_load_ratings_filters_versions(csv_path):
    df = leone.load_ratings(csv_path, [18], chunksize=2)
    assert set(df["fifa_version"]) == {18}
    assert len(df) == 4


def test_snapshot_takes_latest_update_before_cutoff(csv_path):
    df = leone.load_ratings(csv_path, [18])
    snap = leone.snapshot(df, 18, on_or_before="2018-05-31").set_index("player_id")
    assert snap.loc[1, "attacking_finishing"] == 75
    assert 2 not in snap.index


def test_snapshot_without_cutoff_takes_latest(csv_path):
    df = leone.load_ratings(csv_path, [18])
    snap = leone.snapshot(df, 18).set_index("player_id")
    assert snap.loc[1, "attacking_finishing"] == 80


def test_snapshot_with_no_matching_update_raises(csv_path):
    df = leone.load_ratings(csv_path, [18])
    with pytest.raises(ValueError):
        leone.snapshot(df, 18, on_or_before="2017-01-01")


def test_missing_column_raises(tmp_path):
    path = tmp_path / "bad.csv"
    pd.DataFrame({"player_id": [1]}).to_csv(path, index=False)
    with pytest.raises(ValueError, match="column"):
        leone.load_ratings(path, [18])


def test_fc24_date_column_name_is_accepted(tmp_path):
    path = tmp_path / "fc24.csv"
    pd.DataFrame([_row(1, 18, "2017-09-18", 70, date_col="update_as_of")]).to_csv(path, index=False)
    df = leone.load_ratings(path, [18])
    assert df.loc[0, "update_date"] == pd.Timestamp("2017-09-18")


def test_protocol_snapshot_dates_pick_expected_updates(tmp_path):
    rows = [
        _row(1, 18, "2017-08-28", 60),
        _row(1, 18, "2017-09-18", 61),
        _row(1, 18, "2018-05-28", 72),
        _row(1, 18, "2018-05-31", 73),
    ]
    path = tmp_path / "p.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    df = leone.load_ratings(path, [18])
    assert leone.snapshot(df, 18, leone.PRIMARY_FIFA18).loc[0, "attacking_finishing"] == 72
    assert leone.snapshot(df, 18, leone.LAUNCH_FIFA18).loc[0, "attacking_finishing"] == 61


def test_snapshot_excludes_players_missing_from_that_update(tmp_path):
    rows = [
        _row(1, 18, "2017-09-18", 70),
        _row(2, 18, "2017-09-18", 60),
        _row(1, 18, "2018-05-28", 75),
    ]
    path = tmp_path / "p.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    df = leone.load_ratings(path, [18])
    snap = leone.snapshot(df, 18, leone.PRIMARY_FIFA18)
    assert list(snap["player_id"]) == [1]


def test_snapshot_rejects_duplicate_players(tmp_path):
    rows = [_row(1, 18, "2017-09-18", 70), _row(1, 18, "2017-09-18", 71)]
    path = tmp_path / "p.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    df = leone.load_ratings(path, [18])
    with pytest.raises(ValueError, match="duplicate"):
        leone.snapshot(df, 18)
