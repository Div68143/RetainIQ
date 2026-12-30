// Rank without outcomes. Only the final evaluation uses the held-out label.
function simulate(rows, budget, cost, margin, save) {
  const cap = Math.floor(budget / cost);
  const pool = rows.map(([id, days, orders, spend, p]) => ({
    id,
    days,
    orders,
    spend,
    p,
    ev: p * save * margin * spend - cost,
  }));
  const observed = new Map(rows.map((r) => [r[0], r[5]]));
  return ["days", "p", "ev"].map((key, i) => {
    const selected = pool
      .filter((r) => key !== "ev" || r.ev > 0)
      .sort((a, b) => b[key] - a[key] || a.id - b.id)
      .slice(0, cap);
    const total = selected.length * cost;
    const profit =
      selected.reduce(
        (v, r) => v + observed.get(r.id) * save * margin * r.spend,
        0,
      ) - total;
    return {
      name: ["A · Recency", "B · Churn risk", "C · Expected value"][i],
      profit,
      total,
      roi: total ? profit / total : null,
      selected,
    };
  });
}
if (typeof module !== "undefined") module.exports = simulate;
