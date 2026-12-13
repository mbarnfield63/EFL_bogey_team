# Bogey score is a shrunk mean with k fitted by empirical Bayes

**Status:** superseded by [ADR 0005](0005-bogey-score-total-shortfall.md).

A Club's Bogey score against an Opponent is the sum of Points shortfalls divided by (n + k), where n is the number of Meetings. k is one global constant fitted once by empirical Bayes over all Club-Opponent pairs: k = σ²/τ², with σ² the per-Meeting shortfall variance and τ² the variance of true matchup effects. A raw mean lets two shock defeats outrank decades of steady under-performance, and a raw sum simply rewards frequent Opponents. Fitting k from the data lets the data decide how much a small sample should count. A minimum of 2 Meetings still applies on top.

## Consequences

- If true matchup effects turn out small, k comes out large and the ranking leans toward frequent Opponents. We accept that as the honest answer: it means most apparent bogeys are noise.
- There is no time decay. ELO already sets each Meeting's expectation at its time, so a 1923 defeat counts as much as a 2025 defeat. Recency comes from page filters (ADR 0004).
