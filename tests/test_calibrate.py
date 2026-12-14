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


def test_non_league_rating_zeroes_the_mean_shortfall():
    m = _rated([
        (2000, "fa_cup", 1400, np.nan, 2, 0, False, True, False),
        (2000, "fa_cup", np.nan, 1450, 1, 1, True, False, False),
        (2000, "fa_cup", 1380, np.nan, 0, 1, False, True, True),
    ])
    m["c_key"] = calibrate.c_keys(m)
    k = {"home_adv": {2000: 50.0}, "non_league": None, "draw_c": {"fa_cup 2000s": 0.3}}
    k["non_league"] = calibrate.fit_non_league(m, k["home_adv"], k["draw_c"])
    assert abs(calibrate.non_league_fit(m, k).loc["all", "mean"]) < 1e-9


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
