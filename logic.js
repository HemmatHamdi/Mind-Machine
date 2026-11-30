/* JavaScript port of backend/riasec.py score() and backend/pathway_fit.py suggest().
   Same rules, no model. Parity with the Python code is checked by tests/parity.js. */
(function (root) {
  const ORDER = ["R", "I", "A", "S", "E", "C"];

  function score(data, answers) {
    const ids = new Set(data.items.map((i) => i.id));
    const keys = Object.keys(answers);
    if (keys.some((k) => !ids.has(k))) throw new Error("Unknown item");
    if (data.items.some((i) => !(i.id in answers))) throw new Error("Missing answers");
    if (Object.values(answers).some((v) => !Number.isInteger(v) || v < 1 || v > 5)) {
      throw new Error("Every answer must be a whole number from 1 to 5.");
    }
    const totals = {};
    ORDER.forEach((t) => (totals[t] = 0));
    data.items.forEach((i) => (totals[i.type] += answers[i.id]));
    const percent = {};
    ORDER.forEach((t) => (percent[t] = Math.round(((totals[t] - 3) / 12) * 100)));
    const ranking = ORDER.slice().sort((a, b) => totals[b] - totals[a] || ORDER.indexOf(a) - ORDER.indexOf(b));
    const tied = new Set(ranking.slice(0, 3).map((t) => totals[t])).size < 3 || totals[ranking[2]] === totals[ranking[3]];
    return { percent, raw: totals, ranking, code: ranking.slice(0, 3).join(""), tie_broken_by_fixed_order: tied };
  }

  function round3(x) { return Math.round(x * 1000) / 1000; }

  function suggest(data, ranking) {
    const rules = data.pathway_rules;
    const top3 = new Set(ranking.slice(0, 3));
    const scores = {};
    Object.entries(rules.pathways).forEach(([name, majors]) => {
      const ov = majors.map((m) => {
        const code = new Set(m.code.split(""));
        let inter = 0;
        top3.forEach((l) => { if (code.has(l)) inter++; });
        const union = new Set([...top3, ...code]).size;
        return inter / union;
      });
      scores[name] = round3(ov.reduce((a, b) => a + b, 0) / ov.length);
    });
    const best = Math.max(...Object.values(scores));
    const nearest = Object.keys(scores).filter((n) => best - scores[n] <= rules.close_margin);
    nearest.sort((a, b) => scores[b] - scores[a]);
    return { nearest, scores, close: nearest.length > 1 };
  }

  const api = { score, suggest };
  if (typeof module !== "undefined") module.exports = api;
  else root.MasariLogic = api;
})(typeof self !== "undefined" ? self : this);
