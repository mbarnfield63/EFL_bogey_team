"""
Page export: site/data/index.json plus one site/data/clubs/<club_id>.json per Club,
each Meeting written from that Club's side (the page never swaps home and away).
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.bogey import bogey_scores

SITE_DATA = Path("site/data")
LICENCE = (
    "Data: football-data.co.uk; engsoccerdata (James P. Curley, DOI 10.5281/zenodo.13158); "
    "Wikipedia contributors. Exported data licensed CC BY-SA 4.0."
)


def league_name(season: int, tier: int, div: str) -> str:
    """The division's name in that season: the 1992 Premier League split renumbered
    the Football League divisions, and the 2004 rebrand renamed them again."""
    if season < 1892:
        return "Football League"  # one division until 1892-93
    if season < 1992:
        return "Division 3 " + {"3N": "North", "3S": "South"}[div] if div in ("3N", "3S") else f"Division {tier}"
    if tier == 1:
        return "Premier League"
    if season < 2004:
        return f"EFL Division {tier - 1}"
    return {2: "Championship", 3: "League One", 4: "League Two"}[tier]


def club_side(m: pd.DataFrame) -> pd.DataFrame:
    """Two rows per match, one from each side: club, opp, comp, round, league, venue, gf, ga, aet, pens,
    attendance, elo, opp_elo, opp_nl, xp, shortfall, elo_delta. A side on the fixed non-league rating
    has no rating change."""
    defaults = {"comp": "league", "round": None, "neutral": False, "aet": False, "home_pens": pd.NA,
                "away_pens": pd.NA, "attendance": pd.NA, "home_nl": False, "away_nl": False, "goals": None}
    m = m.assign(**{k: v for k, v in defaults.items() if k not in m})
    # league rows carry no cup fields after the league and cup frames are joined
    m = m.assign(**{k: m[k].fillna(False).astype(bool) for k in ("neutral", "aet", "home_nl", "away_nl")})
    is_league = m.comp.eq("league")
    league = [league_name(s, int(t), d) if lg else None
              for s, t, d, lg in zip(m.season, m.tier, m["div"], is_league)]
    venue = np.where(m.neutral, "N", "")

    def side(club, opp, home, gf, ga, elo, opp_elo, xp, pens, opp_pens, nl, opp_nl, sign):
        pts = np.where(m[gf] > m[ga], 3, np.where(m[gf] == m[ga], 1, 0))
        mine = home.lower()  # goal lists tag each goal "h" or "a"
        goals = [[{**{k: v for k, v in g.items() if k != "side"}, "for": g["side"] == mine} for g in gl]
                 if isinstance(gl, list) else None for gl in m.goals]
        shootout = m[pens].notna()
        return pd.DataFrame({
            "date": m.date, "season": m.season, "comp": m.comp, "round": m["round"], "tier": m.tier.where(is_league),
            "league": league, "club": m[club], "opp": m[opp], "venue": np.where(venue == "N", "N", home),
            "gf": m[gf], "ga": m[ga], "aet": m.aet,
            "pens": [f"{'W' if p > q else 'L'} {int(p)}-{int(q)}" if s else None
                     for p, q, s in zip(m[pens], m[opp_pens], shootout)],
            "attendance": m.attendance, "goals": goals, "elo": m[elo], "opp_elo": m[opp_elo], "opp_nl": m[opp_nl],
            "xp": m[xp].round(2), "shortfall": (m[xp] - pts).round(2),
            "elo_delta": np.where(m[nl], 0.0, sign * m.home_delta),
        })
    both = pd.concat([
        side("home_id", "away_id", "H", "home_goals", "away_goals", "home_elo", "away_elo", "xp_h",
             "home_pens", "away_pens", "home_nl", "away_nl", 1),
        side("away_id", "home_id", "A", "away_goals", "home_goals", "away_elo", "home_elo", "xp_a",
             "away_pens", "home_pens", "away_nl", "home_nl", -1),
    ])
    return both.sort_values(["date", "club"], ascending=[False, True], kind="stable", ignore_index=True)


def _row(r) -> dict:
    return {
        "date": f"{r.date:%Y-%m-%d}", "season": int(r.season), "comp": r.comp,
        "round": r.round if isinstance(r.round, str) else None,
        "tier": None if pd.isna(r.tier) else int(r.tier), "league": r.league if isinstance(r.league, str) else None,
        "opp": r.opp, "venue": r.venue, "gf": int(r.gf), "ga": int(r.ga), "aet": bool(r.aet),
        "pens": r.pens if isinstance(r.pens, str) else None,
        "attendance": None if pd.isna(r.attendance) else int(r.attendance),
        "elo": round(r.elo), "opp_elo": round(r.opp_elo), "opp_nl": bool(r.opp_nl),
        "xp": float(r.xp), "shortfall": float(r.shortfall), "elo_delta": round(r.elo_delta),
    } | ({"goals": r.goals} if isinstance(r.goals, list) else {})


def build_export(m: pd.DataFrame, names: dict[str, str], leagues: dict[str, str], as_of: str):
    """m: matches with home_id/away_id, goals, pre-match elos, xp_h/xp_a, home_delta.
    names: club_id -> display name. leagues: the 92 Clubs, club_id -> 2026-27 league.
    Returns (index, files) where files maps club_id -> club file dict."""
    rows = club_side(m)
    rows = rows[rows.club.isin(leagues)]
    best = bogey_scores(rows).groupby("club").head(1).set_index("club")
    files, clubs = {}, []
    for cid, league in leagues.items():
        mine = rows[rows.club == cid]
        files[cid] = {
            "club_id": cid,
            # non_league: every Meeting with that Opponent was on the fixed rating (no rating line to chart)
            "opponents": {o: {"name": names[o], "non_league": bool(g.opp_nl.all())} for o, g in mine.groupby("opp")},
            "meetings": [_row(r) for r in mine.itertuples(index=False)],
        }
        b = best.loc[cid] if cid in best.index else None
        clubs.append({"club_id": cid, "name": names[cid], "league": league,
                      "bogey": None if b is None else {"opp": b.opp, "name": names[b.opp], "score": round(float(b.score), 2), "n": int(b.n)}})
    index = {"data_as_of": as_of, "licence": LICENCE, "clubs": clubs}
    return index, files


def write_export(index: dict, files: dict, out: Path = SITE_DATA) -> None:
    (out / "clubs").mkdir(parents=True, exist_ok=True)
    (out / "index.json").write_text(json.dumps(index, separators=(",", ":"), allow_nan=False))
    for cid, f in files.items():
        (out / "clubs" / f"{cid}.json").write_text(json.dumps(f, separators=(",", ":"), allow_nan=False))
