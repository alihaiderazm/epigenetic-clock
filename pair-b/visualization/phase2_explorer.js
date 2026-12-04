// Phase II explorer, team B: where does the age signal go in old people?
// One shared state (clock, filters, person, CpG, young-trend cutoff, old group) drives every view.
// Data: data.js (window.CLOCK_DATA: samples, weights, betas, from 02_run_clocks.py) and
//       phase2_data.js (window.PHASE2_DATA: annotation, breakpoints, deficit summary, from 04_phase2_analysis.py).
const D = window.CLOCK_DATA, P = window.PHASE2_DATA;
const S = D.samples, N = S.length, CLOCKS = ["Horvath", "Hannum"];
const GROUPS = { "70-79": [70, 80], "80+": [80, 200], "85+": [85, 200] };
const BIC_STRONG = 6;
const $ = id => document.getElementById(id);
const col = c => `var(--${c.toLowerCase()})`;
const K = c => c === "Horvath" ? 21 : 1;                      // years per unit of the linear score
const signed = (v, d = 1) => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(d);
const fmt = (v, d = 1) => Number.isFinite(v) ? v.toFixed(d) : "–";
const pct = v => Number.isFinite(v) ? Math.round(100 * v) + "%" : "–";

// ---------- Model ----------
const cpgs = Object.keys(D.betas);
const cpgIndex = Object.fromEntries(cpgs.map((c, i) => [c, i]));
const beta = cpgs.map(c => Float32Array.from(D.betas[c]));
const meanBeta = beta.map(b => d3.mean(b));
const antiTrafo = x => x < 0 ? 21 * Math.exp(x) - 1 : 21 * x + 20;
const intercept = c => c === "Horvath" ? D.horvathIntercept : 0;
const ages = S.map(s => s.age);

// Python predictions (4 decimals from phase2_data.js, else 2 from data.js): errors, groups and totals use these.
const PRED = Object.fromEntries(CLOCKS.map(c => [c, P.pred?.[c] || S.map(s => s[c])]));
const err = (c, j) => PRED[c][j] - S[j].age;
const avgPred = Object.fromEntries(CLOCKS.map(c => {
  const { cpgs: ids, w } = D.weights[c];
  const lin = intercept(c) + d3.sum(ids, (id, n) => w[n] * meanBeta[cpgIndex[id]]);
  return [c, c === "Horvath" ? antiTrafo(lin) : lin];
}));
const weightOf = Object.fromEntries(CLOCKS.map(c => [c, Object.fromEntries(D.weights[c].cpgs.map((id, n) => [id, D.weights[c].w[n]]))]));
const bpOf = id => P.breakpoints[id];
const ann = id => P.annotation[id] || {};
const gene = id => ann(id).gene || "intergenic";
const nameOf = id => `${gene(id)} · ${id}`;
const kindCol = k => ({ flattens: "var(--down)", steepens: "var(--up)", reverses: "var(--reverse)" })[k] || "var(--dot)";

// Young-age trend per CpG: least squares of beta on age for everyone under `lin` years (all 656 people).
let trend = null;
function fitTrend(lin) {
  const ix = d3.range(N).filter(j => ages[j] < lin), ma = d3.mean(ix, j => ages[j]);
  const sxx = d3.sum(ix, j => (ages[j] - ma) ** 2);
  trend = beta.map(b => {
    const mb = d3.mean(ix, j => b[j]), slope = d3.sum(ix, j => (ages[j] - ma) * (b[j] - mb)) / sxx;
    return { a: mb - slope * ma, b: slope };
  });
  trend.lin = lin;
}
const expected = (i, j) => trend[i].a + trend[i].b * ages[j];
// Contribution of every CpG vs. its young trend, in years, for person j.
const vsTrend = (c, j) => D.weights[c].cpgs.map((id, n) => K(c) * D.weights[c].w[n] * (beta[cpgIndex[id]][j] - expected(cpgIndex[id], j)));
const trendPred = (c, j) => PRED[c][j] - d3.sum(vsTrend(c, j));

// ---------- State ----------
const ui = { clock: "Horvath", sex: "all", eth: "all", amin: 0, amax: 120, person: null, cpg: null,
  wfMode: "trend", wfTop: 15, age: 70, group: "80+", lin: P.linearMax || 65 };
const passes = j => {
  const s = S[j];
  return (ui.sex === "all" || s.sex === ui.sex) && (ui.eth === "all" || s.ethnicity === ui.eth) && s.age >= ui.amin && s.age <= ui.amax;
};
const filtersOff = () => ui.sex === "all" && ui.eth === "all" && ui.amin <= 19 && ui.amax >= 101;

// ---------- Helpers ----------
const tip = $("tip");
function showTip(ev, title, rows) {
  const kids = [];
  if (title) { const t = document.createElement("div"); t.className = "tt-title"; t.textContent = title; kids.push(t); }
  rows.forEach(([k, v]) => {
    const r = document.createElement("div"); r.className = "tt-row";
    const a = document.createElement("span"); a.textContent = k;
    const b = document.createElement("span"); b.textContent = v;
    r.append(a, b); kids.push(r);
  });
  tip.replaceChildren(...kids);
  tip.style.display = "block";
  const x = Math.min(ev.clientX + 14, innerWidth - tip.offsetWidth - 8);
  const y = ev.clientY + 14 + tip.offsetHeight > innerHeight ? ev.clientY - tip.offsetHeight - 10 : ev.clientY + 14;
  tip.style.left = x + "px"; tip.style.top = y + "px";
}
const hideTip = () => { tip.style.display = "none"; };
function legend(el, items) {
  $(el).replaceChildren(...items.map(([label, color, cls]) => {
    const s = document.createElement("span"); s.style.setProperty("--c", color);
    if (cls) s.className = cls;
    s.textContent = label; return s;
  }));
}
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
function axes(g, x, y, W, H, m, { xTitle, yTitle, xTicks = 8, yTicks = 6 } = {}) {
  g.append("g").attr("class", "gridline").attr("transform", `translate(${m.l},0)`)
    .call(d3.axisLeft(y).ticks(yTicks).tickSize(-(W - m.l - m.r)).tickFormat(""));
  g.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(xTicks).tickSizeOuter(0));
  g.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(yTicks).tickSizeOuter(0));
  if (xTitle) g.append("text").attr("class", "axis-title").attr("x", (W + m.l - m.r) / 2).attr("y", H - 6).attr("text-anchor", "middle").text(xTitle);
  if (yTitle) g.append("text").attr("class", "axis-title").attr("transform", `translate(13,${(H - m.b + m.t) / 2}) rotate(-90)`).attr("text-anchor", "middle").text(yTitle);
}
function segButtons(id, opts, current, onPick) {
  $(id).replaceChildren(...opts.map(([v, label]) => {
    const b = el("button", null, label); b.type = "button"; b.setAttribute("aria-pressed", v === current);
    b.onclick = () => onPick(v); return b;
  }));
}

// ---------- Deficit (shared by overview and view 5) ----------
function deficitFor(c, grp, ix) {
  const [lo, hi] = GROUPS[grp], g = ix.filter(j => ages[j] >= lo && ages[j] < hi);
  const { cpgs: ids, w } = D.weights[c];
  const rows = ids.map((id, n) => {
    const i = cpgIndex[id];
    return { id, d: g.length ? K(c) * w[n] * d3.mean(g, j => beta[i][j] - expected(i, j)) : NaN };
  }).sort((a, b) => Math.abs(b.d) - Math.abs(a.d));
  const total = d3.sum(rows, r => r.d), meanErr = g.length ? d3.mean(g, j => err(c, j)) : NaN;
  return { g, rows, total, meanErr, trendErr: meanErr - total,
    behind: d3.sum(rows, r => Math.min(0, r.d)), ahead: d3.sum(rows, r => Math.max(0, r.d)) };
}

// ---------- Overview ----------
function renderOverview(ix) {
  const c = ui.clock, groups = Object.keys(GROUPS).map(g => [g, deficitFor(c, g, ix)]), r80 = groups[1][1];
  const bends = D.weights[c].cpgs.map(id => bpOf(id)).filter(b => b && b.bic > BIC_STRONG);
  const nFlat = bends.filter(b => b.kind === "flattens").length;
  const tiles = [
    ["Mean error, 80+", signed(r80.meanErr), "y", `n = ${r80.g.length} people`],
    ["…even with young trends", signed(r80.trendErr), "y", "error if every CpG kept its trend"],
    ["…from CpGs falling behind", signed(r80.total), "y", Math.sign(r80.total) === Math.sign(r80.meanErr) && Math.abs(r80.total) <= Math.abs(r80.meanErr)
      ? `${pct(r80.total / r80.meanErr)} of the 80+ error` : `cancels part of the young-trend error`],
    ["CpGs with a clear bend", bends.length, `of ${D.weights[c].cpgs.length}`, `${nFlat} flatten · ΔBIC > ${BIC_STRONG}`],
    ["Behind vs. ahead, 80+", signed(r80.behind), "y", `offset by ${signed(r80.ahead)} y from CpGs ahead`],
  ];
  $("kpis").replaceChildren(...tiles.map(([l, v, u, d]) => {
    const k = el("div", "kpi"), lab = el("div", "label");
    const dot = el("i", "dot"); dot.style.setProperty("--c", col(c)); lab.append(dot, l);
    const val = el("div", "value", v); if (u) val.append(el("small", null, u));
    k.append(lab, val, el("div", "delta", d)); return k;
  }));
  $("verdict-list").replaceChildren(
    ...[[`${c}, 80+:`, ` the clock is off by ${signed(r80.meanErr)} y. CpGs falling behind their young trend change the prediction by only ${signed(r80.total)} y.`],
      ["Main cause is compression:", ` even with every CpG on its young trend the clock would be off by ${signed(r80.trendErr)} y, because the clock rises less than 1 year per year.`],
      ["Clear bends are rare:", ` only ${bends.length} of ${D.weights[c].cpgs.length} ${c} CpGs show strong evidence for a bend (ΔBIC > ${BIC_STRONG}); the deficit is spread over many small CpGs.`]]
      .map(([b, t]) => { const li = el("li"); li.append(el("b", null, b), t); return li; }));

  const W = 520, H = 210, m = { t: 10, r: 60, b: 30, l: 70 };
  const svg = d3.select("#slope-chart"); svg.selectAll("*").remove();
  const vals = groups.flatMap(([, r]) => [0, r.trendErr, r.meanErr]);
  const x = d3.scaleLinear().domain(d3.extent(vals)).nice().range([m.l, W - m.r]);
  const y = d3.scaleBand().domain(groups.map(g => g[0])).range([m.t, H - m.b]).padding(0.38);
  svg.append("g").attr("class", "gridline").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(6).tickSize(-(H - m.b - m.t)).tickFormat(""));
  svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(6).tickSizeOuter(0));
  svg.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", m.t).attr("y2", H - m.b).attr("stroke", "var(--ink)");
  groups.forEach(([gname, r]) => {
    const g = svg.append("g").attr("transform", `translate(0,${y(gname)})`), h = y.bandwidth();
    g.append("text").attr("class", "lbl-strong").attr("x", m.l - 10).attr("y", h / 2 + 4).attr("text-anchor", "end").text(gname);
    const seg = (a, b, fill) => g.append("rect").attr("x", x(Math.min(a, b))).attr("width", Math.max(1.5, Math.abs(x(b) - x(a)))).attr("y", 0).attr("height", h).attr("rx", 3).attr("fill", fill);
    seg(0, r.trendErr, "var(--trend)");
    seg(r.trendErr, r.meanErr, r.total < 0 ? "var(--down)" : "var(--up)");
    g.append("circle").attr("cx", x(r.meanErr)).attr("cy", h / 2).attr("r", 4.5).attr("fill", "var(--ink)").attr("stroke", "var(--surface-1)").attr("stroke-width", 2);
    g.append("text").attr("class", "lbl-strong halo").attr("x", x(Math.max(r.meanErr, r.trendErr, 0)) + 8)
      .attr("y", h / 2 + 4).text(signed(r.meanErr) + " y");
    g.append("rect").attr("x", m.l).attr("width", W - m.l - m.r).attr("y", -4).attr("height", h + 8).attr("fill", "transparent")
      .on("mousemove", ev => showTip(ev, `${c} · age ${gname}`, [["People", r.g.length], ["Mean error", signed(r.meanErr, 2) + " y"],
        ["Young-trend error", signed(r.trendErr, 2) + " y"], ["CpGs falling behind / ahead", signed(r.total, 2) + " y"]]))
      .on("mouseleave", hideTip);
  });
  legend("legend-slope", [["error even with young trends (compression)", "var(--trend)"], ["CpGs behind their young trend", "var(--down)"], ["mean error", "var(--ink)"]]);
  $("slope-caption").textContent = `${c}, young trends fitted on people under ${ui.lin}. Grey: error that remains if every CpG kept its young-age trend. Colour: what CpGs falling behind (or ahead of) that trend add.`;
}

// ---------- 1 · Person picker ----------
const W1 = 640, H1 = 330, m1 = { t: 10, r: 70, b: 40, l: 48 };
const x1 = d3.scaleLinear().domain([15, 105]).range([m1.l, W1 - m1.r]);
const y1 = d3.scaleLinear().domain([-30, 30]).range([H1 - m1.b, m1.t]);
const clampE = v => Math.max(-30, Math.min(30, v));
const personRows = j => [["Real age", S[j].age + " y"], ["Sex", S[j].sex === "F" ? "female" : "male"],
  ...CLOCKS.map(c => [c, `${PRED[c][j].toFixed(1)} y (${signed(err(c, j))})`])];

function renderPicker(ix) {
  const c = ui.clock, svg = d3.select("#pick"); svg.selectAll("*").remove();
  axes(svg, x1, y1, W1, H1, m1, { xTitle: "Real age", yTitle: "Error (predicted − real, years)" });
  svg.append("rect").attr("x", x1(ui.lin)).attr("width", x1(105) - x1(ui.lin)).attr("y", m1.t).attr("height", H1 - m1.b - m1.t).attr("fill", "var(--surface-3)").attr("opacity", 0.6);
  svg.append("text").attr("class", "lbl-text").attr("x", x1(ui.lin) + 5).attr("y", m1.t + 12).text(`beyond the young trend (${ui.lin}+)`);
  svg.append("line").attr("x1", m1.l).attr("x2", W1 - m1.r).attr("y1", y1(0)).attr("y2", y1(0)).attr("stroke", "var(--ink)");
  svg.append("g").selectAll("circle").data(ix, j => j).join("circle")
    .attr("cx", j => x1(S[j].age)).attr("cy", j => y1(clampE(err(c, j)))).attr("r", 3.6)
    .attr("fill", col(c)).attr("fill-opacity", 0.45).attr("stroke", "var(--surface-1)").attr("stroke-width", 0.8);
  const bins = d3.rollups(ix, v => ({ n: v.length, m: d3.mean(v, j => err(c, j)) }), j => Math.floor(S[j].age / 5) * 5)
    .filter(([, v]) => v.n >= 5).sort((a, b) => a[0] - b[0]);
  svg.append("path").datum(bins).attr("fill", "none").attr("stroke", "var(--ink)").attr("stroke-width", 2)
    .attr("d", d3.line().curve(d3.curveMonotoneX).x(([a]) => x1(a + 2.5)).y(([, v]) => y1(v.m)));
  svg.append("g").selectAll("circle").data(bins).join("circle")
    .attr("cx", ([a]) => x1(a + 2.5)).attr("cy", ([, v]) => y1(v.m)).attr("r", 4).attr("fill", "var(--ink)").attr("stroke", "var(--surface-1)").attr("stroke-width", 2);
  const last = bins[bins.length - 1];
  if (last) svg.append("text").attr("class", "lbl-strong halo").attr("x", x1(last[0] + 2.5) + 8).attr("y", y1(last[1].m) + 4).text(`${signed(last[1].m)} y`);
  const pts = ix.map(j => [x1(S[j].age), y1(clampE(err(c, j)))]);
  if (pts.length) {
    const vor = d3.Delaunay.from(pts).voronoi([m1.l, m1.t, W1 - m1.r, H1 - m1.b]);
    svg.append("g").selectAll("path").data(ix).join("path").attr("class", "hit").attr("d", (_, k) => vor.renderCell(k)).attr("fill", "transparent")
      .on("mousemove", (ev, j) => showTip(ev, S[j].id, personRows(j))).on("mouseleave", hideTip)
      .on("click", (_, j) => { ui.person = j; render(); });
  }
  if (ui.person != null && passes(ui.person)) {
    const j = ui.person;
    svg.append("circle").attr("cx", x1(S[j].age)).attr("cy", y1(clampE(err(c, j)))).attr("r", 8).attr("fill", "none").attr("stroke", "var(--ink)").attr("stroke-width", 2.5).attr("pointer-events", "none");
  }
  legend("legend-pick", [[`${c} · one dot per person`, col(c)], ["mean error per 5-year band", "var(--ink)", "line"], ["selected", "var(--ink)", "ring"]]);
}

function quickPick(kind) {
  const c = ui.clock, ix = d3.range(N).filter(passes);
  let j = null;
  if (kind === "worst80") j = d3.least(ix.filter(k => ages[k] >= 80), k => err(c, k));
  if (kind === "over") j = d3.greatest(ix, k => err(c, k));
  if (kind === "typical85") {
    const pool = ix.filter(k => ages[k] >= 85), med = d3.median(pool, k => err(c, k));
    j = d3.least(pool, k => Math.abs(err(c, k) - med));
  }
  if (kind === "random" && ix.length) j = ix[Math.floor(Math.random() * ix.length)];
  if (j != null) { ui.person = j; render(); }
}

function renderPerson() {
  const box = $("person-info");
  if (ui.person == null) { box.replaceChildren(el("div", "empty", "Click a dot to see which CpGs hold this person's prediction back.")); return; }
  const j = ui.person, s = S[j];
  const head = el("div", "p-head"), age = el("div", "age-big");
  age.append(el("span", "n", s.age), el("span", "u", "years, real age"));
  head.append(age, el("span", "p-id", s.id));
  const tags = el("div", "p-tags");
  [s.sex === "F" ? "Female" : "Male", s.ethnicity, `Plate ${s.plate}`].forEach(t => tags.append(el("span", "tag", t)));
  const rows = el("div", "clock-rows");
  CLOCKS.forEach(c => {
    const e = err(c, j), tp = trendPred(c, j), r = el("div", "clock-row" + (c === ui.clock ? " active" : ""));
    r.style.setProperty("--c", col(c));
    const r1 = el("div", "r1"), nm = el("span"), d = el("i", "dot");
    d.style.setProperty("--c", col(c)); d.style.marginRight = "6px"; nm.append(d, c);
    r1.append(nm, el("span", null, `young trends: ${tp.toFixed(1)} y`));
    const r2 = el("div", "r2"); r2.append(el("span", "pred", PRED[c][j].toFixed(1) + " y"), el("span", "err", signed(e) + " y"));
    const tr = el("div", "bar-track"), fill = el("div", "fill"), mid = el("div", "mid"), w = Math.min(50, Math.abs(e) / 25 * 50);
    fill.style.left = (e < 0 ? 50 - w : 50) + "%"; fill.style.width = w + "%"; tr.append(fill, mid);
    r.append(r1, r2, tr); rows.append(r);
  });
  box.replaceChildren(head, tags, rows);
}

// ---------- 2 · Waterfall ----------
const W4 = 900, m4 = { t: 30, r: 70, b: 34, l: 210 }, ROW = 16;
function waterfallRows(c, j) {
  const { cpgs: ids, w } = D.weights[c], k = K(c), mode = ui.wfMode, vt = mode === "trend" ? vsTrend(c, j) : null;
  let bars = ids.map((id, n) => {
    const i = cpgIndex[id], b = beta[i][j];
    const ref = mode === "trend" ? expected(i, j) : mode === "diff" ? meanBeta[i] : 0;
    return { id, w: w[n], b, ref, raw: w[n] * (b - ref), v: mode === "trend" ? vt[n] : k * w[n] * (b - ref) };
  }).sort((a, b) => Math.abs(b.v) - Math.abs(a.v));
  if (bars.length > ui.wfTop) {
    const rest = bars.slice(ui.wfTop);
    bars = [...bars.slice(0, ui.wfTop), { id: `Other ${rest.length} CpGs`, rest: rest.length, raw: d3.sum(rest, d => d.raw), v: d3.sum(rest, d => d.v) }];
  }
  const rows = [];
  let run = 0;
  if (mode === "trend") { run = PRED[c][j] - d3.sum(vt); rows.push({ id: "Young-trend prediction", kind: "start", marker: true, x0: run, x1: run, v: run }); }
  else if (mode === "diff") { run = avgPred[c]; rows.push({ id: "Average person", kind: "start", marker: true, x0: run, x1: run, v: run }); }
  else if (c === "Horvath") { run = 20 + 21 * D.horvathIntercept; rows.push({ id: "Intercept (+20 y offset)", kind: "start", x0: 0, x1: run, v: run }); }
  bars.forEach(d => { rows.push({ ...d, kind: d.v >= 0 ? "up" : "down", x0: run, x1: run + d.v }); run += d.v; });
  const p = PRED[c][j], marker = mode !== "raw";
  rows.push({ id: "Predicted age", kind: "total", marker, x0: marker ? p : 0, x1: p, v: p });
  return rows;
}
const isCpgRow = r => (r.kind === "up" || r.kind === "down") && !r.rest;
const REF_NAME = { trend: "Young-trend β", diff: "Mean β" };

function wfTip(c, r) {
  const s = S[ui.person], mode = ui.wfMode;
  if (r.kind === "total") return ["Predicted age", [["Prediction", r.v.toFixed(2) + " y"], ["Real age", s.age + " y"], ["Error", signed(r.v - s.age) + " y"]]];
  if (r.kind === "start") return mode === "trend"
    ? ["Young-trend prediction", [["Prediction", r.v.toFixed(2) + " y"], ["Meaning", `every CpG on its trend (fit < ${ui.lin} y)`]]]
    : mode === "diff" ? ["Average person", [["Prediction", r.v.toFixed(2) + " y"], ["Meaning", "every CpG at its mean β"]]]
      : ["Intercept", [["Raw", D.horvathIntercept], ["In years", `21 × ${D.horvathIntercept} + 20 = ${r.v.toFixed(2)}`]]];
  if (r.rest) return [r.id, [["Contribution", signed(r.v, 2) + " y"], ["Running total", r.x1.toFixed(1) + " y"]]];
  const a = ann(r.id), bp = bpOf(r.id);
  const rows = [["Gene", a.gene || "intergenic"], ["Chromosome", a.chr ? `chr${a.chr}` : "–"], ["Weight", r.w], ["β (this person)", r.b.toFixed(4)]];
  if (REF_NAME[mode]) rows.push([REF_NAME[mode], r.ref.toFixed(4)]);
  rows.push(["Contribution", signed(r.v, 2) + " y"]);
  if (c === "Horvath") rows.push(["Raw (transformed)", signed(r.raw, 4)]);
  rows.push(["Running total", r.x1.toFixed(1) + " y"]);
  if (bp) rows.push(["Bend", bp.kind === "straight" ? "none (straight)" : `${bp.kind} at ${bp.t} y`]);
  return [r.id, rows];
}

function renderWaterfall() {
  const c = ui.clock, svg = d3.select("#waterfall"), mode = ui.wfMode;
  svg.selectAll("*").remove();
  document.querySelectorAll("[data-wf]").forEach(b => b.setAttribute("aria-pressed", b.dataset.wf === mode));
  const opts = [15, 30, c === "Hannum" ? 71 : 60];
  if (!opts.includes(ui.wfTop)) ui.wfTop = 15;
  segButtons("wf-top", opts.map(n => [n, n === 71 ? "All 71" : `Top ${n}`]), ui.wfTop, n => { ui.wfTop = n; render(); });
  legend("legend-wf", [[mode === "trend" ? "above its young trend" : "pushes older", "var(--up)"], [mode === "trend" ? "behind its young trend" : "pushes younger", "var(--down)"],
    ["start → prediction", "var(--ink)"], ["real age", "var(--ink)", "dash"]]);
  $("wf-mode").textContent = {
    trend: `vs. young trend: each bar is weight × (this person's β − the β the CpG's young-age trend predicts at their age), with the trend fitted on people under ${ui.lin}. The bars lead from the prediction the young trends would give to the actual prediction.`,
    diff: "vs. average person: each bar is weight × (this person's β − mean β of all 656 people). The bars lead from the average person's prediction to this person's.",
    raw: "Raw w × β: each bar is the full weight × β term; the bars plus intercept add up to the prediction.",
  }[mode];
  $("wf-scale").textContent = "";
  if (ui.person == null) {
    svg.attr("viewBox", `0 0 ${W4} 60`);
    svg.append("text").attr("class", "lbl-text").attr("x", W4 / 2).attr("y", 34).attr("text-anchor", "middle").text("Select a person in view 1 to see their contributions.");
    $("wf-note").textContent = ""; return;
  }
  const j = ui.person, s = S[j], rows = waterfallRows(c, j), pred = rows[rows.length - 1], start = rows[0];
  const h = rows.length * ROW, H = m4.t + h + m4.b, yRow = i => m4.t + i * ROW;
  svg.attr("viewBox", `0 0 ${W4} ${H}`);
  const x = d3.scaleLinear().domain(d3.extent([...(mode === "raw" ? [0] : []), s.age, ...rows.flatMap(r => [r.x0, r.x1])])).nice().range([m4.l, W4 - m4.r]);
  svg.append("g").attr("class", "gridline").attr("transform", `translate(0,${m4.t})`).call(d3.axisTop(x).ticks(9).tickSize(-h).tickFormat(""));
  svg.append("g").attr("class", "axis").attr("transform", `translate(0,${m4.t})`).call(d3.axisTop(x).ticks(9).tickSizeOuter(0));
  svg.append("text").attr("class", "axis-title").attr("x", m4.l - 10).attr("y", m4.t - 10).attr("text-anchor", "end").text("years");
  svg.append("g").selectAll("line").data(rows.slice(0, -1)).join("line")
    .attr("x1", r => x(r.x1)).attr("x2", r => x(r.x1)).attr("y1", (_, i) => yRow(i) + ROW - 3).attr("y2", (_, i) => yRow(i + 1) + 3)
    .attr("stroke", "var(--text-muted)").attr("stroke-width", 0.75);
  const fill = { start: "var(--ink)", up: "var(--up)", down: "var(--down)", total: "var(--ink)" };
  const data = rows.map((r, i) => ({ r, i }));
  svg.append("g").selectAll("rect").data(data.filter(d => !d.r.marker)).join("rect")
    .attr("x", ({ r }) => x(Math.min(r.x0, r.x1))).attr("width", ({ r }) => Math.max(1.5, Math.abs(x(r.x1) - x(r.x0))))
    .attr("y", ({ i }) => yRow(i) + 3).attr("height", ROW - 6).attr("rx", 3)
    .attr("fill", ({ r }) => fill[r.kind]).attr("opacity", ({ r }) => r.kind === "start" || r.kind === "total" ? 0.85 : 1)
    .attr("stroke", ({ r }) => r.id === ui.cpg ? "var(--ink)" : null).attr("stroke-width", 1.5);
  svg.append("g").selectAll("circle").data(data.filter(d => d.r.marker)).join("circle")
    .attr("cx", ({ r }) => x(r.v)).attr("cy", ({ i }) => yRow(i) + ROW / 2).attr("r", 5.5).attr("fill", "var(--ink)").attr("stroke", "var(--surface-1)").attr("stroke-width", 2);
  svg.append("g").selectAll("rect").data(data).join("rect")
    .attr("x", 0).attr("width", W4).attr("y", ({ i }) => yRow(i)).attr("height", ROW).attr("fill", "transparent")
    .attr("class", ({ r }) => isCpgRow(r) ? "hit" : null)
    .on("mousemove", (ev, { r }) => { const [t, rr] = wfTip(c, r); showTip(ev, t, rr); }).on("mouseleave", hideTip)
    .on("click", (_, { r }) => { if (isCpgRow(r)) selectCpg(r.id, true); });
  svg.append("g").selectAll("text").data(rows).join("text")
    .attr("x", m4.l - 10).attr("y", (_, i) => yRow(i) + ROW / 2 + 4).attr("text-anchor", "end")
    .attr("class", r => isCpgRow(r) ? "lbl-text" : "lbl-strong")
    .text(r => isCpgRow(r) ? `${gene(r.id)}  ${r.id}${bpOf(r.id)?.kind === "flattens" ? "  ◆" : ""}` : r.id);
  if (start.marker) svg.append("text").attr("class", "lbl-text halo").attr("x", x(start.v) + 9).attr("y", yRow(0) + ROW / 2 + 4).text(start.v.toFixed(1) + " y");
  svg.append("text").attr("class", "lbl-strong halo").attr("x", x(pred.v) + 9).attr("y", yRow(rows.length - 1) + ROW / 2 + 4).text(pred.v.toFixed(1) + " y");
  svg.append("line").attr("x1", x(s.age)).attr("x2", x(s.age)).attr("y1", m4.t).attr("y2", m4.t + h)
    .attr("stroke", "var(--ink)").attr("stroke-width", 1.5).attr("stroke-dasharray", "4 3").attr("pointer-events", "none");
  svg.append("text").attr("class", "lbl-strong").attr("x", x(s.age)).attr("y", m4.t + h + 18).attr("text-anchor", "middle").text(`real age ${s.age}`);

  const behind = rows.filter(r => r.kind === "down").length, ahead = rows.filter(r => r.kind === "up").length;
  const notes = [];
  if (mode === "trend") notes.push(`If every CpG kept its young trend, ${c} would predict ${start.v.toFixed(1)} y (error ${signed(start.v - s.age)} y). CpGs moving off their trend change that by ${signed(pred.v - start.v)} y to ${pred.v.toFixed(1)} y (error ${signed(pred.v - s.age)} y). ${behind} bars are behind, ${ahead} ahead.`);
  else if (mode === "diff") notes.push(`Compared with the average person this prediction is ${signed(pred.v - avgPred[c])} y; it misses the real age by ${signed(pred.v - s.age)} y.`);
  else notes.push(`The bars add up to the predicted age, ${pred.v.toFixed(1)} y (error ${signed(pred.v - s.age)} y).`);
  notes.push("◆ marks CpGs with a clear flattening bend.");
  if (c === "Horvath") notes.push("Horvath values are converted from transformed space (× 21 years); exact for adults over 20, raw value in the tooltip.");
  $("wf-note").textContent = notes.join(" ");
}

// ---------- 3 · Aging DNA ----------
const W5 = 760, H5 = 340, m5 = { t: 14, r: 70, b: 42, l: 56 };
const x5 = d3.scaleLinear().domain([15, 105]).range([m5.l, W5 - m5.r]);
const stick = (bp, a) => bp.a + bp.before / 10 * a + (bp.after - bp.before) / 10 * Math.max(0, a - bp.t);

function renderCpgCard(ix) {
  const id = ui.cpg, a = ann(id), bp = bpOf(id), c = ui.clock, card = $("cpg-card"), kids = [];
  kids.push(el("h3", null, a.gene || "intergenic"), el("div", "cg", id));
  const strong = bp && bp.bic > BIC_STRONG;
  const b = el("span", "badge" + (bp?.kind === "flattens" ? " sat" : ""));
  b.textContent = !bp ? "No fit" : bp.kind === "straight" ? (strong ? "Bends, but slopes too small to classify" : "No clear bend") : `◆ ${bp.kind[0].toUpperCase() + bp.kind.slice(1)} at ${bp.t} y`;
  kids.push(b);
  const dl = el("dl", "kv"), add = (k, v) => dl.append(el("dt", null, k), el("dd", null, v));
  add("Location", a.chr ? `chr${a.chr}${a.pos ? ":" + a.pos.toLocaleString("en") : ""}` : "–");
  add("Gene region", a.region || "–");
  add("CpG island", (a.island || "–").replace("_", " "));
  CLOCKS.forEach(cl => add(`${cl} weight`, id in weightOf[cl] ? `${weightOf[cl][id]}` + (cl === "Horvath" ? ` (${signed(21 * weightOf[cl][id], 2)} y per unit β)` : "") : "not in clock"));
  if (bp) {
    add("Best breakpoint", `${bp.t} y`);
    add("Slope before / after", `${signed(bp.before * 100, 2)} / ${signed(bp.after * 100, 2)} %β/dec`);
    add("Evidence (ΔBIC)", `${signed(bp.bic, 1)}${strong ? " · strong" : " · weak"}`);
  }
  kids.push(dl);
  if (id in weightOf[c]) {
    const r = deficitFor(c, ui.group, ix).rows.find(r => r.id === id), keep = el("div", "keep");
    keep.append(el("p", "caption", `Age-signal deficit at ${ui.group} (${c}): ${signed(r.d, 2)} y. ${r.d < 0 ? "This CpG holds the prediction back." : "This CpG is ahead of its young trend."}`));
    kids.push(keep);
  }
  card.replaceChildren(...kids);
}

function renderDna(ix) {
  const id = ui.cpg, i = cpgIndex[id], bp = bpOf(id), tr = trend[i];
  if (document.activeElement !== $("f-cpg")) $("f-cpg").value = id;
  $("v-age").textContent = ui.age + " y";
  const svg = d3.select("#dna-chart"); svg.selectAll("*").remove();
  const shown = ix.length ? ix : d3.range(N);
  const ext = d3.extent([...shown.map(j => beta[i][j]), tr.a + tr.b * 19, tr.a + tr.b * 101]);
  const y = d3.scaleLinear().domain(ext).nice().range([H5 - m5.b, m5.t]);
  svg.append("rect").attr("x", x5(ui.lin)).attr("width", x5(105) - x5(ui.lin)).attr("y", m5.t).attr("height", H5 - m5.b - m5.t).attr("fill", "var(--surface-3)").attr("opacity", 0.6);
  axes(svg, x5, y, W5, H5, m5, { xTitle: "Real age", yTitle: `Methylation β of ${id}` });
  svg.append("g").selectAll("circle").data(ix).join("circle")
    .attr("cx", j => x5(S[j].age)).attr("cy", j => y(beta[i][j])).attr("r", 3.4)
    .attr("fill", col(ui.clock)).attr("fill-opacity", 0.35).attr("stroke", "var(--surface-1)").attr("stroke-width", 0.6);
  // Young trend, solid where it was fitted and dashed where it is extrapolated.
  svg.append("line").attr("x1", x5(19)).attr("x2", x5(ui.lin)).attr("y1", y(tr.a + tr.b * 19)).attr("y2", y(tr.a + tr.b * ui.lin)).attr("stroke", "var(--trend)").attr("stroke-width", 2.5);
  svg.append("line").attr("x1", x5(ui.lin)).attr("x2", x5(101)).attr("y1", y(tr.a + tr.b * ui.lin)).attr("y2", y(tr.a + tr.b * 101)).attr("stroke", "var(--trend)").attr("stroke-width", 2.5).attr("stroke-dasharray", "7 4");
  svg.append("text").attr("class", "lbl-strong halo").attr("x", x5(101) + 6).attr("y", y(tr.a + tr.b * 101) + 4).text("young trend");
  if (bp) {
    const kc = kindCol(bp.kind);
    svg.append("path").attr("d", d3.line()([19, bp.t, 101].map(a => [x5(a), y(stick(bp, a))]))).attr("fill", "none").attr("stroke", bp.kind === "straight" ? "var(--ink)" : kc).attr("stroke-width", 2.5);
    svg.append("circle").attr("cx", x5(bp.t)).attr("cy", y(stick(bp, bp.t))).attr("r", 5).attr("fill", bp.kind === "straight" ? "var(--ink)" : kc).attr("stroke", "var(--surface-1)").attr("stroke-width", 2);
    svg.append("text").attr("class", "lbl-strong halo").attr("x", x5(bp.t)).attr("y", y(stick(bp, bp.t)) - 10).attr("text-anchor", "middle").text(`bend ${bp.t} y`);
  }
  const near = ix.filter(j => Math.abs(S[j].age - ui.age) <= 2.5), atAge = near.length ? d3.mean(near, j => beta[i][j]) : null;
  svg.append("line").attr("x1", x5(ui.age)).attr("x2", x5(ui.age)).attr("y1", m5.t).attr("y2", H5 - m5.b).attr("stroke", "var(--text-muted)").attr("pointer-events", "none");
  svg.append("text").attr("class", "lbl-strong halo").attr("x", x5(ui.age) + (ui.age > 85 ? -6 : 6)).attr("text-anchor", ui.age > 85 ? "end" : "start").attr("y", m5.t + 12)
    .text(atAge == null ? `age ${ui.age}: nobody` : `age ${ui.age}: mean β ${atAge.toFixed(3)} vs. trend ${(tr.a + tr.b * ui.age).toFixed(3)}`);
  const pts = ix.map(j => [x5(S[j].age), y(beta[i][j])]);
  if (pts.length) {
    const vor = d3.Delaunay.from(pts).voronoi([m5.l, m5.t, W5 - m5.r, H5 - m5.b]);
    svg.append("g").selectAll("path").data(ix).join("path").attr("class", "hit").attr("d", (_, k) => vor.renderCell(k)).attr("fill", "transparent")
      .on("mousemove", (ev, j) => showTip(ev, S[j].id, [["Real age", S[j].age + " y"], ["β", beta[i][j].toFixed(4)], ["Young trend β", expected(i, j).toFixed(4)], [`${ui.clock} error`, signed(err(ui.clock, j)) + " y"]]))
      .on("mouseleave", hideTip).on("click", (_, j) => { ui.person = j; render(); });
  }
  if (ui.person != null && passes(ui.person)) {
    const j = ui.person;
    svg.append("circle").attr("cx", x5(S[j].age)).attr("cy", y(beta[i][j])).attr("r", 7.5).attr("fill", "none").attr("stroke", "var(--ink)").attr("stroke-width", 2.5).attr("pointer-events", "none");
  }
  legend("legend-dna", [["person", col(ui.clock)], [`young trend (fit < ${ui.lin} y, dashed = extrapolated)`, "var(--trend)", "line"],
    ["broken-stick fit", bp && bp.kind !== "straight" ? kindCol(bp.kind) : "var(--ink)", "line"], ...(ui.person != null ? [["selected person", "var(--ink)", "ring"]] : [])]);
}

// ---------- 4 · Bends ----------
const W6 = 600, H6 = 420, m6 = { t: 12, r: 20, b: 44, l: 56 };
function renderBends() {
  const c = ui.clock, svg = d3.select("#bend-chart"); svg.selectAll("*").remove();
  const rows = D.weights[c].cpgs.map(id => ({ id, ...bpOf(id), wy: Math.abs(weightOf[c][id]) * K(c) })).filter(r => r.t != null);
  const x = d3.scaleLinear().domain([38, 92]).range([m6.l, W6 - m6.r]);
  const y = d3.scaleLinear().domain(d3.extent([...rows.map(r => r.bic), BIC_STRONG + 4])).nice().range([H6 - m6.b, m6.t]);
  svg.append("rect").attr("x", m6.l).attr("width", W6 - m6.l - m6.r).attr("y", m6.t).attr("height", y(BIC_STRONG) - m6.t).attr("fill", "var(--wedge)");
  axes(svg, x, y, W6, H6, m6, { xTitle: "Best breakpoint age (years)", yTitle: "Evidence for a bend (ΔBIC vs. straight line)" });
  svg.append("line").attr("x1", m6.l).attr("x2", W6 - m6.r).attr("y1", y(BIC_STRONG)).attr("y2", y(BIC_STRONG)).attr("stroke", "var(--ink)");
  svg.append("text").attr("class", "lbl-strong halo").attr("x", W6 - m6.r - 6).attr("y", y(BIC_STRONG) - 6).attr("text-anchor", "end").text(`strong evidence (ΔBIC > ${BIC_STRONG})`);
  svg.append("line").attr("x1", m6.l).attr("x2", W6 - m6.r).attr("y1", y(0)).attr("y2", y(0)).attr("stroke", "var(--axis)");
  const r = d3.scaleSqrt().domain([0, d3.max(rows, d => d.wy)]).range([2, 12]);
  const order = [...rows].sort((a, b) => (a.kind !== "straight") - (b.kind !== "straight") || b.wy - a.wy);
  svg.append("g").selectAll("circle").data(order, d => d.id).join("circle")
    .attr("cx", d => x(d.t)).attr("cy", d => y(d.bic)).attr("r", d => r(d.wy))
    .attr("fill", d => kindCol(d.kind)).attr("fill-opacity", d => d.kind === "straight" ? 0.55 : 0.9)
    .attr("stroke", "var(--surface-1)").attr("stroke-width", 1.2).attr("class", "hit")
    .on("mousemove", (ev, d) => showTip(ev, nameOf(d.id), [["Breakpoint", d.t + " y"], ["Slope before", signed(d.before * 100, 2) + " %β/dec"], ["Slope after", signed(d.after * 100, 2) + " %β/dec"],
      ["ΔBIC", signed(d.bic, 1)], ["Class", d.kind], ["|weight| in years", fmt(d.wy, 2)]]))
    .on("mouseleave", hideTip).on("click", (_, d) => selectCpg(d.id, true));
  const sel = rows.find(d => d.id === ui.cpg);
  if (sel) svg.append("circle").attr("cx", x(sel.t)).attr("cy", y(sel.bic)).attr("r", r(sel.wy) + 4).attr("fill", "none").attr("stroke", "var(--ink)").attr("stroke-width", 2).attr("pointer-events", "none");
  const top = [...rows].sort((a, b) => b.bic - a.bic);
  top.filter(d => d.bic > BIC_STRONG).slice(0, 3).forEach(d => svg.append("text").attr("class", "lbl-strong halo")
    .attr("x", x(d.t) + r(d.wy) + 5).attr("y", y(d.bic) + 4).text(gene(d.id)));
  const count = k => rows.filter(d => d.kind === k).length;
  legend("legend-bend", [[`flattens (${count("flattens")})`, "var(--down)"], [`steepens (${count("steepens")})`, "var(--up)"], [`reverses (${count("reverses")})`, "var(--reverse)"],
    [`no clear bend (${count("straight")})`, "var(--dot)"], ["selected", "var(--ink)", "ring"]]);
  $("bend-list").replaceChildren(...top.slice(0, 8).map(d => {
    const li = el("li"); if (d.id === ui.cpg) li.className = "sel";
    const nm = el("div", "nm"); nm.append(el("b", null, gene(d.id)), el("span", null, d.id));
    const kp = el("div", "kp", `ΔBIC ${fmt(d.bic, 1)} · ${d.t} y`), trk = el("div", "track"), sp = el("span");
    sp.style.width = Math.max(2, Math.min(100, d.bic / top[0].bic * 100)) + "%"; sp.style.background = kindCol(d.kind);
    trk.append(sp); kp.append(trk);
    li.append(nm, kp); li.tabIndex = 0; li.title = d.kind;
    li.onclick = () => selectCpg(d.id, true);
    li.onkeydown = e => { if (e.key === "Enter") selectCpg(d.id, true); };
    return li;
  }));
  const strong = rows.filter(d => d.bic > BIC_STRONG).length;
  $("bend-caption").textContent = `Only ${strong} of ${rows.length} ${c} CpGs bend with strong evidence. Most clock CpGs follow a straight line across 19–101 y within their noise, so the old-age deficit is not driven by a few clearly saturating CpGs.`;
}

// ---------- 5 · Deficit ----------
const W7 = 900, m7 = { t: 30, r: 40, b: 36, l: 230 }, TOP7 = 15;
function renderDeficit(ix) {
  const c = ui.clock, r = deficitFor(c, ui.group, ix);
  segButtons("d-group", Object.keys(GROUPS).map(g => [g, g]), ui.group, g => { ui.group = g; render(); });
  $("v-lin").textContent = ui.lin + " y";
  const behindRows = r.rows.filter(x => x.d < 0), top10 = d3.sum(behindRows.slice(0, 10), x => x.d) / r.behind;
  const tiles = [
    [`People ${ui.group}`, r.g.length, `mean error ${signed(r.meanErr)} y`],
    ["Error with young trends", Number.isFinite(r.trendErr) ? signed(r.trendErr) + " y" : "–", "compression of the clock"],
    ["Net age-signal deficit", Number.isFinite(r.total) ? signed(r.total) + " y" : "–", `behind ${signed(r.behind)} · ahead ${signed(r.ahead)}`],
    ["Top 10 behind CpGs carry", pct(top10), `of the ${signed(r.behind)} y behind`],
  ];
  $("d-kpis").replaceChildren(...tiles.map(([l, v, d]) => { const m = el("div", "mini"); m.append(el("div", "label", l), el("div", "value", v), el("div", "delta", d)); return m; }));
  if (r.g.length && r.g.length < 20) $("d-kpis").children[0].append(el("span", "warn", "small group, interpret with caution"));
  legend("legend-deficit", [["behind its young trend (holds prediction back)", "var(--down)"], ["ahead of its young trend", "var(--up)"]]);
  const svg = d3.select("#deficit-chart"); svg.selectAll("*").remove();
  if (!r.g.length) {
    svg.attr("viewBox", `0 0 ${W7} 60`);
    svg.append("text").attr("class", "lbl-text").attr("x", W7 / 2).attr("y", 34).attr("text-anchor", "middle").text("Nobody in this age group matches the filters.");
    $("d-note").textContent = ""; return;
  }
  const top = r.rows.slice(0, TOP7), ROW7 = 22, h = top.length * ROW7, H = m7.t + h + m7.b;
  svg.attr("viewBox", `0 0 ${W7} ${H}`);
  const ext = d3.max(top, d => Math.abs(d.d)) * 1.1;
  const x = d3.scaleLinear().domain([-ext, ext]).nice().range([m7.l, W7 - m7.r]);
  const y = d3.scaleBand().domain(top.map(d => d.id)).range([m7.t, m7.t + h]).padding(0.28);
  svg.append("g").attr("class", "gridline").attr("transform", `translate(0,${m7.t})`).call(d3.axisTop(x).ticks(8).tickSize(-h).tickFormat(""));
  svg.append("g").attr("class", "axis").attr("transform", `translate(0,${m7.t})`).call(d3.axisTop(x).ticks(8).tickSizeOuter(0));
  svg.append("text").attr("class", "axis-title").attr("x", (W7 + m7.l - m7.r) / 2).attr("y", H - 8).attr("text-anchor", "middle").text(`Age-signal deficit at ${ui.group} (years)`);
  svg.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", m7.t).attr("y2", m7.t + h).attr("stroke", "var(--ink)");
  svg.append("g").selectAll("rect").data(top).join("rect")
    .attr("x", d => x(Math.min(0, d.d))).attr("width", d => Math.max(1.5, Math.abs(x(d.d) - x(0)))).attr("y", d => y(d.id)).attr("height", y.bandwidth()).attr("rx", 3)
    .attr("fill", d => d.d >= 0 ? "var(--up)" : "var(--down)").attr("stroke", d => d.id === ui.cpg ? "var(--ink)" : null).attr("stroke-width", 1.5);
  svg.append("g").selectAll("rect").data(top).join("rect").attr("class", "hit")
    .attr("x", 0).attr("width", W7).attr("y", d => y(d.id) - y.step() * y.paddingInner() / 2).attr("height", y.step()).attr("fill", "transparent")
    .on("mousemove", (ev, d) => { const bp = bpOf(d.id); showTip(ev, nameOf(d.id), [["Deficit", signed(d.d, 2) + " y"], ["Weight", weightOf[c][d.id]], ["Bend", bp?.kind === "straight" ? "none" : `${bp?.kind} at ${bp?.t} y`]]); })
    .on("mouseleave", hideTip).on("click", (_, d) => selectCpg(d.id, true));
  svg.append("g").selectAll("text").data(top).join("text").attr("class", "lbl-text")
    .attr("x", m7.l - 10).attr("y", d => y(d.id) + y.bandwidth() / 2 + 4).attr("text-anchor", "end")
    .text(d => `${gene(d.id)}  ${d.id}${bpOf(d.id)?.kind === "flattens" ? "  ◆" : ""}`);
  top.slice(0, 3).forEach(d => svg.append("text").attr("class", "lbl-strong halo")
    .attr("x", x(d.d) + (d.d >= 0 ? 6 : -6)).attr("text-anchor", d.d >= 0 ? "start" : "end").attr("y", y(d.id) + y.bandwidth() / 2 + 4).text(signed(d.d, 2)));

  const nFlat = top.filter(d => bpOf(d.id)?.kind === "flattens").length;
  const notes = [`${nFlat} of the top ${TOP7} CpGs have a clear flattening bend (◆). The bars of all ${r.rows.length} CpGs add up to ${signed(r.total, 2)} y = mean prediction − mean young-trend prediction.`];
  const ref = P.deficitSummary?.[`${c}|${ui.group}`];
  if (ref && filtersOff() && ui.lin === P.linearMax) {
    const diff = Math.abs(ref.totalDeficit - r.total);
    notes.push(diff < 0.02 && ref.n === r.g.length
      ? `✓ Matches scripts/04_phase2_analysis.py (n = ${ref.n}, total ${signed(ref.totalDeficit, 2)} y, difference ${diff.toFixed(3)} y).`
      : `⚠ Differs from scripts/04_phase2_analysis.py (script: n = ${ref.n}, total ${signed(ref.totalDeficit, 2)} y).`);
  }
  $("d-note").textContent = notes.join(" ");
}

// ---------- Orchestration ----------
function selectCpg(id, scroll) {
  if (!(id in cpgIndex)) return;
  ui.cpg = id; render();
  if (scroll) $("dna").scrollIntoView({ behavior: "smooth", block: "start" });
}

function render() {
  hideTip();
  if (!trend || trend.lin !== ui.lin) fitTrend(ui.lin);
  document.querySelectorAll(".clock-seg button").forEach(b => b.setAttribute("aria-pressed", b.dataset.clock === ui.clock));
  const ix = d3.range(N).filter(passes);
  $("fb-count").replaceChildren(el("b", null, ix.length), ` of ${N} people`);
  renderOverview(ix);
  renderPicker(ix);
  renderPerson();
  renderWaterfall();
  renderCpgCard(ix);
  renderDna(ix);
  renderBends();
  renderDeficit(ix);
}

// ---------- Wiring ----------
[...new Set(S.map(s => s.ethnicity))].sort().forEach(e => $("f-eth").append(new Option(e, e)));
$("cpg-list").replaceChildren(...cpgs.map(id => {
  const o = document.createElement("option"); o.value = id;
  const bp = bpOf(id);
  o.label = [gene(id), ...CLOCKS.filter(c => id in weightOf[c]), ...(bp && bp.kind !== "straight" ? [bp.kind] : [])].join(" · ");
  return o;
}));
const geneToCpg = {};
cpgs.forEach(id => { const g = ann(id).gene; if (g && !(g.toUpperCase() in geneToCpg)) geneToCpg[g.toUpperCase()] = id; });

document.querySelectorAll(".clock-seg button").forEach(b => b.addEventListener("click", () => { ui.clock = b.dataset.clock; render(); }));
$("f-sex").addEventListener("input", e => { ui.sex = e.target.value; render(); });
$("f-eth").addEventListener("input", e => { ui.eth = e.target.value; render(); });
$("f-amin").addEventListener("input", e => { ui.amin = +e.target.value || 0; render(); });
$("f-amax").addEventListener("input", e => { ui.amax = e.target.value === "" ? 120 : +e.target.value; render(); });
$("b-reset").addEventListener("click", () => {
  Object.assign(ui, { sex: "all", eth: "all", amin: 0, amax: 120, group: "80+", lin: P.linearMax || 65 });
  $("f-sex").value = "all"; $("f-eth").value = "all"; $("f-amin").value = 0; $("f-amax").value = 120; $("f-lin").value = ui.lin;
  render();
});
document.querySelectorAll("[data-pick]").forEach(b => b.addEventListener("click", () => quickPick(b.dataset.pick)));
document.querySelectorAll("[data-wf]").forEach(b => b.addEventListener("click", () => { ui.wfMode = b.dataset.wf; render(); }));
$("f-cpg").addEventListener("input", e => {
  const v = e.target.value.trim(), id = v in cpgIndex ? v : geneToCpg[v.toUpperCase()];
  if (id && id !== ui.cpg) { ui.cpg = id; render(); }
});
$("f-cpg").addEventListener("change", e => { e.target.value = ui.cpg; });
$("f-age").addEventListener("input", e => { ui.age = +e.target.value; renderDna(d3.range(N).filter(passes)); });
$("f-lin").addEventListener("input", e => { ui.lin = +e.target.value; render(); });

$("b-theme").addEventListener("click", () => {
  const root = document.documentElement;
  const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  root.dataset.theme = dark ? "light" : "dark";
  try { localStorage.setItem("ec-theme", root.dataset.theme); } catch (e) { /* file:// may block storage */ }
});
const navLinks = [...document.querySelectorAll(".nav a")];
const io = new IntersectionObserver(entries => entries.forEach(en => {
  if (en.isIntersecting) navLinks.forEach(a => a.classList.toggle("active", a.getAttribute("href") === "#" + en.target.id));
}), { rootMargin: "-35% 0px -60% 0px" });
document.querySelectorAll("main section[id]").forEach(s => io.observe(s));

// Optional URL parameters, e.g. phase2_explorer.html?clock=Hannum&group=85%2B&theme=dark
const qs = new URLSearchParams(location.search);
if (CLOCKS.includes(qs.get("clock"))) ui.clock = qs.get("clock");
if (qs.get("group") in GROUPS) ui.group = qs.get("group");
if (["light", "dark"].includes(qs.get("theme"))) document.documentElement.dataset.theme = qs.get("theme");

// Start with the CpG that falls furthest behind its young trend at 80+ and a typical 85+ person.
fitTrend(ui.lin);
ui.cpg = d3.least(deficitFor(ui.clock, "80+", d3.range(N)).rows, r => r.d)?.id || cpgs[0];
quickPick("typical85");
if (ui.person == null) render();
