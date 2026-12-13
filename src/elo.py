"""
Tier-seeded ELO for the English pyramid. Ported from EFL_pyramid_elo.

A club enters at the seed of the tier it first plays in (1888 founders tier 1,
then tiers 2-4 as they appear in 1892, 1920 and 1958). At each season boundary
a club's rating regresses toward the seed of the tier it plays in, once per
season missed when there is a gap (war years, or seasons out of the league).
"""

import pandas as pd

SEEDS = {1: 1740.0, 2: 1580.0, 3: 1450.0, 4: 1380.0}  # hand-tuned: promoted/relegated clubs show ~0 vs_elo bias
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
    last_season: dict[str, int] = {}
    start_rows = []
    cols = {c: [] for c in ["home_elo", "away_elo", "w_roll", "home_delta"]}

    for season, g in matches.groupby("season", sort=True):
        tier_of = {}
        for t, h, a in zip(g["tier"], g["home_team"], g["away_team"]):
            tier_of[h] = tier_of[a] = t
        for club, tier in tier_of.items():
            if club in ratings:
                # 1915-19 (four seasons missed) leaves 0.85^4 of the gap to the seed
                n = max(1, season - last_season[club] - 1)
                r = SEEDS[tier] + (ratings[club] - SEEDS[tier]) * (1 - REGRESS) ** n
            else:
                r = SEEDS[tier]
            ratings[club] = r
            last_season[club] = season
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
