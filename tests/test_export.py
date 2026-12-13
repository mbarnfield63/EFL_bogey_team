import pandas as pd

from src.export import build_export, league_name


def _matches():
    # a and b are Clubs; z is an Opponent outside the 92
    rows = [
        ("2001-01-01", 2000, 1, "a", "b", 2, 0, 1500.4, 1500.0, 1.6, 1.1, 10.2),
        ("2002-01-01", 2001, 1, "b", "a", 1, 1, 1490.0, 1510.0, 1.3, 1.4, -2.0),
        ("2002-02-01", 2001, 1, "a", "z", 0, 1, 1508.0, 1400.0, 2.0, 0.7, -15.0),
        ("2003-02-01", 2002, 1, "z", "a", 3, 1, 1405.0, 1490.0, 0.9, 1.9, 12.0),
    ]
    return pd.DataFrame(rows, columns=["date", "season", "tier", "home_id", "away_id", "home_goals", "away_goals",
                                       "home_elo", "away_elo", "xp_h", "xp_a", "home_delta"]).assign(date=lambda d: pd.to_datetime(d.date), div="E0")


NAMES = {"a": "Alpha", "b": "Beta", "z": "Zeta"}
LEAGUES = {"a": "Premier League", "b": "Championship"}


def test_club_files_hold_meetings_from_the_clubs_side_most_recent_first():
    index, files = build_export(_matches(), NAMES, LEAGUES, as_of="2026-12-13")
    assert set(files) == {"a", "b"}                     # no file for an Opponent outside the 92
    a = files["a"]["meetings"]
    assert [m["date"] for m in a] == ["2003-02-01", "2002-02-01", "2002-01-01", "2001-01-01"]
    away_loss = a[0]
    assert (away_loss["venue"], away_loss["gf"], away_loss["ga"], away_loss["opp"]) == ("A", 1, 3, "z")
    assert (away_loss["elo"], away_loss["opp_elo"], away_loss["elo_delta"]) == (1490, 1405, -12)
    assert away_loss["xp"] == 1.9 and away_loss["shortfall"] == 1.9      # lost: 0 points
    home_win = a[-1]
    assert (home_win["venue"], home_win["shortfall"], home_win["comp"], home_win["tier"], home_win["league"]) == ("H", -1.4, "league", 1, "Premier League")
    b = files["b"]["meetings"]                          # the same game appears in Beta's file, from Beta's side
    assert (b[-1]["venue"], b[-1]["gf"], b[-1]["ga"], b[-1]["shortfall"], b[-1]["elo_delta"]) == ("A", 0, 2, 1.1, -10)
    assert files["a"]["opponents"]["z"] == {"name": "Zeta", "non_league": False}


def test_index_carries_clubs_headline_bogey_and_date():
    index, _ = build_export(_matches(), NAMES, LEAGUES, as_of="2026-12-13")
    assert index["data_as_of"] == "2026-12-13" and "k" not in index
    clubs = {c["club_id"]: c for c in index["clubs"]}
    assert clubs["a"]["name"] == "Alpha" and clubs["a"]["league"] == "Premier League"
    # Alpha v Zeta: shortfalls 2.0 + 1.9 = 3.9; v Beta: -1.4 + 0.4 = -1.0
    assert clubs["a"]["bogey"] == {"opp": "z", "name": "Zeta", "score": 3.9, "n": 2}
    # Beta v Alpha: 1.1 (lost 0-2 away) + 0.3 (drew 1-1 at home) = 1.4
    assert clubs["b"]["bogey"]["score"] == 1.4
    assert "CC BY-SA 4.0" in index["licence"]


def test_league_names_follow_the_1892_1992_and_2004_renames():
    cases = [  # (season, tier, div, name)
        (1888, 1, "1", "Football League"),
        (1991, 1, "1", "Division 1"),
        (1950, 3, "3N", "Division 3 North"),
        (1950, 3, "3S", "Division 3 South"),
        (1975, 4, "4", "Division 4"),
        (1992, 1, "E0", "Premier League"),
        (1992, 2, "E1", "EFL Division 1"),
        (2003, 4, "E3", "EFL Division 3"),
        (2004, 2, "E1", "Championship"),
        (2004, 3, "E2", "League One"),
        (2026, 4, "E3", "League Two"),
    ]
    assert [league_name(s, t, d) for s, t, d, _ in cases] == [n for *_, n in cases]


def test_cup_meeting_carries_round_venue_pens_and_non_league_flag():
    m = pd.DataFrame([{
        "date": pd.Timestamp("2005-05-21"), "season": 2004, "tier": None, "div": None, "home_id": "a", "away_id": "z",
        "home_goals": 0, "away_goals": 0, "home_elo": 1600.0, "away_elo": 1250.0, "xp_h": 2.0, "xp_a": 0.7,
        "home_delta": -8.0, "comp": "fa_cup", "round": "Final", "neutral": True, "aet": True,
        "home_pens": 5, "away_pens": 4, "attendance": 71876, "home_nl": False, "away_nl": True,
    }])
    _, files = build_export(m, NAMES, {"a": "Premier League", "z": "League Two"}, as_of="2026-12-13")
    a, z = files["a"]["meetings"][0], files["z"]["meetings"][0]
    assert (a["comp"], a["round"], a["venue"], a["aet"], a["pens"], a["tier"], a["league"]) == ("fa_cup", "Final", "N", True, "W 5-4", None, None)
    assert (a["shortfall"], a["opp_nl"], a["elo_delta"], a["attendance"]) == (1.0, True, -8, 71876)  # shootout counts as a draw
    assert (z["venue"], z["pens"], z["elo_delta"]) == ("N", "L 4-5", 0)                 # the non-league side is never updated
    assert files["a"]["opponents"]["z"]["non_league"] is True
