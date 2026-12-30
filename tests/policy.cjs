const assert = require("node:assert/strict");
const simulate = require("../app/planner.js");
const data = JSON.parse(
  require("node:fs")
    .readFileSync("app/data.js", "utf8")
    .split("=")[1]
    .trim()
    .slice(0, -1),
);
const run = (rows) => simulate(rows, 5000, 15, 0.3, 0.25);
const final = data.profits.slice(-3);
const reversed = run(data.customers.map((r) => [...r.slice(0, 5), 1 - r[5]]));
run(data.customers).forEach((r, i) => {
  assert.ok(Math.abs(r.profit - final[i].profit) < 1e-6);
  assert.equal(r.selected.length, 333);
  assert.deepEqual(r.selected, reversed[i].selected);
});
for (const budget of [0, 100, 15000])
  for (const r of simulate(data.customers, budget, 15, 0.3, 0.25))
    assert.ok(r.total <= budget);
console.log(
  "Browser policy matches Python. Selection is independent of labels.",
);
