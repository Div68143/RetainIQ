const fs = require("node:fs"),
  vm = require("node:vm"),
  assert = require("node:assert/strict");
const fields = {};
const get = (id) =>
  (fields[id] ??= { dataset: {}, setAttribute() {}, value: "" });
for (const [id, value] of Object.entries({
  budget: 5000,
  cost: 15,
  margin: 30,
  save: 25,
  windowSelect: "2011-09-06",
}))
  get(id).value = value;
const ctx = {
  document: {
    getElementById: get,
    querySelector: get,
    querySelectorAll: () => [],
  },
  setTimeout: () => {},
  clearTimeout: () => {},
};
vm.runInNewContext(
  ["data", "planner", "ui"]
    .map((name) => fs.readFileSync("app/" + name + ".js", "utf8"))
    .join("\n"),
  ctx,
);
const usd = get("summary").innerHTML;
assert.match(usd, /\$11,160/);
const switchTo = (code) => {
  get("currency").value = code;
  get("currency").onchange();
};
switchTo("INR");
assert.equal(get("budgetOut").value, "₹4,25,000");
assert.match(get("summary").innerHTML, /₹9,48,606/);
assert.match(get("summary").innerHTML, /223.4%/);
for (const id of ["detail", "intervals", "all", "bars"])
  assert.match(get(id).innerHTML, /₹/);
assert.match(get("detail").innerHTML, /Target/);
Object.assign(get("rate"), { valueAsNumber: 90, checkValidity: () => true });
get("rate").oninput();
assert.equal(get("budgetOut").value, "₹4,50,000");
switchTo("USD");
assert.equal(get("summary").innerHTML, usd);
console.log("USD/INR conversion, custom rate and round trip passed");
