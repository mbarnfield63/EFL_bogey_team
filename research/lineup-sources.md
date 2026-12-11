# Lineup sources for English league and cup Meetings

Research for issue #4. Checked 2026-12-11.

Question: which free, scriptable source gives starting lineups and substitutes (ideally scorers, cards, attendance) for tiers 1-4 and cups, and may we republish it on a public static GitHub Pages site?

**Answer: none is usable for republishing.** Two sources cover League One and League Two lineups well enough: the ESPN JSON API and FBref. Both forbid this use in their terms. The sources that do allow republishing (openfootball, StatsBomb open data) have no lower-tier lineups. The Meeting detail panel should show score, date and ELO change, plus the attendance and card counts that football-data.co.uk already provides where it has them (see "Fallback" below).

## Coverage, access and terms

| Source | Lineups for tiers 1-4 | Earliest season with lineups (checked) | Cups | Access | Rate limit | May we republish on a public site? |
|---|---|---|---|---|---|---|
| ESPN site API (`site.api.espn.com`) | Yes: XIs, subs, goals, subs and cards as `keyEvents`, attendance, venue | Tier 4: 2001-02 (full XIs; sample below). 2005-06 sample had only 9 and 8 starters, so some old matches are incomplete | Slugs exist (`eng.fa`, `eng.league_cup`), not checked | Unauthenticated JSON, no key. Also wrapped by `soccerdata.ESPN` | None published | **No.** Disney ToS bans automated extraction and redistribution |
| FBref (Sports Reference), incl. `soccerdata.FBref` | Yes: match reports with lineups and events | League Two player match logs link to match reports from at least 2015-16. Earlier seasons not checked (site blocked our fetches) | FA Cup / EFL Cup pages exist, not checked | HTML scraping. FBref is behind a CAPTCHA, so `soccerdata` now drives a real browser, and its open issue #967 (Aug 2026) says even that fails with "CAPTCHA detected" | 10 req/min for FBref (bot-traffic page). Breaking it blocks you for a day. `soccerdata` waits 7 s between requests | **No.** Data-use page: do not "create websites or tools based on data you scrape" |
| Transfermarkt | Yes: match reports with lineups | Not checked (site refuses automated fetches) | Yes | HTML scraping | Not published | **No.** Terms ban bots and screen scraping. Reprinting even part of the content needs written consent |
| 11v11 (AFS) | Yes: lineups incl. unused subs (League Two 2006 match found) | Probably back to the 1990s or earlier; not checked (fetches return 403) | Yes | HTML scraping | Not published | **No.** "no copying, redistribution, retransmission, publication"; personal use only |
| worldfootball.net | Some | Not checked (fetch returned HTTP 402) | Yes | HTML scraping | Not published | Not checked; assume no |
| BBC Sport | Recent seasons only | Not checked | Yes | HTML scraping | Not published | Not checked; assume no |
| API-Football (api-sports) | Lineups endpoint exists | The free plan reportedly gives only a few past seasons (third-party claim: 2022-2024) | Yes | REST API with a key | Free plan: 100 requests/day | Terms page refused our fetch. Free seasons are too few to matter |
| football-data.org | Not on the free plan: lineups, scorers and bookings need the paid "Deep Data" tier (EUR 29/month) | n/a | Free plan has 12 competitions incl. the Championship. League One/Two and cups not free | REST API with a key | Free plan: 10 calls/min | No licence statement found |
| openfootball/england | **No lineups.** Results only (date, teams, FT and HT score) | n/a (results 2000-01 on) | FA Cup and EFL Cup results files | Plain text on GitHub | n/a | **Yes**, CC0 |
| StatsBomb open data | Yes, full event data | Only the 2003-04 and 2015-16 Premier League (plus the WSL). No EFL | No | JSON on GitHub | n/a | Yes, for research, if StatsBomb is credited and its logo shown. Far too little coverage |

## Evidence

- **ESPN**: we made four unauthenticated requests on 2026-12-11.
  - The tier-4 scoreboard for 2002-04-20 returned 12 events, and 2004-04-17 also returned 12. Both are labelled "English League Two" (ESPN uses that name for older seasons too).
  - Event 24417 (Exeter v Hartlepool, 2002-04-20): 16 players per side, 11 starters each, attendance 3595. Its `keyEvents` include goals, a missed penalty and substitutions.
  - Event 186074 (Notts County 1-1 Rochdale, 2006-04-22): 16 players per side, but only 9 and 8 flagged as starters. Attendance 4413, Meadow Lane.
  - Terms: Disney Terms of Use §2.B(x) bans access "using a robot, spider, script, or other automated means" and "data mining or web scraping or otherwise compiling ... any collection of data". §2.A grants "no right to reproduce, distribute, communicate to the public". §2.B(viii) and §3.H ban commercial use. <https://disneytermsofuse.com/english/>
- **FBref**:
  - Opta withdrew FBref's advanced stats on 2026-01-20: xG, progressive passing and other advanced stats were removed. Basic results and scoring stats stayed. Sports Reference's soccer data now comes from Data Sports Group (DSG). Sources: Awful Announcing; Sports Reference FAQ "Data Sources and Coverage".
  - Our sibling project WC26_elo (`src/data.py`) used `sd.FBref(...).read_schedule()` for WC 2026. That worked, but FBref published no xG for that competition. It never used `read_lineup`.
  - `soccerdata` v2026.43.0 (2026-10-19) still has `read_lineup(match_id)` and `read_events(match_id)`. Its FBref reader sets `rate_limit = 7` and raises "CAPTCHA detected" on blocks. `ENG-Championship`, `ENG-League One` and `ENG-League Two` are not built in; you add them through `league_dict.json`.
  - Data use: <https://www.sports-reference.com/data_use.html> says "you should not create websites or tools based on data you scrape from Sports Reference or any of our sites". It also says "facts cannot be copyrighted, so you are free to reuse facts found on this site in accordance with copyright laws". Copying facts by hand is therefore allowed, but building a site from scraped data is not.
  - Bot policy: <https://www.sports-reference.com/bot-traffic.html> gives 10 requests/min for FBref and Stathead. Older copies said 20/min.
  - We read these terms pages through search-result extracts, because direct fetches return 403.
- **11v11**: terms at <https://www.11v11.com/terms-and-conditions/>: "You may download information from the Site for your own personal use only", and "no copying, redistribution, retransmission, publication or commercial exploitation of downloaded material".
- **football-data.org**: plan details at <https://www.football-data.org/pricing> and <https://www.football-data.org/coverage>.
- **openfootball**: from the GitHub API, the repo licence is CC0-1.0. The file `2024-25/4-league2.txt` holds fixtures and scores only.
- **StatsBomb**: England entries in `data/competitions.json`. Terms in the README: "please state the data source as StatsBomb and use our logo".
- **Transfermarkt**: no first-party page was reachable, so this row rests on secondary sources: a quoted clause, "not permitted to access or copy the Digital Content using bots, spiders, screen scraping", and the German imprint, which requires prior written consent for reproduction "auch auszugsweise" (even in part). Treat this row as lower confidence.
- **API-Football**: the pricing, terms and docs pages all return 403. The 100 requests/day figure comes from search extracts of its pricing page and its own beginner guide. The free-season window is a third-party claim.

## Joining to the football-data.co.uk results table

- football-data.co.uk rows have no match ID. The key is `Date` + `HomeTeam` + `AwayTeam`, using its own short names ("Man United", "Sheffield Weds").
- ESPN: fetch `.../soccer/eng.N/scoreboard?dates=YYYYMMDD` once per match date and tier. Then match on `(date, home, away)` through a team-name mapping table, and keep ESPN's numeric `event` id. Every source needs a name map from football-data.co.uk names to its own names. Build it once for all clubs that appear (more than 92, since Opponents include former league clubs).
- FBref: match IDs are 8-hex strings taken from the schedule page (`game_id` in `soccerdata`). The join works the same way, through `read_schedule()` on date + teams.
- Date caveat: postponed or rearranged matches can carry a different date in each source. Match on teams + season first, then on the nearest date.

## Fallback the panel can use now (no new source)

football-data.co.uk's own notes list `Attendance`, `Referee`, `HY/AY` (yellow cards) and `HR/AR` (red cards) "where available". Its data credits other sources, but the page states no redistribution terms. So the Meeting panel can show score, date, ELO change, and cards/attendance where those columns exist, with no extra source and no scraping. Notes: <https://www.football-data.co.uk/notes.txt>

## Recommendation

No free source is usable. Ship the Meeting panel with score, date and ELO change, plus the cards and attendance from the football-data.co.uk columns where present.

- ESPN's API is the best technical fit: tiers 1-4 from 2001-02, lineups, events and attendance, no key, JSON. Its terms forbid both the scraping and the republishing, though.
- FBref's terms explicitly forbid building a website from scraped data, and its CAPTCHA now blocks `soccerdata` anyway.

If lineups become a must-have later, the realistic routes are:

- ask Sports Reference or ESPN for permission,
- pay for a licensed API (e.g. football-data.org Deep Data, EUR 29/month: check its redistribution terms first), or
- show an outbound link per Meeting instead of the data, which republishes nothing. Build it from date + teams, for example a web-search link. Collecting ESPN or FBref IDs for deep links would mean scraping again.
