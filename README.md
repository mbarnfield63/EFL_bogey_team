# EFL Bogey Team

Live at <https://mbarnfield63.github.io/EFL_bogey_team/>, refreshed every Tuesday by `.github/workflows/deploy.yml`.

Finds each of the 92 Premier League and EFL clubs' "bogey team": the opponent it most under-performs against, judged against ELO expectation at the time of each meeting, not just by wins and losses.

Planning is tracked in this repo's issues under the `wayfinder:map` label. Sister project to [EFL_pyramid_elo](https://github.com/mbarnfield63/EFL_pyramid_elo).

## Run

```sh
uv sync
uv run python main.py                     # downloads results, writes site/data/
uv run python main.py --report            # fits and prints the calibration checks, writes nothing
python -m http.server -d site 8000        # then open http://localhost:8000
uv run pytest && node tests/test_page_scores.mjs
```

Raw source files cache in `data/raw/` and the page data lands in `site/data/`. Neither is committed.

## Method

- **ELO**: one rating per club. History starts in 1888-89. Each club enters at the seed of the tier it first plays in (tier 1 1740, tier 2 1580, tier 3 1450, tier 4 1380). K = 20 and a goal-margin multiplier. Home advantage is fitted per decade from league results (from about +150 in the 1890s down to about +45 in the 2020s). At each season boundary, ratings regress 15% toward the seed of the club's tier, once for each season missed when there is a gap (the war years, or seasons out of the league).
- **Cups**: FA Cup proper rounds (from 1888-89), League Cup (from 1960-61), League play-offs (from 1986-87) and EFL Trophy (from 2016-17, without the U21 academy sides) update ratings the same way as league games. The score after extra time counts, a penalty shootout counts as a draw, and neutral venues get no home advantage. A club that played no league game that season gets a fixed non-league rating for that Meeting and is never updated; that rating is fitted so league clubs show zero mean Points shortfall against non-league sides.
- **Expected points**: from the pre-match ratings. The draw probability is `c * 4W(1-W)`, with `c` fitted per league tier and per cup competition in each decade, and expected points = 3 P(win) + P(draw).
- **Points shortfall**: the expected points in one meeting minus the points actually taken (3/1/0). A defeat by a weaker opponent costs more than a defeat by a stronger one.
- **Bogey score**: the total of a club's shortfalls against one opponent, so the points it dropped against that opponent beyond what ELO expected. Only opponents met at least twice count. The page recomputes the score under its date and competition filters.
- **Bogeys are history, not destiny.** Across every club-opponent pair since 1888-89, results against any one opponent do not depart from ELO's expectation by more than chance would give: the spread of each pair's average shortfall is no wider than noise alone produces. So a bogey team tells you where a club has dropped points, not where it will next drop them. This is why the score is a plain total and not an average shrunk toward zero (ADR 0005).

The decisions behind these rules are recorded in `docs/adr/` and in the closed planning issues.

## Data and credits

- League results from 1993-94: [football-data.co.uk](https://www.football-data.co.uk).
- Earlier league results and cup results to 2018-19: [engsoccerdata](https://github.com/jalapic/engsoccerdata), James P. Curley (2016), DOI [10.5281/zenodo.13158](https://doi.org/10.5281/zenodo.13158). Used non-commercially.
- Recent cup and play-off results: Wikipedia contributors, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

The exported page data is licensed CC BY-SA 4.0. The code is MIT.
