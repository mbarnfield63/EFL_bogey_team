"""
Tier-seeded ELO for the English pyramid. Ported from EFL_pyramid_elo.

A club enters at the seed of the tier it first plays in (1888 founders tier 1,
then tiers 2-4 as they appear in 1892, 1920 and 1958). At each season boundary
a club's rating regresses toward the seed of the tier it plays in, once per
season missed when there is a gap (war years, or seasons out of the league).

Cup Meetings update ratings with the same K, but their expectation multiplies
the rating gap by a factor per competition (ADR 0006). A side that plays no
league game that season (a non-league club) gets the fixed non-league rating of
the era for that Meeting and is never updated. Home advantage is set per era
(decade); neutral venues get none. src/calibrate.py fits all three on every run.
"""

import pandas as pd

SEEDS = {1: 1740.0, 2: 1580.0, 3: 1450.0, 4: 1380.0}  # hand-tuned: promoted/relegated clubs show ~0 vs_elo bias
K = 20.0
HOME_ADV = 65.0  # starting value; calibrate.fit replaces it with one value per era
REGRESS = 0.15  # weight on tier seed at each season boundary
NON_LEAGUE = 1250.0  # starting value; calibrate.fit sets one per era so v non-league Meetings show zero mean shortfall


def era(season):
    """Decade of the season's start year; 1888-89 and 1889-90 join the 1890s."""
    return max(season // 10 * 10, 1890)


def expected_score(elo_diff: float) -> float:
    return 1.0 / (1.0 + 10.0 ** (-elo_diff / 400.0))


def _mov_multiplier(goal_diff: int) -> float:
    """1-goal win = 1.0, 2-goal = 1.5, 3+ = (11+N)/8 (same as WC26)."""
    if goal_diff <= 1:
        return 1.0
    if goal_diff == 2:
        return 1.5
    return (11 + goal_diff) / 8.0


def expected_home(home_elo: float, away_elo: float, neutral: bool = False, home_adv: float = HOME_ADV,
                  factor: float = 1.0) -> float:
    """factor scales the rating gap only: the cup factor of the competition, 1 in the league."""
    return expected_score(factor * (home_elo - away_elo) + (0.0 if neutral else home_adv))


def run_elo(matches: pd.DataFrame, home_adv: dict | None = None, non_league: dict | None = None,
            cup_factor: dict | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    matches: sorted by date, with season, tier, home_team, away_team, home_goals, away_goals,
             and optionally comp (default league) and neutral (default False).
    home_adv: era -> home advantage; an era not given gets HOME_ADV.
    non_league: era -> fixed rating of a side with no league game that season; an era not given gets NON_LEAGUE.
    cup_factor: comp -> factor on the rating gap in the expectation; a comp not given (league) gets 1.

    Returns (matches, starts):
      matches: input plus home_elo, away_elo (pre-match), w_roll (home expected
               score incl. home adv), home_delta (home rating change; away is -home_delta)
               and home_nl/away_nl (side had the fixed non-league rating, so no change).
      starts:  (season, club, tier, start_elo).
    """
    ratings: dict[str, float] = {}
    last_season: dict[str, int] = {}
    start_rows = []
    cols = {c: [] for c in ["home_elo", "away_elo", "w_roll", "home_delta", "home_nl", "away_nl"]}
    if "comp" not in matches:
        matches = matches.assign(comp="league")
    if "neutral" not in matches:
        matches = matches.assign(neutral=False)

    for season, g in matches.groupby("season", sort=True):
        ha = (home_adv or {}).get(era(season), HOME_ADV)
        nl = (non_league or {}).get(era(season), NON_LEAGUE)
        tier_of = {}
        lg = g[g["comp"] == "league"]
        for t, h, a in zip(lg["tier"], lg["home_team"], lg["away_team"]):
            tier_of[h] = tier_of[a] = int(t)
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
            h_nl, a_nl = h not in tier_of, a not in tier_of
            h_elo = nl if h_nl else ratings[h]
            a_elo = nl if a_nl else ratings[a]
            w = expected_home(h_elo, a_elo, bool(row.neutral), ha, (cup_factor or {}).get(row.comp, 1.0))
            gd = row.home_goals - row.away_goals  # after extra time; a shootout is a draw
            result = 1.0 if gd > 0 else 0.5 if gd == 0 else 0.0
            delta = K * _mov_multiplier(abs(gd)) * (result - w)
            if not h_nl:
                ratings[h] += delta
            if not a_nl:
                ratings[a] -= delta
            for c, v in zip(cols, (h_elo, a_elo, w, delta, h_nl, a_nl)):
                cols[c].append(v)

    # groupby(season) preserves the date-sorted order within each season, and
    # seasons never overlap in date, so the appended columns line up with `matches`.
    return matches.assign(**cols), pd.DataFrame(start_rows, columns=["season", "club", "tier", "start_elo"])
