"""Pipeline: results -> club ids -> ELO -> expected points -> page export in site/data/."""

import pandas as pd

from src.bogey import matchup_variance
from src.clubs import load_clubs, resolve
from src.data import load_cups, load_matches
from src.elo import run_elo
from src.export import build_export, club_side, write_export
from src.xp import add_xp, fit_draw_const

LEAGUES = {1: "Premier League", 2: "Championship", 3: "League One", 4: "League Two"}


def main() -> None:
    league = load_matches().assign(comp="league", neutral=False)
    cups = load_cups()
    print(f"{len(league):,} league and {len(cups):,} cup matches, {league.date.min():%Y-%m-%d} to {league.date.max():%Y-%m-%d}")
    m = pd.concat([league, cups], ignore_index=True).sort_values("date", kind="stable", ignore_index=True)
    clubs = load_clubs()
    for side in ("home", "away"):
        m[f"{side}_id"] = pd.concat(
            [resolve(clubs, src, g[f"{side}_team"], g.season) for src, g in m.groupby("source")]
        )

    # ELO keys on club_id so renamed source names share one rating
    m, _ = run_elo(m.assign(home_team=m.home_id, away_team=m.away_id))
    # draw constant per league tier and per cup competition
    m["c_key"] = m.comp.where(m.comp != "league", "tier " + m.tier.astype("Int64").astype(str))
    draw_c = fit_draw_const(m, by="c_key")
    print("draw constants:", {k: round(c, 3) for k, c in draw_c.items()})
    m = add_xp(m, draw_c, by="c_key")

    current = m[(m.season == m.season.max()) & (m.comp == "league")]
    leagues = {c: LEAGUES[t] for t, h, a in zip(current.tier, current.home_id, current.away_id) for c in (h, a)}
    assert len(leagues) == 92, f"expected 92 Clubs in the current season, found {len(leagues)}"

    rows = club_side(m)
    sigma2, tau2 = matchup_variance(rows[rows.club.isin(leagues)])
    print(f"matchup variance: sigma^2 = {sigma2:.3f} per Meeting, tau^2 = {tau2:.4f} (<= 0: no lasting matchup effect)")
    names = dict(zip(clubs.club_id, clubs.display_name))
    index, files = build_export(m, names, leagues, f"{pd.Timestamp.today():%Y-%m-%d}")
    write_export(index, files)
    print(f"wrote site/data/index.json and {len(files)} club files")


if __name__ == "__main__":
    main()
