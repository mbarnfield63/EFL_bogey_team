"""
One-off cross-check of the Wikipedia cup parser against openfootball (CC0), FA Cup and
EFL Cup 2019-20 to 2024-25, the only overlap (issue #16). Not part of the weekly run.

    uv run python tests/check_openfootball.py

Pairs matches on competition, date and team names (fuzzy, unordered), then compares
goals (unordered, so neutral finals listed the other way round still agree), extra time
and penalties. Prints every mismatch and exits non-zero if any are not in KNOWN.
"""

import difflib
import re
import sys
import urllib.request
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data import current_season  # noqa: E402
from src.wiki import load_wiki  # noqa: E402

URL = "https://raw.githubusercontent.com/openfootball/england/master/{season}/{file}.txt"
CACHE = Path("data/raw/openfootball")
FILES = {"fa_cup": "facup", "league_cup": "eflcup"}
SEASONS = range(2019, 2025)
MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
# disagreements already explained (research/wikipedia-cup-parsing.md, section 7)
KNOWN = {
    ("2019-08-27", "league_cup", "pens"),  # Preston v Hull: Wikipedia lists kicks but leaves penaltyscore empty
    ("2023-11-14", "fa_cup", "missing"),   # Horsham 0-3 Barnsley: played, then a walkover after Barnsley's expulsion
}


def _norm(name: str) -> str:
    name = re.sub(r"\(.*?\)", "", name.lower().replace("&", "and"))
    words = re.sub(r"[^a-z0-9 ]", " ", re.sub(r"\.", "", name)).split()
    return " ".join(w for w in words if w not in ("fc", "afc"))


def _openfootball(comp: str, season: int) -> list[dict]:
    path = CACHE / f"{season}_{FILES[comp]}.txt"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(URL.format(season=f"{season}-{(season + 1) % 100:02d}", file=FILES[comp])) as r:
            path.write_bytes(r.read())
    year, last_month, rows = season, 7, []
    for line in path.read_text().splitlines():
        if m := re.match(r"^\s+\w{3} (\w{3}) (\d+)(?: (\d{4}))?\s*$", line):
            month = MONTHS[m.group(1)]
            if m.group(3):
                year = int(m.group(3))
            elif month < last_month:
                year += 1
            last_month, date = month, pd.Timestamp(year, month, int(m.group(2)))
            continue
        m = re.match(r"^\s+(?:\d\d:\d\d\s+)?(.+?)\s+v\s+(.+?)\s{2,}(.+)$", line)
        if not m or "[" in m.group(3):
            continue  # [cancelled] / [awarded]
        res = m.group(3)
        pens = re.match(r"(\d+)-(\d+) pen\.", res)
        aet = "a.e.t." in res
        if pens and not aet:
            score = re.search(r"\((\d+)-(\d+)", res)       # straight to penalties: 90-minute score
        elif aet:
            score = re.search(r"(\d+)-(\d+) a\.e\.t\.", res)
        else:
            score = re.match(r"(\d+)-(\d+)", res)
        rows.append({"date": date, "t1": m.group(1), "t2": m.group(2), "g": sorted(map(int, score.groups())),
                     "aet": aet, "pens": sorted(map(int, pens.groups())) if pens else None})
    return rows


def main() -> int:
    wiki = load_wiki(current_season())
    paired, problems = 0, []
    for comp in FILES:
        for season in SEASONS:
            w = wiki[(wiki.comp == comp) & (wiki.season == season)]
            for o in _openfootball(comp, season):
                cands = w[w.date == o["date"]]
                key = " | ".join(sorted([_norm(o["t1"]), _norm(o["t2"])]))
                best, score = None, 0.0
                for _, r in cands.iterrows():
                    s = difflib.SequenceMatcher(None, key, " | ".join(sorted([_norm(r.home_team), _norm(r.away_team)]))).ratio()
                    if s > score:
                        best, score = r, s
                day = f"{o['date']:%Y-%m-%d}"
                if best is None or score < 0.6:
                    problems.append((day, comp, "missing", f"{o['t1']} v {o['t2']}"))
                    continue
                paired += 1
                wp = None if pd.isna(best.home_pens) else sorted([int(best.home_pens), int(best.away_pens)])
                for what, ours, theirs in (("goals", sorted([best.home_goals, best.away_goals]), o["g"]),
                                           ("aet", bool(best.aet), o["aet"]), ("pens", wp, o["pens"])):
                    if ours != theirs:
                        problems.append((day, comp, what, f"{best.home_team} v {best.away_team}: wiki {ours}, openfootball {theirs}"))
    print(f"{paired} matches paired")
    for p in problems:
        print(("known  " if p[:3] in KNOWN else "NEW    ") + " ".join(map(str, p)))
    return int(any(p[:3] not in KNOWN for p in problems))


if __name__ == "__main__":
    sys.exit(main())
