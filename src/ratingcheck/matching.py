"""Link Wyscout players to SoFIFA players by date of birth and name."""

import codecs
import re
import unicodedata

import pandas as pd

# Name tokens that carry no identity on their own.
STOP_TOKENS = {
    "de",
    "da",
    "do",
    "dos",
    "das",
    "del",
    "della",
    "di",
    "van",
    "der",
    "den",
    "von",
    "le",
    "la",
    "el",
    "al",
    "y",
    "e",
    "jr",
    "junior",
    "filho",
    "neto",
}


def fix_escapes(text: str) -> str:
    """Wyscout stores many names with literal escapes such as 'S\\u00f8derlund'."""
    if "\\u" in text:
        return codecs.decode(text, "unicode_escape")
    return text


def normalize(text: str) -> str:
    """Lower case, accents removed, punctuation turned into spaces."""
    text = fix_escapes(text or "")
    text = text.replace("ø", "o").replace("Ø", "O").replace("ß", "ss").replace("ł", "l")
    text = text.replace("Ł", "L").replace("đ", "d").replace("Đ", "D").replace("æ", "ae")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"['\u2019]", "", text.lower())  # N'Zonzi -> nzonzi, as SoFIFA spells it
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return " ".join(text.split())


def tokens(*names: str) -> set[str]:
    """Meaningful name tokens (length 2 or more, not a particle)."""
    out = set()
    for name in names:
        out |= {t for t in normalize(name).split() if len(t) > 1 and t not in STOP_TOKENS}
    return out


def name_score(wy_row: pd.Series, fifa_row: pd.Series) -> int:
    """Number of shared name tokens between the two records."""
    wy = tokens(wy_row["firstName"], wy_row["lastName"], wy_row["shortName"])
    fifa = tokens(fifa_row["long_name"], fifa_row["short_name"])
    return len(wy & fifa)


def _scores(wy_row: pd.Series, cands: pd.DataFrame) -> pd.Series:
    """Name score for each candidate, always as an integer Series (empty if no candidates)."""
    return pd.Series(
        [name_score(wy_row, f) for _, f in cands.iterrows()], index=cands.index, dtype=int
    )


def near_dob(a: str, b: str) -> bool:
    """Same year, and the dates differ in only the day or only the month, or day and month
    are swapped. Catches the typing slips seen between the two sources."""
    ya, ma, da = a.split("-")
    yb, mb, db = b.split("-")
    if ya != yb or a == b:
        return False
    return ma == mb or da == db or (ma == db and da == mb)


def first_name_token(wy_row: pd.Series) -> str | None:
    """First meaningful token of the Wyscout first name, if any."""
    toks = [
        t for t in normalize(wy_row["firstName"]).split() if len(t) > 1 and t not in STOP_TOKENS
    ]
    return toks[0] if toks else None


def _strong_unique(
    wy_row: pd.Series, pool: pd.DataFrame, min_score: int, full_surname: bool = False
) -> tuple[int, int] | None:
    """The single candidate whose name agrees strongly enough. Returns (player_id, score), or
    None if zero or several qualify.

    full_surname=False (near-date pass): the candidate shares every Wyscout surname token and
    the first initial, or shares at least `min_score` tokens including the first name.
    full_surname=True (name pass): the candidate shares at least `min_score` tokens, including
    the first name and every surname token.
    """
    if pool.empty:
        return None
    scores = _scores(wy_row, pool)
    first = first_name_token(wy_row)
    surname = tokens(wy_row["lastName"])
    keep = []
    for _, f in pool.iterrows():
        fifa_tokens = tokens(f["long_name"], f["short_name"])
        has_first = first is None or first in fifa_tokens
        has_surname = bool(surname) and surname <= fifa_tokens
        score = len(
            tokens(wy_row["firstName"], wy_row["lastName"], wy_row["shortName"]) & fifa_tokens
        )
        if full_surname:
            keep.append(has_first and has_surname and score >= min_score)
        else:
            initials = {
                t[0]
                for t in normalize(f["short_name"]).split() + normalize(f["long_name"]).split()[:1]
            }
            same_initial = first is None or first[0] in initials
            keep.append((has_surname and same_initial) or (has_first and score >= min_score))
    ok = pd.Series(keep, index=pool.index, dtype=bool)
    if ok.sum() != 1:
        return None
    return int(pool.loc[ok, "player_id"].iloc[0]), int(scores[ok].iloc[0])


def match_players(
    wyscout: pd.DataFrame, fifa: pd.DataFrame, min_near_score: int = 2
) -> pd.DataFrame:
    """One row per Wyscout player with the matched SoFIFA id and a status.

    Pass 1, same birth date:
      matched        - one candidate has the strictly highest number of shared name tokens (>= 1),
                       and shares at least one surname token
      ambiguous      - several candidates tie on the best score
    Pass 2, birth date off by a slip (see near_dob):
      matched_near   - exactly one candidate shares every surname token and the first initial,
                       or shares at least `min_near_score` tokens including the first name
    Pass 3, birth year within one year:
      matched_name   - as pass 2, and every Wyscout surname token must also appear
    Otherwise:
      unmatched      - no acceptable candidate

    Every outcome other than a pass 1 match with two or more shared tokens is meant for manual
    review.
    """
    fifa = fifa.assign(dob_key=pd.to_datetime(fifa["dob"]).dt.strftime("%Y-%m-%d"))
    fifa = fifa.assign(year=fifa["dob_key"].str[:4].astype(int))
    by_dob = {k: g for k, g in fifa.groupby("dob_key")}
    rows = []
    for _, wy in wyscout.iterrows():
        result = {"playerId": wy["playerId"], "player_id": None, "score": 0, "status": "unmatched"}
        cands = by_dob.get(wy["birthDate"])
        if cands is not None:
            # A same-date candidate counts only if it shares a surname token with Wyscout.
            surname = tokens(wy["lastName"])
            shares_surname = pd.Series(
                [
                    not surname or bool(surname & tokens(f["long_name"], f["short_name"]))
                    for _, f in cands.iterrows()
                ],
                index=cands.index,
                dtype=bool,
            )
            scores = _scores(wy, cands).where(shares_surname, 0)
            best = int(scores.max())
            top = cands[scores == best]
            if best >= 1 and len(top) == 1:
                result.update(status="matched", score=best, player_id=int(top["player_id"].iloc[0]))
            elif best >= 1:
                result.update(status="ambiguous", score=best)
        if result["status"] == "unmatched":
            year = int(wy["birthDate"][:4])
            near = fifa[fifa["dob_key"].map(lambda d: near_dob(wy["birthDate"], d))]
            hit = _strong_unique(wy, near, min_near_score)
            if hit is not None:
                result.update(status="matched_near", player_id=hit[0], score=hit[1])
            else:
                window = fifa[(fifa["year"] - year).abs() <= 1]
                hit = _strong_unique(wy, window, min_near_score, full_surname=True)
                if hit is not None:
                    result.update(status="matched_name", player_id=hit[0], score=hit[1])
        rows.append(result)
    return pd.DataFrame(rows)
