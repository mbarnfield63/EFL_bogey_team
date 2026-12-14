import math

import numpy as np
import pandas as pd

from src import calibrate, elo
from src.bogey import matchup_variance


def _rated(rows):
    """(season, comp, home_elo, away_elo, hg, ag, home_nl, away_nl, neutral) rows, as run_elo returns them."""
    cols = ["season", "comp", "home_elo", "away_elo", "home_goals", "away_goals", "home_nl", "away_nl", "neutral"]
    return pd.DataFrame(rows, columns=cols).assign(tier=4)


def test_home_advantage_matches_the_home_score_between_equal_sides():
    m = _rated([(2000, "league", 1500, 1500, hg, ag, False, False, False) for hg, ag in [(1, 0), (2, 0), (1, 1), (0, 1)]])
    ha = calibrate.fit_home_adv(m)
    assert abs(ha[2000] - 400 * math.log10(0.625 / 0.375)) < 1e-6   # home score 2.5 of 4


def test_non_league_rating_per_decade_applies_the_cup_factor():
    # league side rated 1500, neutral, no draws, FA Cup factor 0.5: zero shortfall needs
    # expected score = win rate, so 0.5·(1500 - nl) = 400·log10(p / (1 - p)).
    win, lose = (2, 0), (0, 2)
    rows = [(1905, "fa_cup", 1500, np.nan, *r, False, True, True) for r in [win, lose, lose, lose]]      # p = 1/4
    rows += [(1925, "fa_cup", np.nan, 1500, *r[::-1], True, False, True) for r in [win, win, win, lose]]  # p = 3/4, away
    m = _rated(rows)
    m["c_key"] = calibrate.c_keys(m)
    c = {"fa_cup 1900s": 0.0, "fa_cup 1920s": 0.0}
    nl = calibrate.fit_non_league(m, {1900: 100.0, 1920: 100.0}, c, {"fa_cup": 0.5})
    assert abs(nl[1900] - (1500 + 800 * math.log10(3))) < 1e-6
    assert abs(nl[1920] - (1500 - 800 * math.log10(3))) < 1e-6


def test_run_elo_uses_the_home_advantage_of_the_era():
    m = pd.DataFrame({"date": pd.to_datetime(["1925-09-01"]), "season": [1925], "tier": [1],
                      "home_team": ["A"], "away_team": ["B"], "home_goals": [1], "away_goals": [1]})
    out, _ = elo.run_elo(m, home_adv={1920: 140.0})
    assert abs(out.w_roll[0] - elo.expected_score(140.0)) < 1e-12


def test_matchup_variance_ci_point_estimate_matches_bogey():
    rng = np.random.default_rng(1)
    rows = pd.DataFrame({"club": rng.choice(list("ABCD"), 400), "opp": rng.choice(list("WXYZ"), 400),
                         "shortfall": rng.normal(0, 1.2, 400)})
    v = calibrate.matchup_variance_ci(rows, reps=50)
    assert np.allclose((v["sigma2"], v["tau2"]), matchup_variance(rows))
    assert v["tau2_lo"] <= v["tau2"] <= v["tau2_hi"]


def test_cup_factor_zeroes_the_favourites_shortfall_in_each_cup():
    # The favourite is the higher-rated side, 400 Elo up. No draws (c = 0): zero shortfall needs its expected
    # score = its win rate p. League Cup at neutral venues: 400·λ = 400·log10(p / (1 - p)). FA Cup with the
    # favourite away against 400 Elo of home advantage (so the home side is favoured until λ = 1): 400·λ - 400 = 400·log10(p / (1 - p)).
    fa = [(2000, "fa_cup", 1400, 1800, 0, 1, False, False, False)] * 3 + [(2000, "fa_cup", 1400, 1800, 1, 0, False, False, False)]
    lc = [(2000, "league_cup", 1400, 1800, 0, 1, False, False, True)] * 9 + [(2000, "league_cup", 1400, 1800, 1, 0, False, False, True)]
    other = [
        (2000, "playoffs", 1800, 1400, 0, 5, False, False, True),      # play-offs are not fitted
        (2000, "fa_cup", 1800, np.nan, 0, 5, False, True, True),      # nor Meetings v a non-league side
    ]
    m = _rated(fa + lc + other)
    m["c_key"] = calibrate.c_keys(m)
    lam = calibrate.fit_cup_factor(m, {2000: 400.0}, {"fa_cup 2000s": 0.0, "league_cup 2000s": 0.0})
    assert set(lam) == {"fa_cup", "league_cup"}
    assert abs(lam["fa_cup"] - (math.log10(3) + 1)) < 1e-6
    assert abs(lam["league_cup"] - math.log10(9)) < 1e-6
