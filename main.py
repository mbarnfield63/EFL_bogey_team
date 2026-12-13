"""Pipeline: results -> club ids -> ELO -> expected points -> k fit -> page export in site/data/."""

import pandas as pd

from src.bogey import fit_k
from src.clubs import load_clubs, resolve
from src.data import load_matches
from src.elo import run_elo
from src.export import build_export, club_side, write_export
from src.xp import add_xp, fit_draw_const

# ponytail: placeholder k. The empirical Bayes fit finds no matchup effect in post-1993 league data
# (tau^2 <= 0, k infinite). Replace once "What should k be when the data shows no matchup effect?"
# (https://github.com/mbarnfield63/EFL_bogey_team/issues/21) decides.
K_PLACEHOLDER = 20.0
LEAGUES = {1: "Premier League", 2: "Championship", 3: "League One", 4: "League Two"}


def main() -> None:
    m = load_matches()
    print(f"{len(m):,} league matches, {m.date.min():%Y-%m-%d} to {m.date.max():%Y-%m-%d}")
    clubs = load_clubs()
    m["home_id"] = resolve(clubs, "fd", m.home_team, m.season)
    m["away_id"] = resolve(clubs, "fd", m.away_team, m.season)

    # ELO keys on club_id so renamed source names share one rating
    m, _ = run_elo(m.assign(home_team=m.home_id, away_team=m.away_id))
    draw_c = fit_draw_const(m)
    print("draw constants by tier:", {t: round(c, 3) for t, c in draw_c.items()})
    m = add_xp(m, draw_c)

    current = m[m.season == m.season.max()]
    leagues = {c: LEAGUES[t] for t, h, a in zip(current.tier, current.home_id, current.away_id) for c in (h, a)}
    assert len(leagues) == 92, f"expected 92 Clubs in the current season, found {len(leagues)}"

    rows = club_side(m)
    try:
        print(f"fitted k = {fit_k(rows[rows.club.isin(leagues)]):.2f} (not used)")
    except ValueError as e:
        print(f"k fit: {e}")
    k = K_PLACEHOLDER
    print(f"using placeholder k = {k}")
    names = dict(zip(clubs.club_id, clubs.display_name))
    index, files = build_export(m, names, leagues, k, f"{pd.Timestamp.today():%Y-%m-%d}")
    index["k_note"] = "placeholder, see https://github.com/mbarnfield63/EFL_bogey_team/issues/21"
    write_export(index, files)
    print(f"wrote site/data/index.json and {len(files)} club files")


if __name__ == "__main__":
    main()
