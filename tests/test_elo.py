import pandas as pd

from src import elo
from src.xp import add_xp, draw_probs


def _m(rows):
    return pd.DataFrame(rows, columns=["date", "season", "tier", "home_team", "away_team", "home_goals", "away_goals"]).assign(
        date=lambda d: pd.to_datetime(d["date"])
    )


def test_elo_seeds_conserves_regresses_and_reports_change():
    m = _m([
        ("2000-08-01", 2000, 1, "A", "B", 3, 0),
        ("2000-08-08", 2000, 1, "B", "A", 1, 1),
        ("2001-08-01", 2001, 1, "A", "N", 0, 2),  # N is a new club
    ])
    out, starts = elo.run_elo(m)
    s = starts.set_index(["season", "club"])["start_elo"]
    assert s[(2000, "A")] == elo.SEEDS[1]
    # zero-sum: B's start in 2001 is unknown (B does not play), so check via deltas
    assert out.loc[0, "home_delta"] > 0
    a_end_2000 = elo.SEEDS[1] + out.loc[0, "home_delta"] - out.loc[1, "home_delta"]
    exp_a = (1 - elo.REGRESS) * a_end_2000 + elo.REGRESS * elo.SEEDS[1]
    assert abs(s[(2001, "A")] - exp_a) < 1e-9
    assert s[(2001, "N")] == elo.SEEDS[1]
    assert out.loc[0, "home_elo"] == elo.SEEDS[1]
    assert out.loc[1, "away_elo"] == elo.SEEDS[1] + out.loc[0, "home_delta"]


def test_draw_probs_keep_expected_score():
    w = pd.Series([0.1, 0.5, 0.9])
    h, d, a = draw_probs(w, pd.Series([0.3] * 3))
    assert ((h + d + a) - 1).abs().max() < 1e-12
    assert (h + d / 2 - w).abs().max() < 1e-12
    assert d.iloc[1] > d.iloc[0]


def test_expected_points_for_even_match():
    m = pd.DataFrame({"tier": [1], "w_roll": [0.5]})
    out = add_xp(m, {1: 0.5})   # P(draw) = 0.5, P(win) = 0.25 each: xp = 0.75 + 0.5
    assert abs(out.xp_h[0] - 1.25) < 1e-12 and abs(out.xp_a[0] - 1.25) < 1e-12


def test_clubs_enter_at_the_seed_of_their_first_tier():
    m = _m([
        ("1920-08-28", 1920, 1, "A", "B", 1, 0),
        ("1921-08-27", 1921, 3, "C", "D", 1, 0),   # C and D first appear in tier 3
    ])
    _, starts = elo.run_elo(m)
    s = starts.set_index(["season", "club"])["start_elo"]
    assert s[(1921, "C")] == s[(1921, "D")] == elo.SEEDS[3]


def test_war_gap_regresses_once_per_missed_season():
    m = _m([
        ("1914-09-01", 1914, 1, "A", "B", 5, 0),
        ("1919-08-30", 1919, 1, "A", "B", 0, 0),   # 1915-16 to 1918-19 missed: four regressions
    ])
    out, starts = elo.run_elo(m)
    a_end = elo.SEEDS[1] + out.loc[0, "home_delta"]
    s = starts.set_index(["season", "club"])["start_elo"]
    expected = elo.SEEDS[1] + (a_end - elo.SEEDS[1]) * (1 - elo.REGRESS) ** 4
    assert abs(s[(1919, "A")] - expected) < 1e-9


def _cup(rows):
    """league rows plus cup rows: (date, season, comp, tier, home, away, hg, ag, neutral)"""
    cols = ["date", "season", "comp", "tier", "home_team", "away_team", "home_goals", "away_goals", "neutral"]
    return pd.DataFrame(rows, columns=cols).assign(date=lambda d: pd.to_datetime(d["date"]))


def test_cup_meeting_v_non_league_uses_fixed_rating_and_updates_only_the_league_club():
    m = _cup([
        ("2000-08-01", 2000, "league", 4, "A", "B", 1, 1, False),
        ("2000-11-01", 2000, "fa_cup", None, "N", "A", 1, 0, False),   # N plays no league game this season
    ])
    out, _ = elo.run_elo(m)
    cup = out.iloc[1]
    assert cup.home_elo == elo.NON_LEAGUE and cup.home_nl and not cup.away_nl
    assert cup.home_delta > 0                                         # A lost: A's rating falls by home_delta
    assert "N" not in set(_.club)                                     # N never gets a persistent rating


def test_neutral_venue_has_no_home_advantage():
    m = _cup([
        ("2000-08-01", 2000, "league", 1, "A", "B", 1, 1, False),
        ("2001-05-01", 2000, "fa_cup", None, "A", "B", 1, 1, True),
    ])
    out, _ = elo.run_elo(m)
    final = out.iloc[1]
    assert abs(final.w_roll - elo.expected_score(final.home_elo - final.away_elo)) < 1e-12


def test_cup_factor_shrinks_the_rating_gap_but_not_home_advantage():
    m = _cup([
        ("2000-08-01", 2000, "league", 1, "A", "B", 3, 0, False),        # A ends above B
        ("2000-11-01", 2000, "fa_cup", None, "A", "B", 1, 1, False),
        ("2000-11-08", 2000, "playoffs", None, "A", "B", 1, 1, False),  # no factor given: plain expectation
    ])
    out, _ = elo.run_elo(m, home_adv={2000: 60.0}, cup_factor={"fa_cup": 0.5})
    cup, po = out.iloc[1], out.iloc[2]
    assert abs(cup.w_roll - elo.expected_score(0.5 * (cup.home_elo - cup.away_elo) + 60.0)) < 1e-12
    assert abs(po.w_roll - elo.expected_score(po.home_elo - po.away_elo + 60.0)) < 1e-12


def test_non_league_side_gets_the_rating_of_its_decade():
    m = _cup([
        ("1905-08-01", 1905, "league", 1, "A", "B", 1, 1, False),
        ("1906-01-10", 1905, "fa_cup", None, "N", "A", 1, 0, False),
        ("1925-08-01", 1925, "league", 1, "A", "B", 1, 1, False),
        ("1926-01-10", 1925, "fa_cup", None, "N", "A", 1, 0, False),
    ])
    out, _ = elo.run_elo(m, non_league={1900: 1500.0, 1920: 1300.0})
    assert out.home_elo[1] == 1500.0 and out.home_elo[3] == 1300.0
