# Cup expectations shrink the rating gap; the non-league rating is fitted per decade

In a cup Meeting the ELO expectation multiplies the rating gap by a fitted factor λ for that competition, before adding home advantage: `expected_score(λ·(home_elo − away_elo) + home_adv)`. The FA Cup, League Cup and EFL Trophy each get one λ, fitted on Meetings between two league sides so that the favourite's mean Points shortfall is zero. The favourite is the higher-rated side, not the side with the higher expected score: with the factor near 0, home advantage alone would pick the favourite, and the fit would have no root. The play-offs keep λ = 1. Cups still update ratings with K = 20, from this expectation. The fixed non-league rating becomes one value per decade, each fitted after λ, so that league sides show zero mean shortfall against non-league Opponents in that decade. Both fits run inside the existing fit rounds, so ratings and constants converge together. This changes points 4 and 5 of the resolution of issue #7.

The calibration run on the full history (issue #18) found that cup favourites drop more points than their ratings predict: +0.14 per Meeting in the FA Cup (z 11.9), +0.16 in the League Cup (z 11.2) and +0.27 in the EFL Trophy (z 5.4), against +0.05 in the league and −0.02 in the play-offs. The bias appears in every decade at a similar size and grows with the rating gap, so a single multiplier per competition fits it without splitting by era. One non-league rating (1297) left league sides +0.42 to +0.89 points per Meeting worse than expected before 1920, when the non-league sides were largely the Southern League clubs that formed Division 3, and between −0.24 and +0.01 afterwards.

## Considered options

- **Lower K, or no rating update, for cups**: stops cup results moving league ratings, but the shortfall in the cup Meetings themselves stays biased. The Bogey score sums those shortfalls, so a lower-tier side met a few times in cups would still look like a bogey.
- **Accept the bias**: the page lets a user untick cups, but the default view includes them and the bias is large and steady.
- **λ per competition per decade**: the per-decade bias is similar in every decade, so this would mostly fit noise.
- **A separate tier-gap term**: tier gap follows rating gap, so λ should absorb most of it. The leftover bias by expected-score bin and tier gap is reported after the fit, and a large leftover goes to a new decision rather than a hand-tuned term.

## Consequences

- Fitted on the full history: λ = 0.68 (FA Cup), 0.63 (League Cup), 0.38 (EFL Trophy). The non-league rating runs from 1401 to 1617 before 1920 and from 1106 to 1225 afterwards.
- Every rating since 1888 changes a little, because cup Meetings update from the new expectation.
- A cup upset by a lower-tier side gives a smaller Points shortfall than a league defeat between the same two ratings.
- The first-season bias check is re-run after this change. The three off cells from issue #18 (relegated 1890s, entered 1950s, promoted 2020s) change no seeds unless a cell then reaches 0.15 PPG with |z| ≥ 3 and at least 20 club-seasons.
