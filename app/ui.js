const el = (id) => document.getElementById(id);
// Keep all ranking and budget arithmetic in USD. Convert only for display.
let currency = "USD",
  rate = 85;
function money(usd, digits = 0) {
  const inr = currency === "INR";
  return (usd * (inr ? rate : 1)).toLocaleString(inr ? "en-IN" : "en-US", {
    style: "currency",
    currency,
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}
const pct = (v) => (v === null ? "—" : (v * 100).toFixed(1) + "%");
const num = (v) => v.toFixed(3);
const rows = retail.customers;
const settings = [
  ["budget", "Budget", 0, 15000, 100, 5000],
  ["cost", "Offer cost", 1, 60, 1, 15],
  ["margin", "Gross margin", 0, 100, 1, 30],
  ["save", "Save rate", 0, 100, 1, 25],
];
el("inputs").innerHTML = settings
  .map(
    ([id, label, min, max, step, v]) =>
      `<label class=slider><span class=row>${label}<output id="${id}Out"></output></span><input type=range id="${id}" min=${min} max=${max} step=${step} value=${v}></label>`,
  )
  .join("");
el("ids").innerHTML = rows
  .map((r) => '<option value="' + r[0] + '"></option>')
  .join("");
const table = (id, head, data) =>
  (el(id).innerHTML =
    "<div class=scroll><table><thead><tr>" +
    head.map((x) => "<th>" + x + "</th>").join("") +
    "</tr></thead><tbody>" +
    data
      .map(
        (row) =>
          "<tr>" + row.map((x) => "<td>" + x + "</td>").join("") + "</tr>",
      )
      .join("") +
    "</tbody></table></div>");
let valuePolicy, heatTimer;
function update() {
  const [budget, cost, m, s] = settings.map(([id], i) => {
    let v = +el(id).value;
    el(id + "Out").value = i < 2 ? money(v) : v + "%";
    el(id).setAttribute("aria-valuetext", el(id + "Out").value);
    return v;
  });
  const policies = simulate(rows, budget, cost, m / 100, s / 100);
  valuePolicy = policies[2];
  if (!el("search").dataset.ready) {
    el("search").value = valuePolicy.selected[0]?.id || rows[0][0];
    el("search").dataset.ready = "yes";
  }
  el("capacity").textContent =
    "Up to " +
    Math.min(rows.length, Math.floor(budget / cost)) +
    " offers within budget.";
  const lo = Math.min(0, ...policies.map((x) => x.profit)),
    hi = Math.max(0, ...policies.map((x) => x.profit)),
    span = hi - lo || 1;
  const zero = (-lo / span) * 100;
  el("bars").innerHTML = policies
    .map(
      ({ name, profit, roi, selected }) =>
        `<div class=bar><div><b>${name}</b><span>${selected.length} offers</span></div><div class=track><i class="${profit < 0 ? "neg" : ""}" style="left:${zero + (Math.min(0, profit) * 100) / span}%;width:${(Math.abs(profit) * 100) / span}%"></i><u style="left:${zero}%"></u></div><strong>${money(profit)}<span>ROI ${pct(roi)}</span></strong></div>`,
    )
    .join("");
  const best = policies.slice().sort((a, b) => b.profit - a.profit)[0];
  el("summary").innerHTML =
    hi > 0
      ? `<b>${best.name.slice(4)} leads at ${money(hi)}</b><p>${money(best.total)} spent · ${money(budget - best.total)} unspent · ${pct(best.roi)} estimated ROI</p>`
      : "<b>Hold the budget</b><p>No policy earns positive net profit at these settings.</p>";
  lookup();
  clearTimeout(heatTimer);
  heatTimer = setTimeout(heat, 150);
}
function heat() {
  if (!document.querySelector("details").open) return;
  const margins = [10, 20, 30, 40, 50];
  table(
    "heat",
    ["Save ↓ / Margin →", ...margins.map((m) => m + "%")],
    [5, 10, 15, 20, 25, 30, 40].map((s) => [
      s + "%",
      ...margins.map((m) => {
        const r = simulate(
          rows,
          +el("budget").value,
          +el("cost").value,
          m / 100,
          s / 100,
        )[2];
        return r.total
          ? '<b style="display:block;padding:8px;background:' +
              (r.profit > 0 ? "#cef1d1" : "#ffdcc4") +
              '">' +
              money(r.profit) +
              "</b>"
          : "—";
      }),
    ]),
  );
}
function lookup() {
  const row = rows.find((x) => x[0] === Number(el("search").value));
  if (!row) {
    el("detail").textContent = "Choose a customer ID from the test cohort.";
    return;
  }
  const [id, days, orders, spend, p] = row;
  const ev =
    p * spend * (+el("margin").value / 100) * (+el("save").value / 100) -
    Number(el("cost").value);
  const target = valuePolicy.selected.some((r) => r.id === id);
  el("detail").innerHTML = [
    ["Churn risk", pct(p)],
    ["90-day spend", money(spend)],
    ["Mature orders", orders],
    ["Expected net value", money(ev, 2)],
    ["Policy C", target ? "Target" : ev > 0 ? "Skip · budget" : "Skip · value"],
  ]
    .map(([a, b]) => "<div><p>" + a + "</p><b>" + b + "</b></div>")
    .join("");
}
el("inputs").oninput = update;
el("search").oninput = lookup;
el("reset").onclick = () => {
  settings.forEach(([id, , , , , v]) => (el(id).value = v));
  update();
};
document.querySelector("details").ontoggle = heat;
document.querySelectorAll("nav button").forEach(
  (btn) =>
    (btn.onclick = () => {
      document
        .querySelectorAll("section")
        .forEach((s) => (s.hidden = s.id !== btn.dataset.page));
      document.querySelector(".on").classList.remove("on");
      btn.classList.add("on");
    }),
);
const names = { rule: "Recency", raw: "Logistic", cal: "Platt" };
el("windowSelect").innerHTML = retail.windows
  .map((w) => "<option>" + w.date + "</option>")
  .join("");
el("windowSelect").selectedIndex = retail.windows.length - 1;
function renderCurrency() {
  el("fx").hidden = currency !== "INR";
  document
    .querySelectorAll("[data-code]")
    .forEach((node) => (node.textContent = currency));
  document.querySelectorAll("[data-usd]").forEach((node) => {
    const n = Number(node.dataset.usd);
    node.textContent = money(n, n === 1.5 ? 2 : 0);
  });
  table(
    "all",
    ["Cutoff", "Customers", "Churn", "A · Recency", "B · Risk", "C · Value"],
    retail.windows.map((w) => [
      w.date,
      w.n,
      pct(w.churn),
      ...retail.profits
        .filter((r) => r.date === w.date)
        .map((r) => money(r.profit)),
    ]),
  );
  update();
  audit();
}
function audit() {
  const date = el("windowSelect").value,
    filter = (key) => retail[key].filter((r) => r.date === date);
  table(
    "quality",
    ["Model", "PR-AUC (AP)", "ROC-AUC", "Brier", "ECE"],
    filter("scores").map((r) => [
      names[r.method],
      ...[r.ap, r.auc, r.brier, r.ece].map(num),
    ]),
  );
  table(
    "intervals",
    ["Policy", "Profit", "Lower", "Upper", "ROI"],
    filter("profits").map((r) => [
      r.policy,
      money(r.profit),
      money(r.low),
      money(r.high),
      pct(r.roi),
    ]),
  );
  table(
    "segments",
    ["Segment", "Count", "Observed churn", "Predicted", "Brier"],
    filter("slices").map((r) => [
      r.segment,
      r.n,
      pct(r.churn),
      pct(r.predicted),
      num(r.brier),
    ]),
  );
  table(
    "drift",
    ["Feature", "PSI", "KS"],
    filter("drift").map((r) => [r.feature, num(r.psi), num(r.ks)]),
  );
  let svg =
    '<svg width="560" viewBox="0 0 520 320" role="img" aria-label="Observed churn by predicted probability. Diagonal means perfect calibration."><g font-size="12" fill="#45625a">';
  for (let i = 0; i <= 4; i++)
    svg += `<path stroke="#dbe4df" d="M60 ${260 - 55 * i}h420"/><text x="24" y="${264 - 55 * i}">${25 * i}%</text><text x="${48 + 105 * i}" y="280">${25 * i}%</text>`;
  svg +=
    '<text x="225" y="307">Predicted risk</text><text x="8" y="18">Observed</text><path d="M60 260L480 40" stroke="#889c92" stroke-dasharray="5 5"/>';
  Object.entries(filter("windows")[0].curves).forEach(([k, pts], i) => {
    const c = ["#bf602b", "#067460", "#7060bc"][i];
    svg += `<text x="${180 + i * 100}" y="18" fill="${c}">● ${names[k]}</text><polyline fill="none" stroke="${c}" stroke-width="2" points="${pts.map(([p, y]) => [60 + p * 420, 260 - y * 220].join(",")).join(" ")}"/>`;
    pts.forEach(
      ([p, y, n]) =>
        (svg += `<circle cx="${60 + p * 420}" cy="${260 - y * 220}" r="4" fill="${c}"><title>${n} customers · ${pct(y)} observed</title></circle>`),
    );
  });
  el("chart").innerHTML = svg + "</g></svg>";
}
el("windowSelect").onchange = audit;

el("currency").onchange = () => {
  currency = el("currency").value;
  renderCurrency();
};
el("rate").oninput = () => {
  const input = el("rate");
  if (input.checkValidity() && Number.isFinite(input.valueAsNumber)) {
    rate = input.valueAsNumber;
    renderCurrency();
  }
};
el("rate").onblur = () => {
  el("rate").value = rate;
};
renderCurrency();
