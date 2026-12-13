# Bogey score is the total Points shortfall

A Club's Bogey score against an Opponent is the sum of its Points shortfalls over every Meeting in view: the points it dropped against that Opponent beyond what ELO expected. There is no shrinkage constant. The 2-Meeting minimum, the tie-break (more Meetings, then most recent), the "no bogey" state (top score ≤ 0) and browser recomputation under filters all stay. This supersedes ADR 0003 and the k part of ADR 0004.

ADR 0003 fitted k = σ²/τ² by empirical Bayes. On league Meetings from 1993-94 to 2026, the fit has no finite answer:

| Window | Pairs (2+ Meetings) | σ² per Meeting | Variance of pair means | From noise alone | τ² |
|---|---|---|---|---|---|
| 1993-2026 | 9,312 | 1.55 | 0.201 | 0.210 | −0.010 |
| 1993-2005 | 6,316 | 1.52 | 0.298 | 0.295 | +0.003 |
| 2006-2026 | 7,836 | 1.57 | 0.249 | 0.271 | −0.022 |

Cochran's Q is 8,947 on 9,311 degrees of freedom. A Club's results against one Opponent do not depart from ELO beyond chance, so k is infinite, and Σ/(n+k) ranks exactly as the total does. The total is that limit, stated plainly: "Leeds United have dropped 13.3 more points against Cardiff City than ELO expected". A bogey describes history; it does not predict the next Meeting.

## Considered options

- **Fixed k set by judgement** (e.g. 20): keeps a per-game figure, but k is no longer grounded in the data and its value decides who tops each list.
- **Raw per-game mean**: lets two shock results outrank decades of steady under-performance.

## Consequences

- Frequent Opponents lean upward (Arsenal's bogey is Liverpool: +17.2 over 67 Meetings). Two Meetings can total only about 5 points, so flukes cannot top the list.
- The page shows the total as the headline and the per-Meeting mean beside it. The export carries no k.
- σ² and τ² are printed on every pipeline run. The calibration slice re-runs the estimate on the full history (pre-1993 and cups). Reopen this only if τ² comes out clearly positive, with its confidence interval excluding zero.
