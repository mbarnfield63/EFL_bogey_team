# Goal scorer and minute sources for English league Meetings

Research for issue #20. Checked 2026-12-13.

Question: which free sources give goal scorers and goal minutes for English league games (tiers 1-4), for which seasons, and may their data be republished on a public, non-commercial GitHub Pages site whose data is released as CC BY-SA 4.0?

**Answer in short**

- **openfootball (CC0) barely helps.** In the current files, only the 2025-26 Premier League has scorers and minutes, and it has them for every match. Older Premier League scorers are in the repo's git history only: 2019-20 (nearly complete, removed in September 2024) and 2016-17 (85 matches). openfootball has no scorers for tiers 2-4 in any season.
- **Wikipedia club season articles are the only usable source for tiers 2-4.** They are CC BY-SA 4.0, the same licence as the site, so republishing is allowed with attribution and share-alike. Coverage depends on whether volunteers wrote the article for that club and season. It is thin before 2004-05, good from about 2010-11, and nearly complete for League One and League Two from about 2016-17.
- **Nothing else is usable.** ESPN, FBref, 11v11, Transfermarkt and football-data.org were ruled out in #4 (terms or paywall). engsoccerdata and football-data.co.uk carry no scorers. transfermarkt-datasets is scraped from Transfermarkt and covers only the Premier League among English leagues.
- **Joining is easy within a league season.** Each ordered (home, away) pair meets exactly once in a league season, so `(season, tier, home, away)` is a unique key. Check the date as a sanity check, not as part of the key. Team names go through the same Wikipedia-title crosswalk that #16 set up for cups.

## Coverage by source

| Source | Tiers | Seasons with scorers and minutes | Format | Licence | Usable? |
|---|---|---|---|---|---|
| openfootball/england, current files | 1 only | 2025-26 Premier League: all 380 matches | Football.TXT; also JSON via openfootball/football.json (`2025-26/en.1-full.json`) | CC0-1.0 | **Yes**, but it covers one season |
| openfootball/england, git history | 1 only | 2019-20 PL (363 of 380 matches have a scorer line; 359 had goals), at commit `327ba1d^`. 2016-17 PL, first 85 matches, at commit `cd4fe3e` | Football.TXT, older syntax `[Name 23' Name 45+1' (pen.); Name 67']` | CC0-1.0 | Yes, as a one-off backfill from history |
| Wikipedia club season articles (`YYYY–YY <Club> season`) | 1-4 | Varies by club and season. See the table below | Wikitext: `{{Football box collapsible}}` per match (both sides' scorers) or a wikitable (club's own scorers only) | CC BY-SA 4.0 (and GFDL) | **Yes**, with attribution and share-alike |
| engsoccerdata (R package) | 1-4 | None. Columns are Date, Season, home, visitor, FT, hgoal, vgoal, division, tier, totgoal, goaldif, result | R data | GPL (>= 2) | No scorers |
| football-data.co.uk | 1-4 | None. It has score, half-time score, referee, shots, cards, corners and odds | CSV | No stated terms | No scorers |
| transfermarkt-datasets (dcaribou) | 1 only (GB1), plus FA Cup and EFL Cup | 2012-2025 seasons, `game_events` table | CSV / DuckDB | Repo says CC0, but the data is scraped from Transfermarkt, whose terms ban scraping and republishing (#4) | **No** |
| ESPN, FBref, 11v11, Transfermarkt, worldfootball.net, API-Football, football-data.org | various | see #4 | | Terms forbid it, or scorers sit behind a paid tier | **No** (settled in #4) |

## openfootball in detail

- The repo licence is CC0-1.0 (GitHub API, `openfootball/england`). The default branch was last pushed on 2026-12-11.
- We cloned the repo and searched every `.txt` file for goal-minute marks (`\d+'`). Only two current files have them: `2025-26/1-premierleague.txt` and `2025-26/1-premierleague-full.txt`. The second also has lineups, substitutions, cards, venue, attendance and referees (added 2026-07-29 in commit `d0d2da2`). The League One, League Two and Championship files for every season from 2000-01 to 2026-27, and the 1990s and 1880s-90s archive files, have date, teams, full-time score and half-time score only.
- Football.TXT goal syntax (current): a parenthesised line under the match, home scorers then `;` then away scorers, for example `(Hugo EKITIKE 37', Cody GAKPO 49', MOHAMED SALAH 90+4'; Antoine SEMENYO 64', 76')`. Penalties are marked `(p)`. The JSON export has `goals1` and `goals2` lists of `{name, minute, penalty?, owngoal?}`. An own goal is listed under the team that benefited.
- **Check against football-data.co.uk** (`mmz4281/2526/E0.csv`): all 380 openfootball matches joined on ISO date + home + away, using a 10-entry name map. All 380 scores agree, and in every match the number of goal entries equals the score (1,045 goals, 40 flagged as own goals, 77 as penalties).
- History: commit `327ba1d` ("auto-update week 38", 2024-09-17) rewrote the 2019-20 files and dropped the Premier League scorers. The version before it has them. In the 2016-17 file, scorers were added match by match for the first matchdays and then stopped.
- The files do not say where the 2025-26 scorers and lineups came from. The CC0 dedication is the publisher's own statement. Scorer names and minutes are facts, so the risk is low, but we cannot trace the provenance further.
- Team names: openfootball uses its own long forms, and they differ between files: `Chelsea FC`, `Bournemouth` in the full file but `AFC Bournemouth` in the short one, `Brighton & Hove Albion`, `Wolverhampton Wanderers`. football-data.co.uk uses `Chelsea`, `Brighton`, `Wolves`, `Man United`, `Nott'm Forest`. A name map is needed either way.
- Dates: the JSON export gives ISO dates. The full TXT file gives a time with a stated UTC offset (`19:00 UTC+0` for a 20:00 BST kick-off). The dates are UK local dates, so they match football-data.co.uk.

## Wikipedia club season articles in detail

### How many articles exist

We counted pages in the `Category:YYYY–YY <division> by team` subcategories of `Category:English football clubs YYYY–YY season` (MediaWiki API, 2026-12-13). The divisions have 20, 22 or 24 clubs.

| Season | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
|---|---|---|---|---|
| 1992-93 | 22 | 16 | 11 | 8 |
| 1995-96 | 20 | 24 | 8 | 9 |
| 1998-99 | 20 | 24 | 15 | 9 |
| 2001-02 | 20 | 24 | 17 | 10 |
| 2004-05 | 20 | 24 | 15 | 12 |
| 2007-08 | 20 | 24 | 24 | 17 |
| 2010-11 onward (sampled 2010-11, 2013-14, 2016-17, 2019-20, 2022-23, 2024-25, 2025-26) | 20 | 24 | 24 | 24 |

### How many carry scorers with minutes

We read the wikitext of each article in the sampled categories. A throwaway probe found the league section by its heading, then counted football boxes and goal-minute marks (`23'` or `{{goal|23}}`). The probe's labels:

- **box:** at least 30 match boxes with minute marks. Each box has both sides' scorers.
- **table:** at least 30 minute marks but no boxes. A results table with the club's own scorers only.
- **none:** no minutes, or the probe could not find a league section. This is an upper bound on "none": a few articles may use a layout the probe missed (for example, every Port Vale article sampled came out as none).

| Category | Articles | box | table | none |
|---|---|---|---|---|
| 1995-96 Premier League | 20 | 6 | 2 | 12 |
| 1995-96 Third Division (tier 4) | 9 | 2 | 0 | 7 |
| 1998-99 Third Division (tier 4) | 9 | 2 | 0 | 7 |
| 2001-02 Third Division (tier 4) | 10 | 3 | 0 | 7 |
| 2004-05 Premier League | 20 | 12 | 5 | 3 |
| 2004-05 League One | 15 | 3 | 1 | 11 |
| 2004-05 League Two | 12 | 4 | 1 | 7 |
| 2010-11 Championship | 24 | 14 | 4 | 6 |
| 2010-11 League Two | 24 | 13 | 8 | 3 |
| 2016-17 League Two | 24 | 19 | 2 | 3 |
| 2019-20 League One | 24 | 22 | 0 | 2 |
| 2019-20 League Two | 24 | 21 | 2 | 1 |
| 2024-25 League Two | 24 | 23 | 0 | 1 |

A box covers a Meeting for both sides, so a Meeting is covered if either club's article has boxes. Rough share of a tier's league matches with full scorers (assuming boxes are complete): 1995-96 tier 4 about 16% (2 of 24 clubs), 2004-05 League Two about 31%, 2010-11 League Two about 90% (counting matches where both clubs have tables), 2019-20 and 2024-25 League Two about 99-100%.

### Accuracy spot check

We parsed two articles' league boxes and joined them to football-data.co.uk on date + home + away:

- `2010–11 Accrington Stanley F.C. season` (revision 1388261672) against `mmz4281/1011/E3.csv`: all 46 boxes joined, all 46 scores agree, and in all 46 the number of goal minutes per side equals the score.
- `2024–25 Bradford City A.F.C. season` (revision 1388506378) against `mmz4281/2425/E3.csv`: 44 of 46 joined; the other 2 had dates wrapped in templates our crude date reader skipped. All 44 scores agree. One box had no scorers filled in. The other mismatches were our counter, not the data: modern boxes also hold cards (`{{yel|12}}`), missed penalties (`{{penmiss}} {{small|66'}}`) and multi-goal templates (`{{goal|43||53}}`).

### Format notes for a later parser

- Same box templates as the cup articles (#16): `Football box collapsible` / `Footballbox collapsible` / `Football box`. Goals are in `goals1` and `goals2`.
- Goal syntax changes over time. Older articles: plain text, `Devenney 23'<br />Edwards 67'`, sometimes without minutes. Modern articles: one line per player, `*[[Tom Carr (English footballer)|Carr]] {{goal|27}}`. Penalties are `{{goal|19|pen.}}`, several goals are `{{goal|43||53}}`, and own goals are marked "o.g.". The same cell can also hold cards and missed penalties, which must be skipped.
- The player is usually a wikilink with a surname label (`[[...|Carr]]`). The label is what the page shows; the link title gives the full name.
- **The article's own club is often plain text, not a link** (for example `team2 = Bradford City`). Only the opponent is reliably linked. So the club comes from the article title, and the opponent from the wikilink, resolved through redirects as in #16.
- Table-format articles have Date, Opponent, H/A, Result, Scorers and Attendance columns, and list only the club's own scorers. The other side's scorers have to come from the opponent's article, if it exists.
- The date is in `date`, as `{{Start date|...}}`, plain `24 August 2024`, `{{Nowrap|13 Jul 2010}}`, or with a trailing `<ref>`. Strip those as #16 does for cups.
- Each Meeting can appear in two articles (one per club). Prefer a box over a table, and log it when two boxes disagree.
- Volume: about 90 articles per recent season, at roughly 50-120 KB of wikitext each. Ten titles per Action API request (as in #16) gives about 9-10 requests per season. A one-off backfill from 1992-93 is roughly 300 requests. The weekly run only needs the current season.

### Licence

- Wikipedia text is co-licensed under CC BY-SA 4.0 and GFDL (`Wikipedia:Copyrights`). Reuse needs (a) credit, for which a hyperlink or URL to the page is enough, (b) changes and additions licensed under CC BY-SA 4.0 or later, and (c) a licensing notice with a link to <https://creativecommons.org/licenses/by-sa/4.0/> (`Wikipedia:Copyrights`, `Wikipedia:Reusing Wikipedia content`).
- The site already releases its data as CC BY-SA 4.0 and already draws cup results from Wikipedia (#16), so the same "About the data" credit and licence notice covers this too. Credit each club season article used (a link per article, or a list on the About page). Storing the `revid` per article, as #16 does, makes that exact.
- CC BY-SA 4.0 also licenses sui generis database rights, so extracting the facts at scale is covered, not just copying text.

## Joining to football-data.co.uk and engsoccerdata Meetings

- **Key: `(season, tier, home, away)`.** In a league season each club is at home to each other club exactly once, so this key is unique (in a curtailed season such as 2019-20 some pairs never met, which does not break it). It does not depend on the date, which can differ between sources for rearranged matches (#4). Use the date only to flag disagreements. Some articles nest play-off matches under the league heading: skip those boxes, because the play-off pipeline (#16) already covers them.
- **Team names:** football-data.co.uk uses short names (`Man United`, `Sheffield Weds`) and engsoccerdata uses its own (`Manchester United`). Wikipedia names resolve to article titles, as #16 does for cups. openfootball has a third set of names. All of them go through the one `clubs.csv` crosswalk, keyed on the redirect-resolved Wikipedia title (decided in #6 and #16), with one name column per source. The rule that any unmapped name fails the run applies here too.
- **Season:** comes from the article title for Wikipedia (`2010–11 ...`, en dash), from the folder for openfootball (`2025-26/`), and from `Season` (start year) in engsoccerdata.
- **Tier:** comes from the category or division heading for Wikipedia, and from the file name for openfootball (`1-premierleague`).

## Recommendation

- Use openfootball for the 2025-26 Premier League as is, and optionally backfill the 2019-20 Premier League from git history. It is cheap, but it is one tier.
- If scorers for tiers 2-4 are wanted, the only route is a second Wikipedia reader over club season articles. Coverage is good enough to be worth it from about 2010-11, and nearly complete from 2016-17. Before 2004-05 most Meetings would still show only the scoreline.
- Otherwise, league Meetings keep the scoreline plus the match report link, as the ticket's fallback says.

## Needs a human decision

1. **Is a club-season-article reader worth building?** It is a second Wikipedia parser with messier, older formats than the cup articles, and its coverage is uneven. Options: (a) build it for all seasons and show scorers where found; (b) build it only for 2016-17 onward, where coverage is nearly complete, so the panel is consistent; (c) skip it and show scorers only for the openfootball Premier League seasons.
2. **Which player name to show:** the surname label as Wikipedia displays it (`Carr`), or the full name from the link title (`Tom Carr`, after stripping the disambiguation suffix).
3. **Side note for #4 (lineups):** openfootball's 2025-26 Premier League full file now carries CC0 lineups. That is one season, Premier League only, so it does not change the decision to leave lineups out, but it is newer than the #4 research.

## Sources

- openfootball/england repo, licence and history: <https://github.com/openfootball/england> (cloned 2026-12-13, HEAD `6e4993e`). Commits `d0d2da2`, `4f413c4`, `327ba1d`, `cd4fe3e`.
- openfootball/football.json: <https://github.com/openfootball/football.json/blob/master/2025-26/en.1-full.json>
- football-data.co.uk CSVs: <https://www.football-data.co.uk/mmz4281/2526/E0.csv>, `.../1011/E3.csv`, `.../2425/E3.csv`
- engsoccerdata `DESCRIPTION` and `man/england.Rd`: <https://github.com/jalapic/engsoccerdata>
- transfermarkt-datasets `README.md` and `config.yml`: <https://github.com/dcaribou/transfermarkt-datasets>
- MediaWiki Action API (`list=categorymembers`, `prop=revisions`), en.wikipedia.org, 2026-12-13.
- `Wikipedia:Copyrights`: <https://en.wikipedia.org/wiki/Wikipedia:Copyrights>
- `Wikipedia:Reusing Wikipedia content`: <https://en.wikipedia.org/wiki/Wikipedia:Reusing_Wikipedia_content>
- Earlier research: #4 (`research/lineup-sources` branch) and #16 (`research/wikipedia-cup-parsing` branch).
