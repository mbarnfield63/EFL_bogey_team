import pytest

from src.wiki import classify_round, parse_article, parse_goals

ARTICLE = """
==First round==
{{football box collapsible
|date = {{start date|2023|11|4|df=y}}
|team1 = '''[[Horsham F.C.|Horsham]] (7)'''
|score = 2–2
|aet = yes
|penaltyscore = 4–3
|team2 = [[Barnsley F.C.|Barnsley]] (3)
|goals1 = [[Tom Carr (footballer)|Carr]] {{goal|12|pen.|90+2}}
|goals2 = {{goal|30|o.g.}} [[Jack Smith|Smith]]<br />[[John McAtee|McAtee]] {{goal|101}}
|attendance = 3,000
}}
{{football box collapsible
|date = 14 November 2023
|round = ''Replay''
|team1 = [[Sholing F.C.|Sholing]]
|score = Walkover{{efn|expelled}}
|team2 = [[Barnsley F.C.|Barnsley]]
}}
==Semi-finals==
{{football box collapsible
|date = 20 April 2024
|team1 = [[Coventry City F.C.|Coventry City]]
|score = 3–3
|team2 = [[Manchester United F.C.|Manchester United]]
}}
==Final==
{{:2024 FA Cup final}}
"""
FINAL = "<onlyinclude>{{#invoke:football box|main|date=25 May 2024|team1=[[Manchester City F.C.|Man City]]|score=1–2|team2=[[Manchester United F.C.|Man Utd]]}}</onlyinclude>"


def test_parse_article_reads_scores_rounds_venues_and_skips_walkovers():
    rows = parse_article("fa_cup", 2023, ARTICLE, {"2024 FA Cup final": FINAL})
    assert [r["round"] for r in rows] == ["R1", "SF", "Final"]               # walkover replay skipped
    r1 = rows[0]
    assert (r1["home_link"], r1["away_link"], r1["home_goals"], r1["away_goals"]) == ("Horsham F.C.", "Barnsley F.C.", 2, 2)
    assert (r1["aet"], r1["home_pens"], r1["away_pens"], r1["attendance"], r1["neutral"]) == (True, 4, 3, 3000, False)
    assert [(g["min"], g["side"]) for g in r1["goals"]] == [("12", "h"), ("30", "a"), ("90+2", "h"), ("101", "a")]
    assert rows[1]["neutral"] and rows[2]["neutral"]                         # FA Cup semi-final and final
    assert str(rows[2]["date"].date()) == "2024-05-25" and rows[2]["away_goals"] == 2


def test_goals_use_the_full_name_from_the_link_and_keep_notes():
    g = parse_goals("[[Tom Carr (footballer)|Carr]] {{goal|12|pen.|90+2}}<br />{{goal|30|o.g.}} [[Jack Smith|Smith]]")
    assert g == [{"min": "12", "name": "Tom Carr", "note": "pen"}, {"min": "90+2", "name": "Tom Carr"},
                 {"min": "30", "name": "Jack Smith", "note": "og"}]


def test_round_classifier_fails_on_an_unknown_heading():
    assert classify_round(["Group stage and Knockout rounds", "Round of 32"], "efl_trophy", False) == "R32"
    assert classify_round(["Round 4"], "efl_trophy", False) == "QF"
    assert classify_round(["League One"], "playoffs", False) == "SF"
    with pytest.raises(ValueError):
        classify_round(["Summary"], "fa_cup", False)
