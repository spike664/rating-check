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
    text = re.sub(r"[^a-z0-9 ]+", " ", text.lower())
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


def near_dob(a: str, b: str) -> bool:
    """Same year, and the dates differ in only the day or only the month, or day and month
    are swapped. Catches the typing slips seen between the two sources."""
    ya, ma, da = a.split("-")
    yb, mb, db = b.split("-")
    if ya != yb or a == b:
        return False
    return ma == mb or da == db or (ma == db and da == mb)


def match_players(
    wyscout: pd.DataFrame, fifa: pd.DataFrame, min_near_score: int = 2
) -> pd.DataFrame:
    """One row per Wyscout player with the matched SoFIFA id and a status.

    Pass 1, same birth date:
      matched        - one candidate has the strictly highest number of shared name tokens (>= 1)
      ambiguous      - several candidates tie on the best score
    Pass 2, for players not matched in pass 1, birth date off by a slip (see near_dob):
      matched_near   - exactly one candidate shares at least `min_near_score` name tokens
    Otherwise:
      unmatched      - no acceptable candidate

    Every non-exact outcome is meant for manual review.
    """
    fifa = fifa.assign(dob_key=pd.to_datetime(fifa["dob"]).dt.strftime("%Y-%m-%d"))
    fifa = fifa.assign(year=fifa["dob_key"].str[:4])
    by_dob = {k: g for k, g in fifa.groupby("dob_key")}
    by_year = {k: g for k, g in fifa.groupby("year")}
    rows = []
    for _, wy in wyscout.iterrows():
        result = {
            "playerId": wy["playerId"],
            "player_id": None,
            "score": 0,
            "status": "unmatched",
        }
        cands = by_dob.get(wy["birthDate"])
        if cands is not None:
            scores = cands.apply(lambda f: name_score(wy, f), axis=1)
            best = int(scores.max())
            top = cands[scores == best]
            if best >= 1 and len(top) == 1:
                result.update(status="matched", score=best, player_id=int(top["player_id"].iloc[0]))
            elif best >= 1:
                result.update(status="ambiguous", score=best)
        if result["status"] == "unmatched":
            pool = by_year.get(wy["birthDate"][:4])
            if pool is not None:
                pool = pool[pool["dob_key"].map(lambda d: near_dob(wy["birthDate"], d))]
                scores = pool.apply(lambda f: name_score(wy, f), axis=1)
                good = pool[scores >= min_near_score]
                if len(good) == 1:
                    result.update(
                        status="matched_near",
                        score=int(scores[scores >= min_near_score].iloc[0]),
                        player_id=int(good["player_id"].iloc[0]),
                    )
        rows.append(result)
    return pd.DataFrame(rows)
