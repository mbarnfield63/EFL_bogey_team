import pandas as pd

from src.bogey import bogey_scores


def _meetings(rows):
    return pd.DataFrame(rows, columns=["club", "opp", "date", "shortfall"]).assign(date=lambda d: pd.to_datetime(d["date"]))


def test_bogey_score_is_total_shortfall_with_min_two_meetings_and_tie_breaks():
    m = _meetings([
        ("a", "b", "2001-01-01", 1.0), ("a", "b", "2002-01-01", 2.0),        # total 3.0
        ("a", "e", "2001-01-01", 1.5), ("a", "e", "2003-01-01", 1.5),        # 3.0, more recent than b
        ("a", "c", "2001-01-01", 0.5), ("a", "c", "2002-01-01", 0.5),
        ("a", "c", "2003-01-01", 0.5), ("a", "c", "2004-01-01", 0.5),        # 2.0
        ("a", "d", "2001-01-01", 3.0),                                       # one Meeting: not a candidate
        ("x", "a", "2001-01-01", -1.0), ("x", "a", "2002-01-01", -1.0),      # other club, ranked separately
    ])
    s = bogey_scores(m)
    a = s[s.club == "a"]
    assert list(a.opp) == ["e", "b", "c"]
    assert list(a.n) == [2, 2, 4]
    assert a.score.round(6).tolist() == [3.0, 3.0, 2.0]
    assert s[s.club == "x"].score.tolist() == [-2.0]


def _synthetic(sigma, tau, pairs=4000, seed=1):
    import numpy as np
    rng = np.random.default_rng(seed)
    rows = []
    for p in range(pairs):
        effect, n = rng.normal(0, tau), int(rng.integers(2, 12))
        rows += [("c", f"o{p}", "2000-01-01", effect + rng.normal(0, sigma)) for _ in range(n)]
    return _meetings(rows)


def test_matchup_variance_recovers_noise_and_matchup_effect():
    from src.bogey import matchup_variance
    sigma2, tau2 = matchup_variance(_synthetic(sigma=1.0, tau=0.5))
    assert 0.95 < sigma2 < 1.05 and 0.21 < tau2 < 0.29


def test_matchup_variance_goes_negative_when_spread_is_all_noise():
    from src.bogey import matchup_variance
    # every pair has the same mean: tau^2 = 0 - sigma^2 / n = -2 / 2
    sigma2, tau2 = matchup_variance(_meetings([("c", f"o{p}", "2000-01-01", x) for p in range(50) for x in (1.0, -1.0)]))
    assert sigma2 == 2.0 and tau2 == -1.0


def test_python_matches_the_fixture_the_page_check_uses():
    import json
    from pathlib import Path
    fx = json.loads((Path(__file__).parent / "fixture_meetings.json").read_text())
    m = pd.DataFrame(fx["meetings"]).assign(club="a", date=lambda d: pd.to_datetime(d["date"]))
    s = bogey_scores(m)
    assert [[o, n, round(x, 6)] for o, n, x in zip(s.opp, s.n, s.score)] == fx["expected"]
