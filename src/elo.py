"""
Tier-seeded ELO for the English pyramid. Ported from EFL_pyramid_elo.

Every club starts at its tier's seed in the first season. Clubs first seen
later enter at the lowest-tier seed (promoted from non-league). At each season
boundary a club's rating regresses toward the seed of the tier it plays in.
"""

from collections import defaultdict

import pandas as pd

SEEDS = {1: 1740.0, 2: 1580.0, 3: 1450.0, 4: 1380.0}  # hand-tuned: promoted/relegated clubs show ~0 vs_elo bias
ENTRY_TIER = 4
K = 20.0
HOME_ADV = 65.0
REGRESS = 0.15  # weight on tier seed at each season boundary


def expected_score(elo_diff: float) -> float:
    return 1.0 / (1.0 + 10.0 ** (-elo_diff / 400.0))


def _mov_multiplier(goal_diff: int) -> float:
    """1-goal win = 1.0, 2-goal = 1.5, 3+ = (11+N)/8 (same as WC26)."""
    if goal_diff <= 1:
        return 1.0
    if goal_diff == 2:
        return 1.5
    return (11 + goal_diff) / 8.0


def expected_home(home_elo: float, away_elo: float) -> float:
    return expected_score(home_elo - away_elo + HOME_ADV)


def run_elo(matches: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    matches: sorted by date, with season, tier, home_team, away_team, home_goals, away_goals.

    Returns (matches, starts):
      matches: input plus home_elo, away_elo (pre-match), w_roll (home expected
               score incl. home adv) and home_delta (home rating change; away is -home_delta).
      starts:  (season, club, tier, start_elo).
    """
    ratings: dict[str, float] = {}
    first = matches["season"].min()
    start_rows = []
    cols = {c: [] for c in ["home_elo", "away_elo", "w_roll", "home_delta"]}

    for season, g in matches.groupby("season", sort=True):
        tier_of = defaultdict(lambda: ENTRY_TIER)
        for t, h, a in zip(g["tier"], g["home_team"], g["away_team"]):
            tier_of[h] = tier_of[a] = t
        for club, tier in tier_of.items():
            if season == first:
                r = SEEDS[tier]
            elif club in ratings:
                r = (1 - REGRESS) * ratings[club] + REGRESS * SEEDS[tier]
            else:
                r = SEEDS[ENTRY_TIER]
            ratings[club] = r
            start_rows.append((season, club, tier, r))

        for row in g.itertuples(index=False):
            h, a = row.home_team, row.away_team
            h_elo, a_elo = ratings[h], ratings[a]
            w = expected_home(h_elo, a_elo)
            gd = row.home_goals - row.away_goals
            result = 1.0 if gd > 0 else 0.5 if gd == 0 else 0.0
            delta = K * _mov_multiplier(abs(gd)) * (result - w)
            ratings[h] += delta
            ratings[a] -= delta
            for c, v in zip(cols, (h_elo, a_elo, w, delta)):
                cols[c].append(v)

    # groupby(season) preserves the date-sorted order within each season, and
    # seasons never overlap in date, so the appended columns line up with `matches`.
    return matches.assign(**cols), pd.DataFrame(start_rows, columns=["season", "club", "tier", "start_elo"])
