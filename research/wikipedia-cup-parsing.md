# How should the pipeline read cup results from Wikipedia?

Research for issue #16. Covers the FA Cup and EFL Cup from 2019-20, the EFL Trophy from 2016-17 and the EFL play-offs from 2017 (the 2016-17 season), as settled in #3, #7 and #10. Everything below was checked on 2026-12-12 against the live MediaWiki API, the current revisions of 37 season articles and 51 final articles, and the policy pages cited at the end. A throwaway parsing probe was used to test the approach; it is not pipeline code and is not committed.

## Answer in short

- **Endpoint:** the Action API, `action=query&prop=revisions&rvprop=ids|timestamp|content&rvslots=main&redirects=1&formatversion=2&maxlag=5`, with up to 10 titles per request. Read **wikitext**, not rendered HTML and not `action=raw`. The whole 2016-17 to 2026-27 history is 88 pages (4.5 MB). It takes 9 requests.
- **Parse** the wikitext with `mwparserfromhell` (MIT, pure Python). Walk the top-level nodes of each article. Track the heading path. Take every football box template, and follow `{{:Title}}` transclusions into the final articles' `<onlyinclude>` block.
- **The templates are stable.** All 3,315 boxes use one of four spellings that resolve to two Lua modules, with the same parameter names from 2016-17 to 2026-27 in all four competitions. What does change between seasons is the **section headings** (round names) and where the **final** lives. Those two are where the parser needs care.
- **Teams** are keyed by the first wikilink in `team1` and `team2`. The link title is resolved through redirects with one API call per 50 titles. **U21 academy sides** are the resolved titles that match `Under-21s|Under-23s|Academy|Reserves|Development Squad|EDS`. There are exactly 16 a season, only in the Trophy. The `U21` or `(ACA)` text in the same cell agrees every time.
- **Politeness:** a User-Agent with a contact URL, requests one at a time, gzip, `maxlag=5`, honour `Retry-After`, then fail the run. A compliant User-Agent gets 200 requests a minute. The weekly run needs 1 to 9 requests.
- **openfootball check:** in the overlap (FA Cup and EFL Cup, 2019-20 to 2024-25), 1,379 matches pair up. Every score and every extra-time flag agrees. The only real disagreement is one penalty score missing on Wikipedia. Run this once as a test over the frozen overlap, not weekly: openfootball has no cup files after 2024-25.

## 1. Which endpoint

| Option | Verdict |
|---|---|
| **Action API, `prop=revisions` wikitext** | **Use this.** It returns template parameters by name (`score`, `aet`, `penaltyscore`), which is exactly what the pipeline needs. Titles can be batched (`titles=A\|B\|C`), as API:Etiquette asks. `redirects=1` survives article moves. The `revid` comes back too, so every run records exactly which revision it read. |
| Rendered HTML (`/wiki/Title` or REST `/page/html`) | Do not use. The cells are display strings built by the module, such as `2–2 (a.e.t.)` followed by `(5–4 p)` on a new line. Parsing those means re-deriving what the wikitext states directly, and the output changes when the module is edited (Module:Football box was last changed in June 2026). The Robot policy also says not to use the Action API for HTML. |
| `index.php?action=raw` | Works (#3 used it), but it is one page per request, gives no `revid`, and is an `index.php` URL with query parameters, which the Robot policy's website rules discourage for crawling. The 429s seen in #3 are explained by the rate-limit table (see section 6), not by the API. |
| `action=parse` | Not needed. Expanding templates server-side costs more and gives back HTML. |

Batching: with `rvprop=content` the API caps results at 50 revisions (API help for `prop=revisions`). The real limit is response size: 10 season articles come to about 1.2 MB. The client must follow `continue` if the server splits a batch. In testing, batches of 10 never needed it.

## 2. Which articles

One article per competition per season holds every round the project needs. The final usually sits in its own article and is transcluded into the season article.

| Competition | Season article | Rounds inside | Final |
|---|---|---|---|
| FA Cup | `2019–20 FA Cup` … `2026–27 FA Cup` (en dash) | First round proper to semi-finals, with replays. The qualifying rounds are in a separate article, which is not needed. | `{{:2020 FA Cup final}}` … in every season |
| EFL Cup | `2019–20 EFL Cup` … | All rounds, including the 2025-26 preliminary round and the North/South sections | `{{:2020 EFL Cup Final}}` … |
| EFL Trophy | `2016–17 EFL Trophy` … | Group stage (16 groups of 6 matches) and knockout rounds | `{{:2017 EFL Trophy Final}}` … |
| EFL play-offs | `2017 EFL play-offs` … `2026 EFL play-offs` (named for the year of the final) | Semi-finals, both legs, for each division | 2017: inline in the article. 2018 on: `{{:2018 EFL Championship play-off final}}` and the League One and League Two finals. |

The titles follow a fixed pattern, so the pipeline can build them from the season. Always send `redirects=1`. Fail if a title comes back `missing`. 18 of the 51 transclusion targets are redirects (`… Final` to `… final`), so the final titles must be resolved the same way.

The final articles mark the box with `<onlyinclude>…</onlyinclude>`. Up to 2022 it is a `{{Football box}}`. From 2023 it is `{{#invoke:football box|main …}}`, which calls the same module with the same parameters.

## 3. Are the templates consistent?

Yes. All 3,315 boxes across the 37 season articles and 51 final articles use one of these:

| Name in wikitext | Resolves to | Where |
|---|---|---|
| `Football box collapsible` | `Module:Football box collapsible` | Nearly all cup rounds |
| `Footballbox collapsible` | redirect to the above | 2022-23 FA Cup (92 boxes), one in 2019-20 EFL Cup |
| `Football box` | `Module:Football box` | Play-off semi-finals, EFL Cup semi-finals, finals up to 2022 |
| `Footballbox` | redirect to the above | Some play-off seasons (2018, 2023, 2025) |
| `#invoke:football box\|main` | `Module:Football box` directly | Finals from 2023 |

Template names should be matched case-insensitively, with `_` treated as a space. Parameter use across all boxes in the season articles (3,264):

| Parameter | Boxes | Notes |
|---|---|---|
| `date`, `time`, `team1`, `team2`, `score`, `stadium` | 3,264 (all) | |
| `location` | 3,015 | Town. Not needed. |
| `penaltyscore` | 888 (496 filled) | |
| `round` | 585 | Only used to mark replays (`''Replay''`, 95 times) and once `''Re-Match''`. The round itself is never stored here. |
| `aet` | 274 (164 filled) | |
| `score1`, `score2` | 27, 28 | 2019 and 2020 play-offs. These override `score` (see below). |
| `result`, `bg`, `id`, `note`, `event`, `class` | various | Display only. Ignore. |

## 4. Field mapping

| Meeting field | Read from | Rule |
|---|---|---|
| Competition, season | Article title | |
| Round | Heading path | See section 4.1 |
| Replay | `round` parameter | Contains "replay" (case-insensitive). 92 played replays found. |
| Date | `date` | Either `{{Start date\|2016\|8\|30\|df=y}}` (897 boxes) or plain `13 May 2017` (the rest). Strip `<ref>`, `{{efn}}` and `{{refn}}` first. Day-month-year text always. No year guessing is needed, because Wikipedia gives full dates. (openfootball does not, and its July and August 2020 games are easy to misdate.) |
| Home team, away team | First wikilink in `team1`, `team2` | Use the link **title**, not the label. The cell can also contain `'''bold'''` (winner), `(3)`, `(L1)` or `(ACA)` tier tags, `{{nowrap}}`, `*`, and `{{efn}}` notes. `mwparserfromhell`'s `filter_wikilinks()` finds the link through all of these. `team1` is the home side. At neutral finals the order is arbitrary and can differ from other sources. |
| Goals | `score1`/`score2` if either is set, else `score` | This is what both modules do (`if args['score1'] or args['score2']`). Then strip wikilinks (`[[Tyne–Wear derby\|0–3]]`), references and footnotes, decode HTML entities (`2&ndash;3`), and read `(\d+)\s*[–\-−]\s*(\d+)`. The score is **after extra time** and **excludes** shootout goals, which is the same convention as engsoccerdata `FT` and #7. |
| Extra time | `aet` | **True if the value is non-empty**, whatever it says. Both modules work this way (`if args['aet']`, `a ~= ''`), so the page shows "a.e.t." for `aet=No` too. The one `aet=No` box (Barnsley 5-4 Barrow, 2021-22) did go to extra time according to openfootball. Seen values: `yes`, `y`, `Yes`, `No`. |
| Penalty shoot-out | `penaltyscore` | Same score regex (one uses a hyphen). It is often present **without** `aet`: 258 Trophy and 164 EFL Cup ties went straight to penalties after 90 minutes (Trophy group stage, and early EFL Cup rounds). So never infer extra time from penalties. #7 counts a shoot-out as a draw, so penalties do not affect ratings. Store them anyway for display. |
| Venue | `stadium` | Strip links, giving `Wembley Stadium, London` or `Valley Parade`. It is free text, so it is used for display only. #7 sets neutral venues by round rule, not from this field. |

### Rows that are not Meetings

Skip a box, and log it, when after stripping:

- `score` is empty and `score1`/`score2` are absent. These are fixtures not yet played (41 boxes, all future 2026-27 fixtures).
- `score` contains `w/o`, `walkover`, `void` or `bye`, or no `N–N` at all. There were 7 cases: 3 EFL Cup walkovers, 2 FA Cup voids, 1 FA Cup walkover and 1 FA Cup bye.

### 4.1 Rounds from headings

Wikipedia stores the round only as section headings, and these are the least stable part of the articles:

- FA Cup: `First round proper` up to 2022-23, `First round` from 2023-24.
- EFL Cup: `First round > Northern section`, a `Preliminary round` from 2025-26, and `Semi-finals > Summary` in 2022-23.
- Trophy: `Round 2`/`Round 3` up to 2021-22, `Round of 32`/`Round of 16` from 2022-23, `Round 4` meaning quarter-finals in 2017-18. The group and knockout sections are nested under different parents in different years (`Group stage`, `Competition format`, `Group stage and Knockout rounds`).
- Play-offs: `Championship > Championship semi-finals`, `… Semi-Finals`, `Semi-finals > First leg`, plain `League One` (2021), and inline finals in 2017.

#7 only needs three things from the round: is it a final, is it an FA Cup semi-final, and is it a replay. So classify the **deepest heading** that matches a keyword, and fail on anything that matches nothing:

- `final` but not `semi` or `quarter`: **final**. Transcluded boxes are always finals.
- `semi`: **semi-final**. In a play-off article, any box that is not in a final section is a semi-final leg, which covers the bare `League One` heading in 2021.
- `quarter`, `round of N`, `round N`, `first`…`fifth round`, `preliminary`, `group`: other rounds. Keep a normalised label for display.

Play-off division comes from the top-level heading (`Championship`, `League One`, `League Two`), or from the final's article title.

## 5. Teams and U21 academy sides

**Keying.** The boxes link to 272 distinct titles. After redirect resolution there are 234 articles. That is 38 redirects, such as `Bradford City F.C.` → `Bradford City A.F.C.`, `Sunderland F.C.` → `Sunderland A.F.C.`, and `Rochdale A.F.C` (missing full stop). Resolve every title with `action=query&redirects=1&titles=…` (50 per call), then key `clubs.csv` on the **resolved** title, as #6 decided. Store the resolved title, not the raw link. One link points at the wrong article: `[[Barnsley]]`, the town, appears once in the Trophy. The #6 rule that any unmapped name fails the run catches this. The fix is either a `clubs.csv` row mapping the town title to Barnsley or an edit on Wikipedia.

**Academy sides.** 29 academy articles appear, all only in the EFL Trophy. Their link titles have been renamed many times. For example, `Chelsea F.C. Development Squad and Academy`, `… Under-21s and Academy` and `… Under-23s and Academy` all redirect to `Chelsea F.C. Academy`, and `Manchester City F.C. EDS and Academy` redirects to `… Under-21s and Academy`. After redirect resolution, a regex on the title, `Under-2[13]s|Academy|Reserves|Development Squad|EDS`, finds **exactly 16 academy sides in every Trophy season from 2016-17 to 2026-27**. In every one of those cells, the visible text test (`U21`, `U23`, `EDS` or `(ACA)`) gives the same answer as the title test. Recommended rule: drop the match if the resolved title matches the regex, and fail if the title test and the text test ever disagree. No senior club article title matches the regex (it was checked against all 205 non-academy titles).

**Non-league clubs.** About 100 non-league clubs appear, mostly in FA Cup rounds 1 and 2 (for example Alvechurch, Cray Valley Paper Mills, Sholing). Some ties have non-league clubs on both sides. Those are not Meetings for any Club, so they can be dropped before the crosswalk runs, using league membership in that season. Otherwise every one of these clubs needs a `clubs.csv` row.

## 6. Rate limits, User-Agent and caching

**What the policies say:**

- A User-Agent is required. It must identify the client and give **contact information** (an email, a URL, or `User:` on a wiki), in the form `client/version (contact) library/version`. Generic agents such as `python-requests/x` or `curl` "may be blocked", and requests without a proper agent get HTTP 403 (User-Agent policy). Including "bot" in the string is encouraged.
- 2026 rate limits, per minute: **10** for "requests with no identifying characteristics other than IP address", **200** for "unauthenticated bot requests with a compliant User-Agent header". The page notes that these limits are new in 2026 and "subject to experimentation and change" (Wikimedia APIs/Rate limits). The 429 seen in #3 after about 10 quick calls matches the unidentified tier.
- Action API, unauthenticated: one request at a time, below 5 requests a second. If a request takes more than 1 second to serve, wait 5 seconds. Batch where you can (Robot policy). Send requests in series, use `maxlag` for non-interactive jobs, use gzip, and cache (API:Etiquette).
- On 429 or 503, honour `Retry-After`. Without that header, wait at least 5 seconds or back off exponentially (Rate limits page; Robot policy).

**Recommended client behaviour:**

- `User-Agent: EFL-bogey-team-pipeline/<version> (<public repo URL>) python-urllib/<version>`, or similar. The contact part is a decision for the owner (see "Needs a human decision").
- One request at a time, `Accept-Encoding: gzip`, `maxlag=5`, and a 1-second pause between requests.
- On 429 or 503: wait for `Retry-After` (or 5 seconds), retry at most twice, then fail the run. This fits #10's rule that a failed source fails the run and publishes nothing.

**Request budget:** the full history (37 season articles + 51 final articles) is 9 content requests plus about 6 redirect-resolution requests. The weekly run refreshes only the current season's 4 articles and any new finals: 1 or 2 requests. That is well under 200 a minute, so even a full rebuild after a cache miss is cheap.

**Caching:** store each page's wikitext with its `revid` and timestamp in the `actions/cache` raw folder (#10). Treat past seasons as frozen. Later edits to them are mostly corrections, so a manual "refetch all" run is enough to pick those up. Log the `revid` for every article used, so a published export can be traced to exact revisions (useful for CC BY-SA attribution and for chasing vandalism).

## 7. The openfootball cross-check

openfootball/england (CC0) has `facup.txt` and `eflcup.txt` for 2018-19 to 2024-25, and no cup files for 2025-26 or 2026-27 (directory listing, 2026-12-12). The Wikipedia overlap is therefore **2019-20 to 2024-25, FA Cup and EFL Cup only**. There is no Trophy and no play-offs, apart from one RSSSF play-off file for 2023-24.

Score formats in openfootball: `5-4 a.e.t. (4-4, 2-0)`, `2-4 pen. (2-2, 1-1)` (straight to penalties: shoot-out, then the 90-minute score), `4-3 pen. 1-1 a.e.t. (…)`, `[cancelled]` and `[awarded]`. Team names are short forms such as `Barnsley FC` and `Halifax Town`.

Probe result, pairing on competition, date and fuzzy team names:

| Outcome | Count |
|---|---|
| Matches paired | 1,379 |
| Score disagreements | 0 |
| Extra-time disagreements | 0 |
| Penalty disagreements | 1: Preston 2-2 Hull, 2019-20 EFL Cup. Wikipedia lists both sides' kicks (`penalties1`/`penalties2`, 5-4) but leaves `penaltyscore` empty. |
| Walkovers (Wikipedia `w/o`, openfootball `[cancelled]`/`[awarded]`) | 3, consistent |
| Played but overturned | 1: Horsham 0-3 Barnsley, 2023-24 FA Cup replay. openfootball has the on-pitch result. Wikipedia shows "Walkover" because Barnsley were expelled. |
| Home/away swapped at a neutral final | 1: 2021 EFL Cup final |
| Probe artefacts | 3 games from July and August 2020 that the probe's season-year guess put in 2019 (a probe bug, not a source error) |

Recommendation: make this a **one-off test** over the frozen overlap, not a weekly step. Pair rows on competition, date and an unordered pair of team names, matched fuzzily or through `clubs.csv` rows with `source=openfootball`. Compare goals as an unordered pair, so neutral finals do not count as mismatches. Compare extra time and penalties too. The test should pass with the known exceptions listed in a small allow-list. It shows the parser reads Wikipedia correctly. It says nothing about seasons after 2024-25, which have no second source (see section 8).

A cheap extra check: when `penaltyscore` is empty but `penalties1`/`penalties2` are filled, count `{{pengoal}}` per side. This recovers the Preston-Hull case. It is optional, because shoot-outs do not affect ratings.

## 8. What breaks it

Ordered by how likely each is. Each has a guard that makes the run fail loudly rather than publish wrong data.

1. **Heading changes and new formats.** Round names have changed in every competition (section 4.1), and new rounds appear (the 2025-26 EFL Cup preliminary round). Guard: fail on any heading the round classifier cannot place, and on any finished season without exactly one final (three for the play-offs).
2. **Finals moving.** Finals have already moved from inline (2017 play-offs) to transcluded articles, and from `{{Football box}}` to `{{#invoke:football box|main}}` inside `<onlyinclude>`. A switch to `{{#section-h:}}` or `{{#lst:}}`, or dropping `<onlyinclude>`, would silently lose finals. The finals guard in point 1 catches it.
3. **Template drift.** A new name or redirect for the box, or a season article converted to `#invoke`. Guard: match the known names, and fail if any article has zero boxes or fewer boxes than its cached copy.
4. **Bad or new team links.** Links to the wrong article (`[[Barnsley]]`), renamed club or academy articles, and new non-league opponents. Redirect resolution handles renames. The #6 rule that any unmapped title fails handles the rest. Expect a few manual `clubs.csv` additions each FA Cup season.
5. **Data-entry quirks.** `aet=No`, a missing `penaltyscore`, a hyphen instead of an en dash, `&ndash;`, scores wrapped in links, `score1`/`score2` instead of `score`, footnotes inside dates and scores. All of these are handled by the rules in section 4.
6. **Live edits and vandalism in the current season.** No second source exists from 2025-26 on. The guards catch malformed edits, not plausible wrong scores. Logging the `revid` makes any later correction traceable. Accept this as the cost of using the only live free source, as #3 did.
7. **Rate-limit policy changes.** The 2026 limits are marked experimental. A plain or default User-Agent drops the run to 10 requests a minute. GitHub Actions runners share cloud IP addresses. Guard: a compliant User-Agent, a tiny request budget, and fail on repeated 429s.
8. **Article renames.** A sponsor name in a title, or a renamed competition. `redirects=1` follows moves. A title that comes back `missing` fails the run.

## Needs a human decision

- **User-Agent contact.** Wikimedia policy requires contact information: a URL or email. The obvious choice is the public repo URL, but it names the owner's GitHub account. The owner should choose what goes in.
- **A played match whose result was overturned.** Horsham 0-3 Barnsley (2023-24 FA Cup replay) was played, then Barnsley were expelled and Wikipedia shows a walkover. This research recommends dropping it, following Wikipedia, because the result did not stand. The two voided matches (Exeter v Bradford 2021-22, Forest Green v Scarborough 2023-24) are clear drops, because their replays are in the data. It is one match either way.

## Sources

- MediaWiki, API:Etiquette: https://www.mediawiki.org/wiki/API:Etiquette
- Wikimedia Foundation User-Agent Policy: https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy
- Wikimedia APIs/Rate limits (2026 limits table): https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits
- Wikimedia Robot policy: https://wikitech.wikimedia.org/wiki/Robot_policy
- API help for `prop=revisions` (the 50-revision content limit, `rvslots`): https://en.wikipedia.org/w/api.php?action=help&modules=query%2Brevisions
- API:Revisions and API:Parsing wikitext: https://www.mediawiki.org/wiki/API:Revisions, https://www.mediawiki.org/wiki/API:Parsing_wikitext
- Template and module source (how `aet`, `score1`/`score2` and `penaltyscore` are read): https://en.wikipedia.org/wiki/Module:Football_box (rev 1357916207), https://en.wikipedia.org/wiki/Module:Football_box_collapsible (rev 1239296481), https://en.wikipedia.org/wiki/Template:Football_box, https://en.wikipedia.org/wiki/Template:Football_box_collapsible
- Season articles examined (current revisions on 2026-12-12): `2016–17` to `2026–27 EFL Trophy`, `2019–20` to `2026–27 FA Cup` and `EFL Cup`, `2017` to `2026 EFL play-offs`, and the 51 final articles they transclude. Examples: https://en.wikipedia.org/w/index.php?oldid=1384697583 (2019-20 FA Cup), https://en.wikipedia.org/w/index.php?oldid=1384574033 (2016-17 EFL Trophy), https://en.wikipedia.org/w/index.php?oldid=1356072830 (2017 EFL play-offs)
- openfootball/england (CC0): https://github.com/openfootball/england, files `YYYY-YY/facup.txt` and `YYYY-YY/eflcup.txt`
- mwparserfromhell (MIT): https://github.com/earwig/mwparserfromhell
- Earlier decisions: #3 (cup sources), #6 (club identity), #7 (ELO and cups), #10 (cup competitions)
