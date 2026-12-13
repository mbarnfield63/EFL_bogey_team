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
    assert s[(2001, "N")] == elo.SEEDS[elo.ENTRY_TIER]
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
