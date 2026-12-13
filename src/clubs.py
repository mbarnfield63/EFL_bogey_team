"""Club crosswalk: source names to club_id via the hand-maintained clubs.csv (sporting continuity, ADR 0001)."""

from pathlib import Path

import pandas as pd

CLUBS_CSV = Path("clubs.csv")


def load_clubs(path: Path = CLUBS_CSV) -> pd.DataFrame:
    return pd.read_csv(path, dtype={"from_season": "Int64", "to_season": "Int64"})


def resolve(clubs: pd.DataFrame, source: str, names: pd.Series, seasons: pd.Series) -> pd.Series:
    """club_id for each (name, season). Blank from/to_season = open-ended. Raises listing every unmapped name."""
    c = clubs[clubs.source == source]
    q = pd.DataFrame({"name": names.to_numpy(), "season": seasons.to_numpy()}).reset_index()
    j = q.merge(c, left_on="name", right_on="source_name", how="left")
    lo, hi = j.from_season.fillna(-1), j.to_season.fillna(9999)
    j = j[j.club_id.isna() | ((j.season >= lo) & (j.season <= hi))]
    dup = j.dropna(subset=["club_id"]).duplicated("index")
    if dup.any():
        raise ValueError(f"{source} names match more than one clubs.csv row: {sorted(set(j[j.club_id.notna()][dup].name))}")
    hits = j.dropna(subset=["club_id"]).drop_duplicates("index").set_index("index").club_id
    missing = q[~q["index"].isin(hits.index)]
    if len(missing):
        pairs = sorted(set(zip(missing.name, missing.season)))
        raise ValueError(f"unmapped {source} names, add to clubs.csv: " + ", ".join(f"{n} ({s})" for n, s in pairs))
    return pd.Series(hits.reindex(q["index"]).to_numpy(), index=names.index)
