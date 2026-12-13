"""
Cup Meetings from Wikipedia season articles: FA Cup and EFL Cup from 2019-20,
EFL Trophy and EFL play-offs from 2016-17 (ADR-free; settled in issues #16 and #17).

Wikitext comes from the Action API, 10 titles per request, cached in data/raw/wiki/
with its revid. Past seasons are frozen: only the current season is refetched.
Any fetch failure or any box the parser cannot place fails the run.
"""

import gzip
import http.client
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import mwparserfromhell as mwp
import numpy as np
import pandas as pd

API = "https://en.wikipedia.org/w/api.php"
USER_AGENT = "EFL-bogey-team/1.0 (https://github.com/mbarnfield63/EFL_bogey_team)"
CACHE = Path("data/raw/wiki")
FIRST = {"fa_cup": 2019, "league_cup": 2019, "efl_trophy": 2016, "playoffs": 2016}

# ---------- fetching ----------------------------------------------------------


def _get(params: dict) -> dict:
    """One API call: gzip, maxlag, Retry-After honoured twice, then the run fails."""
    q = urllib.parse.urlencode({**params, "format": "json", "formatversion": 2, "maxlag": 5})
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                data = json.loads(body)
                wait = r.headers.get("Retry-After")
            if data.get("error", {}).get("code") != "maxlag":
                if "error" in data:
                    raise RuntimeError(f"Wikipedia API error: {data['error']}")
                time.sleep(1)  # one request at a time, about one a second
                return data
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                raise RuntimeError(f"Wikipedia fetch failed: {e}") from e
            wait = e.headers.get("Retry-After")
        except (http.client.IncompleteRead, ConnectionError, TimeoutError):
            wait = None  # dropped connection: retry like a 503
        except urllib.error.URLError as e:
            raise RuntimeError(f"Wikipedia fetch failed: {e}") from e
        if attempt < 2:
            time.sleep(float(wait or 5))
    raise RuntimeError("Wikipedia kept refusing or dropping requests (429/503/maxlag); run failed")


def _path(title: str) -> Path:
    return CACHE / (re.sub(r"[^\w.-]+", "_", title) + ".json")


def fetch_pages(titles: list[str], refresh: set[str] = frozenset(), may_be_missing: set[str] = frozenset()) -> dict[str, str | None]:
    """title -> wikitext, from the cache unless the title is in `refresh` or not cached.
    A missing page fails the run unless it is in `may_be_missing` (then None)."""
    out, todo = {}, []
    for t in titles:
        p = _path(t)
        if p.exists() and t not in refresh:
            out[t] = json.loads(p.read_text())["content"]
        else:
            todo.append(t)
    for i in range(0, len(todo), 10):
        batch = todo[i:i + 10]
        q = _get({"action": "query", "prop": "revisions", "rvprop": "ids|timestamp|content", "rvslots": "main",
                  "redirects": 1, "titles": "|".join(batch)}).get("query", {})
        final = {t: t for t in batch}
        for step in ("normalized", "redirects"):
            hop = {x["from"]: x["to"] for x in q.get(step, [])}
            final = {t: hop.get(f, f) for t, f in final.items()}
        pages = {p["title"]: p for p in q.get("pages", [])}
        for t in batch:
            page = pages.get(final[t], {})
            if page.get("missing") or "revisions" not in page:
                if t in may_be_missing:
                    out[t] = None
                    continue
                raise RuntimeError(f"Wikipedia page missing: {t}")
            rev = page["revisions"][0]
            CACHE.mkdir(parents=True, exist_ok=True)
            _path(t).write_text(json.dumps({"title": t, "resolved": page["title"], "revid": rev["revid"],
                                            "timestamp": rev["timestamp"], "content": rev["slots"]["main"]["content"]}))
            out[t] = rev["slots"]["main"]["content"]
    return out


def resolve_titles(titles: set[str]) -> dict[str, str]:
    """Link title -> article title after redirects, cached across runs."""
    path = CACHE / "_redirects.json"
    known = json.loads(path.read_text()) if path.exists() else {}
    todo = sorted(t for t in titles if t not in known)
    for i in range(0, len(todo), 50):
        batch = todo[i:i + 50]
        q = _get({"action": "query", "redirects": 1, "titles": "|".join(batch)}).get("query", {})
        final = {t: t for t in batch}
        for step in ("normalized", "redirects"):
            hop = {x["from"]: x["to"] for x in q.get(step, [])}
            final = {t: hop.get(f, f) for t, f in final.items()}
        known.update(final)
    if todo:
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(known, indent=0, sort_keys=True))
    return {t: known[t] for t in titles}


# ---------- parsing -------------------------------------------------------------

BOXES = {"football box collapsible", "footballbox collapsible", "football box", "footballbox"}
ACADEMY = re.compile(r"Under-2[13]s|Academy|Reserves|Development Squad|EDS")
ACADEMY_TEXT = re.compile(r"\bU2[13]\b|\bEDS\b|\(ACA\)")
SCORE = re.compile(r"(\d+)\s*[–\-−]\s*(\d+)")
MINUTE = re.compile(r"^\d+(\+\d+)?$")
ORDINAL = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6}


def season_title(comp: str, season: int) -> str:
    years = f"{season}–{(season + 1) % 100:02d}"
    return {"fa_cup": f"{years} FA Cup", "league_cup": f"{years} EFL Cup",
            "efl_trophy": f"{years} EFL Trophy", "playoffs": f"{season + 1} EFL play-offs"}[comp]


def _name(t) -> str:
    return str(t.name).strip().lower().replace("_", " ")


def _is_box(t) -> bool:
    n = _name(t)
    return n in BOXES or (n.startswith("#invoke:football box") and "main" in [str(p.value).strip() for p in t.params[:1]])


def _arg(t, key: str) -> str:
    return str(t.get(key).value).strip() if t.has(key) else ""


def _plain(wikitext: str) -> str:
    """Text with refs, notes and markup removed; entities decoded."""
    code = mwp.parse(re.sub(r"<ref[^>]*/>|<ref.*?</ref>", "", wikitext, flags=re.S))
    for t in code.filter_templates(recursive=False):
        if _name(t) in ("efn", "refn", "efn-ua", "sfn", "nbsp") or _name(t).startswith("cite"):
            code.remove(t)
    return mwp.parse(str(code)).strip_code(keep_template_params=True).replace("&ndash;", "–").replace("&nbsp;", " ").strip()


def classify_round(headings: list[str], comp: str, final: bool) -> str:
    """Round label from the heading path, deepest match first. Fails on any heading it cannot place."""
    if final:
        return "Final"
    for h in reversed(headings):
        h = h.lower()
        if "final" in h and "semi" not in h and "quarter" not in h:
            return "Final"
        if "semi" in h:
            return "SF"
        if "quarter" in h:
            return "QF"
        if m := re.search(r"round of (\d+)", h):
            return f"R{m.group(1)}"
        if m := re.search(r"round (\d)", h):
            # 2017-18 Trophy: "Round 4" is the quarter-finals
            return "QF" if comp == "efl_trophy" and m.group(1) == "4" else f"R{m.group(1)}"
        if m := re.search(r"(first|second|third|fourth|fifth|sixth) round", h):
            return f"R{ORDINAL[m.group(1)]}"
        if "preliminary" in h:
            return "Prelim"
        if "group" in h:
            return "Group"
    if comp == "playoffs":
        return "SF"  # every play-off box outside a final is a semi-final leg (bare "League One" heading in 2021)
    raise ValueError(f"cannot place round from headings {headings}")


def _date(raw: str) -> pd.Timestamp:
    for t in mwp.parse(raw).filter_templates():
        if _name(t) == "start date":
            y, m, d = (int(str(t.get(i).value).strip()) for i in (1, 2, 3))
            return pd.Timestamp(y, m, d)
    return pd.to_datetime(_plain(raw), dayfirst=True)


def _first_link(raw: str) -> str | None:
    links = mwp.parse(raw).filter_wikilinks()
    return str(links[0].title).strip().replace("_", " ") if links else None


def parse_goals(raw: str) -> list[dict]:
    """One goals1/goals2 field -> [{min, name, note?}], full player name from the link title."""
    out = []
    for entry in re.split(r"<br\s*/?>|\n|^\*", raw):
        code = mwp.parse(entry)
        goals = [t for t in code.filter_templates() if _name(t) in ("goal", "goals")]
        if not goals:
            continue
        link = code.filter_wikilinks()
        if link:
            name = re.sub(r"\s*\(.*\)$", "", str(link[0].title).strip())
        else:
            name = _plain(re.sub(r"\{\{.*?\}\}", "", entry)).strip(" *")
        for g in goals:
            args = [str(p.value).strip() for p in g.params if not p.showkey]
            for a in args:
                if MINUTE.match(a.rstrip("'")):
                    out.append({"min": a.rstrip("'"), "name": name})
                elif a and out and out[-1]["name"] == name and "note" not in out[-1]:
                    out[-1]["note"] = "pen" if a.lower().startswith("p") else "og" if "o" in a.lower() else a
    return out


def _boxes(wikitext: str):
    """(heading path, box template, transcluded title) for every top-level box or final transclusion."""
    heads: list[tuple[int, str]] = []
    for node in mwp.parse(wikitext).nodes:
        if isinstance(node, mwp.nodes.Heading):
            heads = [h for h in heads if h[0] < node.level] + [(node.level, _plain(str(node.title)))]
        elif isinstance(node, mwp.nodes.Template):
            if _is_box(node):
                yield [h for _, h in heads], node, None
            elif str(node.name).strip().startswith(":"):
                yield [h for _, h in heads], None, str(node.name).strip()[1:]


def parse_article(comp: str, season: int, wikitext: str, finals: dict[str, str]) -> list[dict]:
    """Every played box in a season article (and its transcluded finals) as raw Meeting dicts."""
    rows = []
    items = []
    for heads, box, inc in _boxes(wikitext):
        if box is not None:
            items.append((heads, box, False))
        else:
            m = re.search(r"<onlyinclude>(.*?)</onlyinclude>", finals[inc], flags=re.S)
            if not m:
                raise ValueError(f"{inc}: no <onlyinclude> block")
            found = [b for _, b, _ in _boxes(m.group(1)) if b is not None]
            if len(found) != 1:
                raise ValueError(f"{inc}: expected one final box, found {len(found)}")
            items.append((heads, found[0], True))
    for heads, box, final in items:
        s = _arg(box, "score1") or _arg(box, "score2")
        score = (f"{_plain(_arg(box, 'score1'))}–{_plain(_arg(box, 'score2'))}" if s else _plain(_arg(box, "score")))
        if not score or re.search(r"w/o|walkover|void|bye", score, re.I) or not SCORE.search(score):
            continue
        hg, ag = (int(x) for x in SCORE.search(score).groups())
        pens = SCORE.search(_plain(_arg(box, "penaltyscore")))
        t1, t2 = _arg(box, "team1"), _arg(box, "team2")
        rnd = classify_round(heads, comp, final)
        if re.search(r"replay|re-match", _arg(box, "round"), re.I):  # "Re-Match": a replay ordered replayed again
            rnd += " replay"
        att = re.sub(r"[^\d]", "", _plain(_arg(box, "attendance")))
        rows.append({
            "date": _date(_arg(box, "date")), "season": season, "comp": comp, "round": rnd,
            "home_link": _first_link(t1), "away_link": _first_link(t2),
            "home_text": _plain(t1), "away_text": _plain(t2),
            "home_goals": hg, "away_goals": ag, "aet": bool(_arg(box, "aet")),
            "home_pens": int(pens.group(1)) if pens else None, "away_pens": int(pens.group(2)) if pens else None,
            "attendance": int(att) if att else None,
            "neutral": rnd == "Final" or (comp == "fa_cup" and rnd == "SF"),
            "goals": sorted([dict(g, side="h") for g in parse_goals(_arg(box, "goals1"))]
                            + [dict(g, side="a") for g in parse_goals(_arg(box, "goals2"))],
                            key=lambda g: tuple(int(x) for x in g["min"].split("+"))),
        })
    return rows


# ---------- loading ---------------------------------------------------------------


def _stale(title: str, season: int) -> bool:
    """A cached page is frozen once it was fetched after its season ended (1 September,
    after the COVID-delayed 2020 finals); before that, and always for the current season, refetch."""
    p = _path(title)
    return not p.exists() or pd.Timestamp(p.stat().st_mtime, unit="s") < pd.Timestamp(season + 1, 9, 1)


def load_wiki(current: int) -> pd.DataFrame:
    """Every played cup box from Wikipedia, U21 academy ties dropped, teams as resolved article titles."""
    titles = {(c, s): season_title(c, s) for c, first in FIRST.items() for s in range(first, current + 1)}
    pages = fetch_pages(list(titles.values()), refresh={t for (c, s), t in titles.items() if _stale(t, s)},
                        may_be_missing={season_title("playoffs", current)})  # current final year: may not exist yet
    season_of_final, rows = {}, []
    for (c, s), t in titles.items():
        if pages[t]:
            for _, _, inc in _boxes(pages[t]):
                if inc:
                    season_of_final[inc] = s
    finals = fetch_pages(sorted(season_of_final), refresh={t for t, s in season_of_final.items() if _stale(t, s)})
    for (c, s), t in titles.items():
        if pages[t] is None:
            continue
        got = parse_article(c, s, pages[t], finals)
        if not got:
            raise ValueError(f"{t}: no match boxes found")
        n_final = sum(r["round"] == "Final" for r in got)
        if s < current and n_final != (3 if c == "playoffs" else 1):
            raise ValueError(f"{t}: {n_final} finals in a finished season")
        rows += got
    w = pd.DataFrame(rows)

    res = resolve_titles(set(w.home_link) | set(w.away_link))
    for side in ("home", "away"):
        w[f"{side}_team"] = w[f"{side}_link"].map(res)
        title_says = w[f"{side}_team"].str.contains(ACADEMY)
        text_says = w[f"{side}_text"].str.contains(ACADEMY_TEXT)
        if (title_says != text_says).any():
            raise ValueError(f"academy title and text disagree:\n{w[title_says != text_says][[f'{side}_team', f'{side}_text']]}")
    w = w[~(w.home_team.str.contains(ACADEMY) | w.away_team.str.contains(ACADEMY))]

    # two-legged ties (EFL Cup and play-off semi-finals): legs in date order
    w = w.sort_values("date", kind="stable")
    pair = w[["home_team", "away_team"]].apply(lambda r: "|".join(sorted(r)), axis=1)
    key = [w.comp, w.season, w["round"], pair]
    legs = w.groupby(key)["date"].transform("size").eq(2) & ~w["round"].str.contains("replay")
    nth = w.groupby(key).cumcount()
    w.loc[legs, "round"] = w.loc[legs, "round"] + np.where(nth[legs] == 0, " 1st leg", " 2nd leg")
    return w.drop(columns=["home_link", "away_link", "home_text", "away_text"]).assign(source="wiki").reset_index(drop=True)
