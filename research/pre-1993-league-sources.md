# Free sources for English league results before 1993-94

Research for issue #2. Checked 2026-12-11. Every number below comes from files I downloaded and profiled, unless it is marked as coming from a source's own docs.

## Recommendation

**Use `data-raw/england.csv` from [jalapic/engsoccerdata](https://github.com/jalapic/engsoccerdata) for seasons 1888-89 to 1992-93, and keep football-data.co.uk from 1993-94 on.**

- It is the only free, scriptable source I found with every league match in tiers 1-4 back to 1888-89. It is one CSV of 208,028 rows that you get with one `curl`. No scraping is needed.
- It agrees closely with football-data.co.uk where the two overlap. In 1993-94 to 2024-25 (2022-23 excluded) all 62,836 matches pair up one to one, 18 scores differ and 3 dates differ (details below).
- Its pre-1993 data also matches the RSSSF league tables. For 1900-01, 1930-31, 1960-61, 1975-76 and 1985-86 I rebuilt played/for/against from the match rows, and every club whose name matched agreed exactly.
- No other candidate gives match-level results for the years needed under usable terms. See the comparison table.

## Candidates compared

| Source | Pre-1993 match results | Tiers | Format / access | Licence / terms | Verdict |
|---|---|---|---|---|---|
| **jalapic/engsoccerdata** `data-raw/england.csv` | 1888-89 to 1992-93, complete except war gaps | 1-4 (all tiers that existed) | CSV on GitHub raw, 15 MB; also `.rda` in the R package | `DESCRIPTION`: `License: GPL (>= 2)`. README: "Free to use for non-commerical use ... please note the source". No LICENSE file (the GitHub API reports `license: null`). | **Use** |
| openfootball/england (CC0) | Only 1888-89 to 1892-93 (`archive/1880s`, `archive/1890s`), then 1992-93 PL | 1-2 | Football.TXT text files on GitHub | CC0-1.0 | Too thin |
| footballcsv/england (also `en-england`) (CC0) | None. Starts at 1992-93 (`1990s/1992-93/eng.1.csv` only) | 1 | CSV on GitHub | CC0-1.0 | No pre-1993 data |
| footballcsv/cache.footballdata | None. Starts at 1993-94 (a mirror of football-data.co.uk) | 1-4 | CSV | CC0-1.0 (the repo) | Same as current data |
| RSSSF `rsssf.org/engpaul/FLA/` (Stuart Jackson) | **League tables only**, 1888-89 onward, no match results | all FL | Fixed-width text inside HTML, one page per season | "(C) Copyright RSSSF 1999/2026" | Useful only to validate |
| 11v11.com (AFS) | Has results, but only as HTML pages | all | Scrape | T&Cs: "You may download information from the Site for your own personal use only ... no copying, redistribution ... without our express permission" | Terms rule it out |
| worldfootball.net | Has results, but only as HTML pages | all | Scrape. Plain `curl` gets a Cloudflare challenge (HTTP 403). | robots.txt: `Content-Signal: search=yes,ai-train=no,use=reference`. Blocks ClaudeBot, GPTBot and others. | Not scriptable, terms unclear |

engsoccerdata's own README lists its sources as footballcsv, Wikipedia, RSSSF, ESPN, statto, 11v11, worldfootball.net, football-data.co.uk and footballwebpages. It is therefore a compilation of the same sites, and **its 1993+ rows are not independent of football-data.co.uk**. The overlap check catches typos and mapping errors. It does not provide a second, independent source.

## engsoccerdata `england.csv` in detail

URL: `https://raw.githubusercontent.com/jalapic/engsoccerdata/master/data-raw/england.csv`. I profiled the file at the repo state of 2026-02-08 (last push), package v0.1.8. `data/england.rda` has the same 208,028 rows.

### Fields

`Date, Season, home, visitor, FT, hgoal, vgoal, division, tier, totgoal, goaldif, result`

- `Date` is an ISO `YYYY-MM-DD` string. No row has a null or unparseable date. Every row's date falls in `Season` or `Season+1`.
- `Season` is the **start year** (1993 = 1993-94). This matches football-data.co.uk's `9394` folder.
- `division` has mixed types: values `1`, `2`, `3`, `4`, `3N`, `3S` appear as both int and str. Read it as a string.
- `tier` is 1-4. Third Division North and South (1921-22 to 1957-58) are both tier 3.
- There is **no venue, neutral flag or attendance** for league games. Treat the home side as the host.
- Internal consistency holds on every row. `FT` always equals `hgoal-vgoal`, `result` (H/D/A) always matches the goals, and there are no self-matches and no duplicate (Season, home, visitor, division) keys.

### Coverage (matches per season and tier)

| Seasons | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
|---|---|---|---|---|
| 1888-89 to 1891-92 | 132-182 | - | - | - |
| 1892-93 to 1914-15 | 240-380 | 132-380 | - | - |
| 1919-20 | 462 | 462 | - | - |
| 1920-21 | 462 | 462 | 462 | - |
| 1921-22 to 1938-39 | 462 | 462 | 842-924 (3N+3S) | - |
| 1946-47 to 1957-58 | 462 | 462 | 924-1104 (3N+3S) | - |
| 1958-59 to 1992-93 | 380-462 | 462-552 | 552 | 462-552 |

Gaps: 1915-16 to 1918-19 and 1939-40 to 1945-46 (wartime; no Football League). The abandoned 1939-40 season is in a separate `england1939` dataset. Count it as expunged.

Anomalous counts, each explained:

- 1931-32 tier 3: 894 games. Wigan Borough resigned mid-season. Their 6 played games are labelled `division = "3"`, not `"3N"`, which is a small labelling inconsistency.
- 1961-62 tier 4: 539 games. Accrington Stanley resigned, and their played games are **kept** (the README says so). The official record expunged them.
- 1973-74 tier 4: 551 games. Scunthorpe v Exeter was never played (Exeter did not turn up), so this is correct.
- 1991-92 tier 4: 462 games. Aldershot were expelled and their record expunged, leaving 22 teams.

These mid-season dropouts are real results. Whether to keep them is a decision for the ELO model, not a data error.

### Overlap with football-data.co.uk (cross-check)

I compared seasons 1993-94 to 2024-25, E0-E3 against tiers 1-4, joining on (Season, home, visitor) after mapping names through `teamnames.csv`:

- All 128 football-data files matched, and every engsoccerdata match paired with exactly one football-data match (62,836 matched).
- **2022-23 is missing from engsoccerdata `england.csv` entirely** (Season 2022 has 0 rows), even though the README says the data runs to 2024-25. This does not matter if you keep football-data for 1993+.
- There are 18 score disagreements, concentrated in 1993-94 to 1996-97 (16 of 18). There is 1 in 1999-2000 (Rochdale v Hartlepool, fd 0-0, esd 2-0) and 1 in 2012-13 (Portsmouth v Shrewsbury, fd 2-1, esd 3-1). One pair is a home/away swap: 1994-95 Swindon v WBA, where fd has 5-2 and 0-0 and esd has the reverse fixtures. I did not establish which source is right.
- There are 3 date disagreements, all in 1994-95 tier 2.
- Football-data quirk: some 1990s files have ragged rows. Reading them with `on_bad_lines='skip'` silently drops 32 rows from 1993-94 E1. Read them with `usecols` instead.

### Pre-1993 validation against RSSSF tables

For 1900-01, 1930-31, 1960-61, 1975-76 and 1985-86 (tiers 1-2, plus tier 4 for 1975-76) I recomputed P/F/A per club from `england.csv` and compared them with the RSSSF FLA tables. Every club whose name matched agreed exactly. The only misses came from my naive name matcher ("Queen'S Park Rangers", "Bournemouth"), not from the data. This is a spot check, not a full audit. The author's README for the European leagues says "I have not yet completed all final checks of the data". The England README makes no such caveat.

### Club-name spellings

engsoccerdata uses **current names applied backwards** for a continuing club. The README says: "Team Names used in the file are those that are currently used: e.g. Small Heath are Birmingham City, Ardwick are Manchester City". Verified examples:

- `Birmingham City` from 1892 (covers Small Heath and Birmingham).
- `Arsenal` from 1893 (covers Woolwich Arsenal).
- `Manchester United` from 1892 (covers Newton Heath). `Manchester City` from 1892 (covers Ardwick).
- `Leyton Orient` from 1905 (covers Clapton Orient and Orient).
- `Coventry City`, `Stoke City`, `Hull City` and others: one name throughout.

Separate lineages are kept apart, and some of the splits are surprising:

- `Wimbledon` (1977-2003), `Milton Keynes Dons` (2004+) and `AFC Wimbledon` (2011+) are three distinct names. MK Dons is not merged with Wimbledon, and AFC Wimbledon is not merged with either.
- **`Accrington` (2006+) is the modern Accrington Stanley.** `Accrington Stanley` (1921-1961) is the old club and `Accrington F.C.` (1888-1892) an earlier one (README: "The modern Accrington Stanley are 'Accrington'"). Map this explicitly, because football-data calls the modern club "Accrington".
- `Leeds City` (1905-1919) and `Leeds United` (1920+); `Wigan Borough` (1921-1931) and `Wigan Athletic` (1978+).
- `South Shields` (1919-1929) and `Gateshead` (1930-1959) are the same club after it moved, but they appear under two names.
- `Burton Swifts`, `Burton Wanderers` and `Burton United` are separate from `Burton Albion`. `New Brighton Tower` is separate from `New Brighton`, and `Middlesbrough Ironopolis` from `Middlesbrough`. `Rotherham Town` and `Rotherham County` are separate from `Rotherham United`.
- **Merged lineages:** `Aldershot` covers both Aldershot FC (1932-1991) and Aldershot Town (2008-2012), and `Newport County` spans the 1989 reformation.

`data-raw/teamnames.csv` (columns `country, name, name_other, most_recent`; 1,443 rows) is a crosswalk from variant spellings to canonical names. It covers every football-data E0-E3 team spelling from 1993-94 to 2024-25 (0 unmapped in my run), for example "Nott'm Forest" and the old names ("Small Heath", "Woolwich A", "Clapton Ornt.", "Orient", "Ardwick", "Newton Heath"). Quirks:

- `name_other` is ambiguous for "Accrington", "Cambridge" and "Hayes" (it maps to more than one `name`).
- One canonical value has a typo: "Cambridge" maps to `Cambrdige United`.

Map football-data names with an explicit table and resolve those ambiguities by season.

### Related files in the same repo (optional)

- `englandplayoffs.csv` (764 rows). Test matches from 1892-93 and play-offs. It has `Venue` and `neutral` columns. Not regular league games.
- `deductions.csv` (45 rows). Points deductions. Not needed for match-level ELO.
- `facup.csv` and `leaguecup.csv`. The README says cup data stops in 2017. Relevant only if Meetings include cups.

## Facts later decisions depend on

1. **Start season.** League data can begin in 1888-89. Tier 2 exists from 1892-93, tier 3 from 1920-21 and tier 4 from 1958-59. Clubs that entered later simply have no earlier rows.
2. **Join point.** Use engsoccerdata for `Season <= 1992` and football-data.co.uk for 1993+. Do not rely on engsoccerdata after 1993: it is missing 2022-23 and is partly derived from football-data anyway.
3. **Licence.** GPL-2+ per the package DESCRIPTION, plus an informal README request ("free to use for non-commercial use", cite James P. Curley, DOI 10.5281/zenodo.13158). Do not commit the raw file (`data/raw/` is already gitignored). Fetch it in a script and credit the source in the README.
4. **Name mapping.** Name mapping is needed across the join. engsoccerdata names are modern for continuing clubs, while football-data uses short forms. Watch for `Accrington`, `Milton Keynes Dons` / `Wimbledon` / `AFC Wimbledon`, and South Shields/Gateshead.
5. **Mid-season withdrawals.** Some withdrawn clubs' games are present (Leeds City 1919, Wigan Borough 1931, Accrington Stanley 1961). Decide whether to keep them.
