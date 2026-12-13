"""
Expected points from ELO. Ported from EFL_pyramid_elo (rolling ratings only).

Draw model: P(draw) = c * 4W(1-W), c fitted per tier. Win/loss split keeps the
expected score at W: P(home) = W - P(draw)/2, P(away) = 1 - W - P(draw)/2.
"""

import pandas as pd


def fit_draw_const(m: pd.DataFrame) -> dict[int, float]:
    """Per-tier c = observed draw rate / mean of 4W(1-W)."""
    shape = 4 * m["w_roll"] * (1 - m["w_roll"])
    draw = m["home_goals"] == m["away_goals"]
    return (draw.groupby(m["tier"]).mean() / shape.groupby(m["tier"]).mean()).to_dict()


def draw_probs(w: pd.Series, c: pd.Series) -> tuple[pd.Series, pd.Series, pd.Series]:
    d = c * 4 * w * (1 - w)
    return w - d / 2, d, 1 - w - d / 2


def add_xp(m: pd.DataFrame, c_by_tier: dict[int, float]) -> pd.DataFrame:
    """Adds expected points per side from pre-match ratings: xp_h, xp_a."""
    h, d, a = draw_probs(m["w_roll"], m["tier"].map(c_by_tier))
    return m.assign(xp_h=3 * h + d, xp_a=3 * a + d)
