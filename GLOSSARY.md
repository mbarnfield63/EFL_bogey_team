# Glossary

**Club**: one of the 92 clubs in the Premier League and EFL in the 2026-27 season. The finder has one page entry per Club.

**Sporting continuity**: the rule for when two names are the same club. A club is the one that kept the league place and the squad, so renames and relocations stay one club, and a club that folded and was rebuilt from scratch is a new one. See `docs/adr/0001-club-identity-sporting-continuity.md`.
_Avoid_: lineage, legal entity

**Opponent**: any club a Club has met, including clubs now outside the 92.

**Meeting**: one competitive match between a Club and an Opponent in the league, the FA Cup, the League Cup, the EFL Trophy or the play-offs. Each replay and each leg is its own Meeting. Friendlies, the Community Shield and other minor cups are not Meetings.

**ELO expectation**: the result a Club was expected to get in a Meeting, given both sides' ratings just before kick-off and the competition.

**Points shortfall**: in one Meeting, the points a Club was expected to take from its ELO expectation minus the points it actually took (3 for a win, 1 for a draw, 0 for a defeat). Positive means the Club did worse than expected, so a defeat by a weaker Opponent gives a bigger shortfall than a defeat by a stronger one.

**Bogey score**: a Club's total Points shortfall against one Opponent, over every Meeting in view: how many more points the Club dropped against that Opponent than ELO expected. It describes history; it does not predict the next Meeting.
_Avoid_: average shortfall, per-game score

**Bogey team**: the Opponent, among those met at least twice, with the highest Bogey score for a Club. If no Opponent has a positive Bogey score the Club has no real bogey, and the page says so.
