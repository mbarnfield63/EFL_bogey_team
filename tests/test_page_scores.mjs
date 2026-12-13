// Page Bogey score must match src/bogey.py for the same Meetings.
// Run: node tests/test_page_scores.mjs   (fixture shared with tests/test_bogey.py via tests/fixture_meetings.json)
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
const { ranking } = await import("../site/bogey.js");
const fx = JSON.parse(readFileSync(new URL("./fixture_meetings.json", import.meta.url)));
const got = ranking(fx.meetings, fx.k, () => true).map(r => [r.id, r.n, +r.score.toFixed(6)]);
assert.deepEqual(got, fx.expected);
console.log("ok");
