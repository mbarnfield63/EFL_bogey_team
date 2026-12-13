// Bogey score, shared by the page and tests/test_page_scores.mjs.
// Same rule as src/bogey.py: sum of Points shortfall / (n + k), Opponents with 2+ Meetings,
// ties broken by more Meetings, then the most recent Meeting.
export const MIN_MEETINGS = 2;
export const result = m => (m.gf > m.ga ? "W" : m.gf < m.ga ? "L" : "D");

export function ranking(meetings, k, keep) {
  const by = {};
  for (const m of meetings) {
    if (!keep(m)) continue;
    const v = (by[m.opp] ??= { id: m.opp, n: 0, total: 0, W: 0, D: 0, L: 0, last: "" });
    v.n++; v.total += m.shortfall; v[result(m)]++;
    if (m.date > v.last) v.last = m.date;
  }
  return Object.values(by)
    .filter(v => v.n >= MIN_MEETINGS)
    .map(v => ({ ...v, score: v.total / (v.n + k) }))
    .sort((a, b) => b.score - a.score || b.n - a.n || b.last.localeCompare(a.last));
}
