"""
Bogey score: a Club's total Points shortfall against one Opponent, for Opponents
met at least MIN_MEETINGS times (ADR 0005). Ties: more Meetings first, then the
most recent Meeting.
"""

import pandas as pd

MIN_MEETINGS = 2


def bogey_scores(meetings: pd.DataFrame) -> pd.DataFrame:
    """meetings: one row per Meeting from the Club's side (club, opp, date, shortfall).
    Returns (club, opp, n, total, score, last), best bogey first within each club."""
    g = meetings.groupby(["club", "opp"]).agg(
        n=("shortfall", "size"), total=("shortfall", "sum"), last=("date", "max")
    ).reset_index()
    g = g[g.n >= MIN_MEETINGS].assign(score=lambda d: d.total)
    return g.sort_values(["club", "score", "n", "last"], ascending=[True, False, False, False], ignore_index=True)


def matchup_variance(meetings: pd.DataFrame) -> tuple[float, float]:
    """(sigma^2, tau^2) over all Club-Opponent pairs with MIN_MEETINGS+, recorded for the write-up (ADR 0005).
    sigma^2: pooled within-pair variance of the per-Meeting shortfall.
    tau^2: variance of pair means minus their average sampling variance sigma^2 / n.
    tau^2 at or below zero means no lasting matchup effect beyond chance."""
    g = meetings.groupby(["club", "opp"])["shortfall"]
    stats = pd.DataFrame({"n": g.size(), "mean": g.mean(), "var": g.var(ddof=1)})
    stats = stats[stats.n >= MIN_MEETINGS]
    sigma2 = ((stats.n - 1) * stats["var"]).sum() / (stats.n - 1).sum()
    tau2 = stats["mean"].var(ddof=1) - (sigma2 / stats.n).mean()
    return float(sigma2), float(tau2)
