"""
Load English league results, tiers 1-4: engsoccerdata from 1888-89 to 1992-93,
football-data.co.uk from 1993-94 on.

CSVs cache in data/raw/; only the current football-data season is refetched on each run.
"""

import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
URL = "https://football-data.co.uk/mmz4281/{code}/{div}.csv"
FIRST_SEASON = 1993  # start year of 1993-94, the first football-data season
ESD_FIRST = 1888  # league ELO and every competition start in 1888-89
ESD_URL = "https://raw.githubusercontent.com/jalapic/engsoccerdata/master/data-raw/england.csv"
DIVISIONS = {"E0": 1, "E1": 2, "E2": 3, "E3": 4}
_COLS = ["Div", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "B365H", "B365D", "B365A"]  # odds for the benchmark only

# (season, div) -> expected match count where a full season did not complete
# or clubs were removed mid-season. Anything else must equal n*(n-1).
_KNOWN_COUNT_EXCEPTIONS: dict[tuple[int, str], int] = {
    (2019, "E2"): 400,  # 2019-20 curtailed by COVID (Bury also expelled)
    (2019, "E3"): 440,  # 2019-20 curtailed by COVID
    (1919, "2"): 462,   # Leeds City expelled after 8 games; Port Vale took over their fixtures
    (1931, "3N"): 432,  # Wigan Borough resigned mid-season; their played games are kept
    (1961, "4"): 539,   # Accrington Stanley resigned mid-season; their played games are kept
    (1973, "4"): 551,   # Scunthorpe v Exeter never played
}


def current_season(today: pd.Timestamp | None = None) -> int:
    today = today or pd.Timestamp.today()
    return today.year if today.month >= 7 else today.year - 1


def _season_code(season: int) -> str:
    return f"{season % 100:02d}{(season + 1) % 100:02d}"


def _fetch(season: int, div: str, current: int) -> Path | None:
    path = RAW_DIR / f"{season}_{div}.csv"
    if path.exists() and season != current:
        return path
    try:
        with urllib.request.urlopen(URL.format(code=_season_code(season), div=div), timeout=60) as r:
            body = r.read()
    except urllib.error.URLError as e:
        # a 404 before the season's first file exists is the only tolerated miss;
        # anything else fails the run so a stale page is never published
        if season == current and getattr(e, "code", None) == 404 and not path.exists():
            print(f"warn: {season} {div} not published yet; skipped")
            return None
        raise RuntimeError(f"download failed for {season} {div}: {e}") from e
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return path


def _read(path: Path) -> pd.DataFrame:
    for enc in ("utf-8-sig", "latin-1"):
        try:
            df = pd.read_csv(path, encoding=enc, usecols=lambda c: c in _COLS)
            break
        except UnicodeDecodeError:
            continue
    # padded blank rows in old files carry no teams/scores
    return df.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])


def _load_esd() -> pd.DataFrame:
    """engsoccerdata league matches up to 1992-93, in the football-data column names.
    Past seasons never change, so the file is fetched once and cached."""
    path = RAW_DIR / "england.csv"
    if not path.exists():
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        try:
            with urllib.request.urlopen(ESD_URL, timeout=120) as r:
                path.write_bytes(r.read())
        except urllib.error.URLError as e:
            raise RuntimeError(f"download failed for engsoccerdata: {e}") from e
    e = pd.read_csv(path, dtype={"division": str})
    e = e[e.Season < FIRST_SEASON]
    # Wigan Borough's 1931-32 games are labelled "3", not "3N"
    e.loc[(e.Season == 1931) & (e.division == "3"), "division"] = "3N"
    return pd.DataFrame({
        "Div": e.division, "Date": pd.to_datetime(e.Date, format="%Y-%m-%d"), "HomeTeam": e.home, "AwayTeam": e.visitor,
        "FTHG": e.hgoal, "FTAG": e.vgoal, "season": e.Season, "tier": e.tier, "source": "esd",
    })


def load_matches() -> pd.DataFrame:
    """All matches, sorted by date, with `source` (esd or fd) for name mapping. Raises on structural problems."""
    current = current_season()
    frames = [_load_esd()]
    for season in range(FIRST_SEASON, current + 1):
        for div in DIVISIONS:
            path = _fetch(season, div, current)
            if path is None:
                continue
            df = _read(path)
            assert (df["Div"] == div).all(), f"{season} {div}: unexpected Div values"
            df["Date"] = pd.to_datetime(df["Date"], format="mixed", dayfirst=True)
            df["season"] = season
            df["tier"] = DIVISIONS[div]
            df["source"] = "fd"
            frames.append(df)

    m = pd.concat(frames, ignore_index=True).rename(
        columns={"HomeTeam": "home_team", "AwayTeam": "away_team", "FTHG": "home_goals", "FTAG": "away_goals", "Div": "div", "Date": "date"}
    )
    m[["home_team", "away_team"]] = m[["home_team", "away_team"]].apply(lambda s: s.str.strip())
    m[["home_goals", "away_goals"]] = m[["home_goals", "away_goals"]].astype(int)
    m = m.sort_values("date", kind="stable", ignore_index=True)
    _validate(m, current)
    return m


def _validate(m: pd.DataFrame, current: int) -> None:
    assert (m[["home_goals", "away_goals"]] >= 0).all().all(), "negative goals"
    assert (m["home_team"] != m["away_team"]).all(), "team plays itself"
    dup = m.duplicated(["season", "div", "date", "home_team", "away_team"])
    assert not dup.any(), f"duplicate matches:\n{m[dup].head()}"

    bad = []
    for (season, div), g in m.groupby(["season", "div"]):
        if season == current:
            continue
        n = g["home_team"].nunique()
        expected = _KNOWN_COUNT_EXCEPTIONS.get((season, div), n * (n - 1))
        if len(g) != expected:
            bad.append(f"{season} {div}: {len(g)} matches, expected {expected} ({n} teams)")
    assert not bad, "match count mismatches:\n" + "\n".join(bad)


# --- cups (engsoccerdata to 2018-19) ----------------------------------------

ESD_CUP_URL = "https://raw.githubusercontent.com/jalapic/engsoccerdata/master/data-raw/{name}.csv"
ESD_CUP_LAST = 2018  # engsoccerdata cup files stop at 2018-19
_TIE = {"replay": "replay", "replay1": "replay", "replay2": "2nd replay", "replay3": "3rd replay",
        "replay4": "4th replay", "leg1": "1st leg", "leg2": "2nd leg"}


def _esd_cup_file(name: str) -> pd.DataFrame:
    path = RAW_DIR / f"{name}.csv"
    if not path.exists():
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        try:
            with urllib.request.urlopen(ESD_CUP_URL.format(name=name), timeout=120) as r:
                path.write_bytes(r.read())
        except urllib.error.URLError as e:
            raise RuntimeError(f"download failed for engsoccerdata {name}: {e}") from e
    d = pd.read_csv(path, dtype=str)
    d["Season"] = d.Season.astype(int)
    return d[(d.Season >= ESD_FIRST) & (d.Season <= ESD_CUP_LAST)]


def round_label(rnd: str, last_numbered: int) -> str:
    """engsoccerdata round codes to page labels. The last numbered round of a
    season is the quarter-final (round 6 in the modern FA Cup, 5 in the League Cup)."""
    r = rnd.lower()
    if r in ("s", "semi", "semi-final"):
        return "SF"
    if r in ("f", "final"):
        return "Final"
    if r == "quarter-final" or (r.isdigit() and int(r) == last_numbered):
        return "QF"
    if r == "3pp":
        return "3rd place"
    if r == "prelim":
        return "Prelim"
    return f"R{r}"


def _cup_frame(d: pd.DataFrame, comp: str, neutral: pd.Series, tie: pd.Series,
               home_pens: pd.Series, away_pens: pd.Series, aet: pd.Series) -> pd.DataFrame:
    num = pd.to_numeric(d["round"], errors="coerce")
    last = num.groupby(d.Season).transform("max")
    rnd = [round_label(r, l) for r, l in zip(d["round"], last)]
    rnd = [f"{r} {_TIE[t]}" if t in _TIE else r for r, t in zip(rnd, tie)]
    return pd.DataFrame({
        "date": pd.to_datetime(d.Date, format="%Y-%m-%d"), "season": d.Season,
        "home_team": d.home.str.strip(), "away_team": d.visitor.str.strip(),
        "home_goals": d.hgoal.astype(int), "away_goals": d.vgoal.astype(int),
        "comp": comp, "round": rnd, "neutral": neutral.to_numpy(), "aet": aet.to_numpy(),
        "home_pens": pd.to_numeric(home_pens, errors="coerce").astype("Int64").to_numpy(),
        "away_pens": pd.to_numeric(away_pens, errors="coerce").astype("Int64").to_numpy(),
        "attendance": pd.to_numeric(d.attendance.str.replace(",", ""), errors="coerce").astype("Int64").to_numpy(),
        "source": "esd",
    })


def _playoff_pens(d: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """'5-4 Torquay United' -> the winner's score first; split into home/away."""
    hp, ap = [], []
    for pens, home in zip(d.pens, d.home):
        if not isinstance(pens, str):
            hp.append(None); ap.append(None); continue
        score, winner = pens.split(" ", 1)
        w, l = score.split("-")
        hp.append(w if winner == home else l); ap.append(l if winner == home else w)
    return pd.Series(hp, index=d.index), pd.Series(ap, index=d.index)


def load_cups() -> pd.DataFrame:
    """FA Cup proper rounds, League Cup and League play-offs from engsoccerdata, to 2018-19.
    Scores are after extra time; a shootout is recorded in home_pens/away_pens and counts as a draw."""
    fa = _esd_cup_file("facup")
    # void, walked-over and disqualified ties were not played as recorded;
    # 1945-46 had no league season, so no rating for any club that season
    fa = fa[fa.nonmatch.isna() & (fa.Season != 1945)]
    lc = _esd_cup_file("leaguecup")
    po = _esd_cup_file("englandplayoffs")
    po = po[po.division.isin(["2", "3", "4"])]  # League play-offs only: no test matches or non-league
    po_hp, po_ap = _playoff_pens(po)
    frames = [
        _cup_frame(fa, "fa_cup", fa.neutral.eq("yes"), fa.tie, fa.hp, fa.vp, fa.aet.eq("yes")),
        # no neutral flag and no extra-time data; single-match finals (1967 on) are at Wembley
        _cup_frame(lc, "league_cup", lc["round"].str.lower().eq("final") & lc.leg.eq("0"),
                   lc.tie.where(lc.leg.eq("0"), "leg" + lc.leg), pd.Series(pd.NA, index=lc.index),
                   pd.Series(pd.NA, index=lc.index), pd.Series(False, index=lc.index)),
        # the flag also marks two-legged semi-finals as neutral; only finals are
        _cup_frame(po, "playoffs", po.neutral.eq("yes") & po["round"].eq("f"), po.tie, po_hp, po_ap, po.aet.eq("yes")),
    ]
    c = pd.concat(frames, ignore_index=True)
    dup = c.duplicated(["comp", "date", "home_team", "away_team"])
    assert not dup.any(), f"duplicate cup matches:\n{c[dup].head()}"
    return c
