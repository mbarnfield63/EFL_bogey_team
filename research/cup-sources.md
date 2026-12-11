# Which free sources give English cup results, and how far back?

Research for issue #3. Checked 2026-12-11. All coverage figures below come from downloading the data and counting rows, unless marked *unverified*.

## Recommendation

| Competition | Recommended source | Seasons | Why |
|---|---|---|---|
| FA Cup | **engsoccerdata** `facup` to 2018-19, then **Wikipedia** season articles from 2019-20 | 1871-72 to 2026-27 (in progress) | engsoccerdata is the only bulk file that goes back to 1871. Wikipedia is the only free source that reaches 2026-27. |
| League Cup | **engsoccerdata** `leaguecup` to 2018-19, then **Wikipedia** from 2019-20 | 1960-61 to 2026-27 (in progress) | Same reasons. engsoccerdata has no extra-time or penalty data for this cup (see Gaps). |
| EFL Trophy (all names) | **Wikipedia** from 2016-17. Older seasons only if worth the extra parsing: RSSSF 1983-84 to 2009-10, Wikipedia tables 2010-11 to 2015-16 | 2016-17 to 2026-27 cheap; 1983-84 to 2015-16 costly | No bulk dataset holds this cup at all. |
| EFL play-offs | **Wikipedia** play-off articles, all seasons | 1986-87 to 2025-26 | The articles use the same match template back to at least 1988. engsoccerdata `englandplayoffs` stops at 2015-16 for League play-offs. |

**openfootball/england** (CC0) is the best-formatted source: one score string carries the 90-minute, extra-time and penalty scores. But it holds only FA Cup and League Cup for 2018-19 to 2024-25, so use it to cross-check, not as the main source.

## Per-competition coverage

| Source | FA Cup | League Cup | EFL Trophy | Play-offs | Reaches 2025-26? | 2026-27? |
|---|---|---|---|---|---|---|
| engsoccerdata (`facup`, `leaguecup`, `englandplayoffs`) | 1871-72 to 2018-19 (no seasons 1915-19, 1939-45: no competition) | 1960-61 to 2018-19, every season | none | League play-offs 1986-87 to 2015-16; also 1890s test matches; non-league play-offs to 2018-19 | no | no |
| openfootball/england | 2018-19 to 2024-25 | 2018-19 to 2024-25 | none | 2023-24 only (`rsssf/eng2024-playoffs.txt`) | no | no |
| footballcsv/england | 2018-19 only (`eng.cup.csv`) | none | none | none | no | no |
| transfermarkt-datasets (`games`, ids FAC / CGB) | 2012-13 to 2025-26, but the 2025-26 final is missing (last game 2026-04-26) | 2022-23, part of 2023-24 (60 games), 2025-26 only | none | none | partly | no (frozen at 2026-07-06) |
| Wikipedia season articles | uniform match boxes from 2012-13; older seasons are mostly wikitables | uniform from 2012-13; older seasons mixed and sometimes partial | uniform from 2016-17; tables before that, back to 1983-84 | uniform match boxes back to at least 1988 | yes | yes, updated live |
| RSSSF | per-season pages (`tablese/engYYYY.html`), e.g. 1995-96, 2018-19, 2024-25, 2025-26 | same pages; full 1960-1996 history page | full results 1983-84 to 1999-2000, 2002-03 to 2009-10 (`engassmembcupNN.html`); finals only after that | in the per-season pages | yes (updated 14 Jun 2026) | no |
| fbref, worldfootball.net, 11v11 | not tested: all three return a Cloudflare challenge (HTTP 403) to a scripted request | | | | | |
| football-data.org API | paid tier only (`TIER_TWO`) | paid tier only (`TIER_THREE`) | not offered | not offered | | |
| football-data.co.uk | no cups (known) | | | | | |

### Row counts behind the table

- engsoccerdata `facup`: 17,080 rows. Recent seasons have 141-156 matches each, which matches the proper rounds (R1 to final) plus replays. `leaguecup`: 7,495 rows, exactly 93 per season from 2007 to 2018. `englandplayoffs`: 764 rows; divisions `2`/`3`/`4` run from Season 1986 to 2015.
- openfootball: FA Cup 150/156/123/136/144/149/123 matches for 2018-19 to 2024-25. League Cup has 93 every season, except 91 in 2020-21. The 2025-26 folder holds league files only.
- transfermarkt-datasets FA Cup: 122-156 games per season from 2012 to 2025.
- Wikipedia match-box counts: 2025-26 FA Cup 122, EFL Cup 92, EFL Trophy 126. In progress for 2026-27: FA Cup 92, EFL Cup 88, Trophy 112. Play-offs: 12 to 19 boxes per season.

## Fields

| Field | engsoccerdata | openfootball | Wikipedia (match box) | transfermarkt | RSSSF |
|---|---|---|---|---|---|
| Date | `Date`; play-offs mix ISO dates with integer day counts (e.g. `15825`) | yes | `date=` | `date` | `[Mon dd]` headers, sometimes mistyped (`[Mov 7]`) |
| Round | `round`; codes are mixed: `1`..`6`, `s`, `f`, and spelled out for 2018-19 | section headers | section headings | `round` (e.g. "First Round Replay") | headers |
| Replay / leg | `tie`: initial/replay/replay2-4/leg1/leg2; League Cup also has `leg` | replays sit under the same round with home and away swapped, no flag | heading or note | in the `round` text | yes |
| Venue | `Venue`: about 5% filled in `facup` | none | `stadium=` on every box | `stadium` | rarely |
| Neutral flag | `neutral` = yes (FA Cup 499 rows, play-offs 393) | none | none; infer from stadium | none | sometimes `[at X]` |
| 90-min score | no; `FT` is the final score after extra time | yes: `(90min, HT)` | no (could be rebuilt from goal minutes) | no | no |
| Extra time | `aet` = yes in FA Cup and play-offs; **League Cup `aet` is empty in every row** | `a.e.t.` | `aet=yes` | no | `[aet]` |
| Penalties | play-offs: `pen` flag and text in `pens` (e.g. `5-4 Torquay United`). **FA Cup and League Cup `pen`/`pens` are empty in every row** | `4-2 pen.` | `penaltyscore=` | **added into the goals**: Arsenal v Man Utd, 12 Jan 2025 (1-1 aet, 3-5 pens), is stored as 4-6 | `[aet, 3-1 pen]` |
| Attendance | yes | no | yes | yes | sometimes |
| Club naming | normalised names (`teamnames` table) | short names with suffixes ("Barnsley FC") | wikilinks to the club article, a stable join key | numeric `club_id` plus name | free text |

## Non-league opponents and replays

- **FA Cup:** every source covers the proper rounds (R1 onward), which include non-league clubs. For example, engsoccerdata 2018-19 includes Haringey Borough, Aldershot Town and Bromley, and transfermarkt 2024-25 includes Tamworth and Rushall Olympic. The 92 enter no earlier than R1, so no source needs the qualifying rounds. Edge case: before promotion, some of today's 92 played in qualifying rounds, possibly against each other, and only Wikipedia or the FA covers that.
- **Replays:** engsoccerdata flags them (`tie`). openfootball, Wikipedia and RSSSF list them under their round. FA Cup replays were scrapped from R1 in 2024-25, and the R1 2024-25 count of 123 confirms this.
- **League Cup:** EFL clubs only, plus Premier League clubs, so no non-league opponents.
- **EFL Trophy:** opponents include National League clubs in some eras. Since 2016-17 they also include Premier League and Championship academy (U21) sides. Wikipedia links those to separate articles, e.g. `[[Chelsea F.C. Under-21s|...]]`. The project must drop them or keep them apart from the senior club.
- **Play-offs:** engsoccerdata also holds National League and step-7/8 play-offs to 2018-19, which only matter if a Meeting between two of today's 92 happened outside the League.

## Access and licence

| Source | Access | Licence / terms |
|---|---|---|
| engsoccerdata | `.rda` in `data/` and raw CSV in `data-raw/` on GitHub, readable without R (pyreadr) | Package `DESCRIPTION`: `License: GPL (>= 2)`. No separate data licence. **Cup tables were last updated in 2019** (`facup` 2019-08-05, `leaguecup` 2019-08-19, `englandplayoffs` 2019-12-13), though the repo itself was still active in Feb 2026. |
| openfootball/england | raw text files on GitHub, Football.TXT format | `LICENSE.md`: CC0 1.0 (public domain) |
| Wikipedia | `index.php?title=…&action=raw` gives wikitext. In testing, `api.php` returned HTTP 429 after about 10 quick calls; `action=raw` with a 2 s pause worked. Send a descriptive User-Agent. | CC BY-SA 4.0: attribute, and share-alike applies if the derived data is republished |
| RSSSF | static HTML/plain text per season | Page footer: "You are free to copy this document in whole or part provided that proper acknowledgement is given to the author. All rights reserved." |
| transfermarkt-datasets | CSV/DuckDB on R2, also on Kaggle | CC0. **Frozen:** the README and Discussion #383 say updates stopped in July 2026, with no restart date |
| fbref / worldfootball.net / 11v11 | blocked by Cloudflare for scripts | terms not checked (pages also blocked) |
| football-data.org | API key | FA Cup and League Cup are on paid tiers; no Trophy |
| API-Football | *unverified*: the pricing page returned 403 | |

## Gaps and risks

1. **Recency.** No bulk dataset reaches 2026-27, and only Wikipedia does. For 2019-20 onward, Wikipedia (or RSSSF up to 2025-26) is the only free source that covers all four competitions.
2. **League Cup shootouts before 2019.** engsoccerdata records drawn ties (e.g. the 2019 final, 0-0) with no extra-time flag and no shootout winner. If shootouts count as draws for ELO (eloratings.net's convention), this costs little. If the winner matters, backfill from RSSSF (`engleagcuphistfull.html`, 1960-1996) and the Wikipedia articles.
3. **No 90-minute score** except in openfootball. If Meetings should be judged on 90 minutes, only 2018-19 to 2024-25 has it directly; elsewhere it would have to be rebuilt from goal minutes.
4. **EFL Trophy before 2016-17** needs custom parsing of heterogeneous wikitables, or of hand-typed RSSSF text (with typos such as "Gropup 2"), and RSSSF lacks 2000-01 and 2001-02. Trophy Meetings are lower-stakes and often fielded weakened sides, so the parent may choose to start the Trophy at 2016-17 or drop it.
5. **Wikipedia is user-edited.** Cross-check the overlap with openfootball (2018-19 to 2024-25) and with engsoccerdata (2012-13 to 2018-19) before trusting it.
6. **Team-name mapping** differs in every source. Wikipedia wikilinks are the cleanest key.

## Sources

- engsoccerdata: https://github.com/jalapic/engsoccerdata (`DESCRIPTION`, `data/facup.rda`, `data/leaguecup.rda`, `data/englandplayoffs.rda`, `data-raw/*.csv`; commit history per file)
- openfootball/england: https://github.com/openfootball/england (`LICENSE.md`, `YYYY-YY/facup.txt`, `YYYY-YY/eflcup.txt`, `rsssf/`)
- footballcsv/england: https://github.com/footballcsv/england
- transfermarkt-datasets: https://github.com/dcaribou/transfermarkt-datasets (`config.yml`, README, Discussion #383); data https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/games.csv.gz
- Wikipedia articles, e.g. https://en.wikipedia.org/wiki/2025%E2%80%9326_EFL_Trophy, https://en.wikipedia.org/wiki/2026%E2%80%9327_FA_Cup, https://en.wikipedia.org/wiki/2025_EFL_play-offs, https://en.wikipedia.org/wiki/1988_Football_League_play-offs, https://en.wikipedia.org/wiki/2012%E2%80%9313_Football_League_Trophy; licence https://en.wikipedia.org/wiki/Wikipedia:Copyrights
- RSSSF: https://www.rsssf.org/tablese/eng2026.html, https://www.rsssf.org/tablese/eng96.html, https://www.rsssf.org/tablese/engassmembcuphist.html, https://www.rsssf.org/tablese/engassmembcup90.html, https://www.rsssf.org/tablese/engleagcuphistfull.html
- football-data.org competition list: https://api.football-data.org/v4/competitions
