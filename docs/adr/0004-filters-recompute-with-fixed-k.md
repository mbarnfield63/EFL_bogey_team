# Page filters recompute the Bogey score with the same k

**Status:** superseded by [ADR 0005](0005-bogey-score-total-shortfall.md) (the k part; filters still recompute in the browser).

The page has free date-range and competition filters. Under a filter it recomputes each Bogey score in the browser from the Meetings in range, using the same global k and applying the 2-Meeting minimum within the filtered set, so the headline bogey can change with the filter. k measures how noisy a single Meeting is compared with real matchup effects, which is a property of football rather than of the chosen window. Refitting it per filter would make it jump around on small slices, change how much protection against flukes each view gets, and need the fitting to run in the browser.

## Considered options

- **Precomputed fixed views only** (e.g. all-time and last 20 seasons): simpler for the page, but less flexible.

## Consequences

- The export carries every Meeting's Points shortfall plus k, and the page sums per Opponent itself.
