from pathlib import Path

import pandas as pd
import pytest

from ratingcheck import events

RAW = Path("data/raw/wyscout")


@pytest.mark.skipif(not (RAW / "eventid2name.csv").exists(), reason="raw data not present")
def test_subevent_ids_match_dataset_mapping():
    mapping = pd.read_csv(RAW / "eventid2name.csv").set_index("subevent")["subevent_label"]
    for sub_id, label in events.EXPECTED_SUBEVENT_LABELS.items():
        assert mapping[sub_id] == label
    foul_ids = set(pd.read_csv(RAW / "eventid2name.csv").query("event == 2")["subevent"])
    assert foul_ids == events.FOUL_SUBEVENTS


@pytest.mark.skipif(not (RAW / "tags2name.csv").exists(), reason="raw data not present")
def test_tag_ids_match_dataset_mapping():
    mapping = pd.read_csv(RAW / "tags2name.csv").set_index("Tag")["Label"]
    for tag_id, label in events.EXPECTED_TAG_LABELS.items():
        assert mapping[tag_id] == label
