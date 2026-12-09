import pandas as pd

from ratingcheck import matching


def _wy(pid, first, last, short, dob):
    return {
        "playerId": pid,
        "firstName": first,
        "lastName": last,
        "shortName": short,
        "birthDate": dob,
    }


def _fifa(pid, long_name, short_name, dob):
    return {"player_id": pid, "long_name": long_name, "short_name": short_name, "dob": dob}


def test_fix_escapes_decodes_literal_unicode():
    assert matching.fix_escapes("S\\u00f8derlund") == "Søderlund"
    assert matching.fix_escapes("Søderlund") == "Søderlund"


def test_normalize_strips_accents_and_punctuation():
    assert matching.normalize("Toft S\\u00f8derlund") == "toft soderlund"
    assert matching.normalize("Kevin-Prince Boateng") == "kevin prince boateng"
    assert matching.normalize("Edin D\\u017eeko") == "edin dzeko"


def test_tokens_drop_particles_and_initials():
    assert matching.tokens("R. Van der Berg") == {"berg"}


def test_near_dob():
    assert matching.near_dob("1994-06-05", "1994-07-05")  # month differs
    assert matching.near_dob("1994-06-05", "1994-05-06")  # day and month swapped
    assert matching.near_dob("1991-07-21", "1991-07-22")  # day differs
    assert not matching.near_dob("1991-07-21", "1992-07-21")  # year differs
    assert not matching.near_dob("1991-07-21", "1991-08-22")  # both differ
    assert not matching.near_dob("1991-07-21", "1991-07-21")  # identical is not "near"


def test_exact_dob_and_name_match():
    wy = pd.DataFrame([_wy(1, "Edin", "D\\u017eeko", "E. D\\u017eeko", "1986-03-17")])
    fifa = pd.DataFrame(
        [
            _fifa(10, "Edin Džeko", "E. Džeko", "1986-03-17"),
            _fifa(11, "Someone Else", "S. Else", "1986-03-17"),
        ]
    )
    r = matching.match_players(wy, fifa).iloc[0]
    assert r.status == "matched" and r.player_id == 10


def test_tie_is_ambiguous():
    wy = pd.DataFrame([_wy(1, "Alex", "Silva", "A. Silva", "1990-01-01")])
    fifa = pd.DataFrame(
        [
            _fifa(10, "Bruno Silva", "B. Silva", "1990-01-01"),
            _fifa(11, "Carlos Silva", "C. Silva", "1990-01-01"),
        ]
    )
    r = matching.match_players(wy, fifa).iloc[0]
    assert r.status == "ambiguous" and pd.isna(r.player_id)


def test_near_dob_needs_strong_name_match():
    wy = pd.DataFrame(
        [
            _wy(1, "Robin", "Gosens", "R. Gosens", "1994-06-05"),
            _wy(2, "Ana", "Lopez", "A. Lopez", "1994-06-05"),
        ]
    )
    fifa = pd.DataFrame(
        [
            _fifa(10, "Robin Everardus Gosens", "R. Gosens", "1994-07-05"),
            _fifa(11, "Juan Lopez", "J. Lopez", "1994-07-05"),
        ]
    )
    r = matching.match_players(wy, fifa).set_index("playerId")
    assert r.loc[1, "status"] == "matched_near" and r.loc[1, "player_id"] == 10
    assert r.loc[2, "status"] == "unmatched"


def test_no_candidate_is_unmatched():
    wy = pd.DataFrame([_wy(1, "Nobody", "Here", "N. Here", "2001-01-01")])
    fifa = pd.DataFrame([_fifa(10, "Other Player", "O. Player", "1980-01-01")])
    assert matching.match_players(wy, fifa).iloc[0].status == "unmatched"


def test_same_year_but_no_near_date_candidate():
    # The year exists in the FIFA data but no date is close: the near-date pool is empty.
    wy = pd.DataFrame([_wy(1, "Robin", "Gosens", "R. Gosens", "1994-06-05")])
    fifa = pd.DataFrame([_fifa(10, "Other Person", "O. Person", "1994-11-20")])
    fifa["dob"] = pd.to_datetime(fifa["dob"])  # as returned by leone.load_ratings
    assert matching.match_players(wy, fifa).iloc[0].status == "unmatched"


def test_fifa_dob_as_datetime_is_accepted():
    wy = pd.DataFrame([_wy(1, "Edin", "Dzeko", "E. Dzeko", "1986-03-17")])
    fifa = pd.DataFrame([_fifa(10, "Edin Džeko", "E. Džeko", "1986-03-17")])
    fifa["dob"] = pd.to_datetime(fifa["dob"])
    assert matching.match_players(wy, fifa).iloc[0].status == "matched"


def test_near_dob_requires_first_name():
    # Surname parts match but the first name does not: a different player.
    wy = pd.DataFrame([_wy(1, "Ruben Afonso", "Borges Semedo", "Ruben Semedo", "1994-04-04")])
    fifa = pd.DataFrame([_fifa(10, "Willy Johnson Semedo Afonso", "W. Semedo", "1994-04-27")])
    assert matching.match_players(wy, fifa).iloc[0].status == "unmatched"


def test_name_match_within_a_year_when_dates_disagree():
    wy = pd.DataFrame([_wy(1, "Mario", "Mandzukic", "M. Mandzukic", "1986-01-14")])
    fifa = pd.DataFrame(
        [
            _fifa(10, "Mario Mandžukić", "M. Mandžukić", "1986-05-21"),
            _fifa(11, "Mario Other", "M. Other", "1986-01-14"),
        ]
    )
    r = matching.match_players(wy, fifa).iloc[0]
    assert r.status == "matched_name" and r.player_id == 10


def test_name_match_rejects_two_candidates():
    wy = pd.DataFrame([_wy(1, "Joe", "Allen", "J. Allen", "1990-01-01")])
    fifa = pd.DataFrame(
        [
            _fifa(10, "Joe Allen", "J. Allen", "1990-07-14"),
            _fifa(11, "Joe Allen", "J. Allen", "1990-11-03"),
        ]
    )
    assert matching.match_players(wy, fifa).iloc[0].status == "unmatched"


def test_same_date_first_name_only_is_not_a_match():
    wy = pd.DataFrame([_wy(1, "Mario", "Rossi", "M. Rossi", "1990-01-01")])
    fifa = pd.DataFrame([_fifa(10, "Mario Bianchi", "M. Bianchi", "1990-01-01")])
    assert matching.match_players(wy, fifa).iloc[0].status == "unmatched"


def test_name_match_needs_whole_surname():
    wy = pd.DataFrame([_wy(1, "Ivan", "Rodriguez del Pozo", "Ivan Rodriguez", "1996-04-30")])
    fifa = pd.DataFrame([_fifa(10, "Jose Ivan Rodriguez Rebollar", "Ivan Rodriguez", "1996-06-17")])
    assert matching.match_players(wy, fifa).iloc[0].status == "unmatched"


def test_apostrophe_is_removed_not_split():
    assert matching.normalize("N'Zonzi") == "nzonzi"


def test_near_dob_accepts_full_surname_without_first_name():
    # Native-script full names in SoFIFA leave only the surname in the short name.
    wy = pd.DataFrame([_wy(1, "Takashi", "Inui", "T. Inui", "1988-06-02")])
    fifa = pd.DataFrame([_fifa(10, "乾 貴士", "T. Inui", "1988-06-04")])
    r = matching.match_players(wy, fifa).iloc[0]
    assert r.status == "matched_near" and r.player_id == 10
