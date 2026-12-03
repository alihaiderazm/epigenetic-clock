const D = window.CLOCK_DATA;
const S = D.samples;
const N = S.length;
const CLOCKS = ["Horvath", "Hannum"];
const DROP_STEPS = [0, 0.05, 0.1, 0.2, 0.3, 0.5];
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const colorOf = c => css(c === "Horvath" ? "--horvath" : "--hannum");
const ageBand = a => a < 40 ? "<40" : a < 50 ? "40-49" : a < 60 ? "50-59" : a < 70 ? "60-69" : a < 80 ? "70-79" : "80+";
S.forEach(s => s.ageBand = ageBand(s.age));

const cpgs = Object.keys(D.betas);
const cpgIndex = Object.fromEntries(cpgs.map((c, i) => [c, i]));
const beta = cpgs.map(c => Float32Array.from(D.betas[c]));
const median = cpgs.map(c => D.medians[c]);
const antiTrafo = x => x < 0 ? 21 * Math.exp(x) - 1 : 21 * x + 20;

let seed = 1;
function mulberry32(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
let Z, U;
function draw() {
  const r = mulberry32(seed++);
  Z = cpgs.map(() => { const z = new Float32Array(N); for (let j = 0; j < N; j++) { const u1 = r() || 1e-9, u2 = r(); z[j] = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2); } return z; });
  U = cpgs.map(() => r());
}
draw();

function predictAll(clock, sd, drop) {
  const w = D.weights[clock].w, idx = D.weights[clock].cpgs.map(c => cpgIndex[c]);
  const out = new Float64Array(N);
  for (let j = 0; j < N; j++) {
    let s = clock === "Horvath" ? D.horvathIntercept : 0;
    for (let k = 0; k < idx.length; k++) {
      const i = idx[k];
      let b;
      if (U[i] < drop) b = median[i];
      else if (sd > 0) b = Math.min(1, Math.max(0, beta[i][j] + sd * Z[i][j]));
      else b = beta[i][j];
      s += w[k] * b;
    }
    out[j] = clock === "Horvath" ? antiTrafo(s) : s;
  }
  return out;
}
const base = Object.fromEntries(CLOCKS.map(c => [c, predictAll(c, 0, 0)]));
CLOCKS.forEach(c => {
  const maxDiff = d3.max(S, (s, j) => Math.abs(s[c] - base[c][j]));
  console.info(`${c}: browser vs Python max |diff| = ${maxDiff.toFixed(3)} years`);
});

const $ = id => document.getElementById(id);
const ethnicities = [...new Set(S.map(s => s.ethnicity))].sort();
ethnicities.forEach(e => { const o = document.createElement("option"); o.value = e; o.textContent = e; $("f-eth").append(o); });
const ui = { person: null, cpg: null, wfMode: "diff", age: 70 };
let cur = base;

const state = () => ({
  ...ui,
  clock: $("f-clock").value, sex: $("f-sex").value, eth: $("f-eth").value,
  amin: +$("f-amin").value, amax: +$("f-amax").value, thr: +$("f-thr").value,
  noise: +$("f-noise").value, drop: DROP_STEPS[+$("f-drop").value], group: $("f-group").value,
});
const passes = (s, st, skip) =>
  (skip === "sex" || st.sex === "all" || s.sex === st.sex) &&
  (skip === "ethnicity" || st.eth === "all" || s.ethnicity === st.eth) &&
  s.age >= st.amin && s.age <= st.amax;

function stats(ix, pred) {
  if (!ix.length) return null;
  const err = ix.map(j => pred[j] - S[j].age), ages = ix.map(j => S[j].age), p = ix.map(j => pred[j]);
  const abs = err.map(Math.abs);
  const mA = d3.mean(ages), mP = d3.mean(p);
  const r = ix.length > 2 ? d3.sum(ix, (_, k) => (ages[k] - mA) * (p[k] - mP)) /
    Math.sqrt(d3.sum(ages, a => (a - mA) ** 2) * d3.sum(p, v => (v - mP) ** 2)) : NaN;
  return { n: ix.length, mae: d3.mean(abs), medae: d3.median(abs), bias: d3.mean(err), r };
}

const tip = $("tip");
function showTip(ev, rows) {
  tip.replaceChildren(...rows.map(([k, v]) => { const d = document.createElement("div"); const b = document.createElement("b"); b.textContent = k + ": "; d.append(b, String(v)); return d; }));
  tip.style.display = "block";
  const x = Math.min(ev.clientX + 14, innerWidth - tip.offsetWidth - 8), y = Math.min(ev.clientY + 14, innerHeight - tip.offsetHeight - 8);
  tip.style.left = x + "px"; tip.style.top = y + "px";
}
const hideTip = () => tip.style.display = "none";
const personRows = j => {
  const s = S[j], st = state();
  return [["Sample", s.id], ["Real age", s.age], ["Sex", s.sex], ["Ethnicity", s.ethnicity],
    [`${st.clock} predicted`, cur[st.clock][j].toFixed(1)], ["Error", (cur[st.clock][j] - s.age).toFixed(1) + " y"]];
};

function legend(el, items) {
  $(el).replaceChildren(...items.map(([label, color]) => { const s = document.createElement("span"); s.style.setProperty("--c", color); s.textContent = label; return s; }));
}

const W1 = 640, H1 = 460, m1 = { t: 10, r: 16, b: 44, l: 52 };
const sc = d3.select("#scatter");
const x1 = d3.scaleLinear().domain([10, 110]).range([m1.l, W1 - m1.r]);
const y1 = d3.scaleLinear().domain([10, 110]).range([H1 - m1.b, m1.t]);
sc.append("g").attr("class", "gridline").attr("transform", `translate(${m1.l},0)`).call(d3.axisLeft(y1).tickSize(-(W1 - m1.l - m1.r)).tickFormat(""));
sc.append("g").attr("class", "axis").attr("transform", `translate(0,${H1 - m1.b})`).call(d3.axisBottom(x1));
sc.append("g").attr("class", "axis").attr("transform", `translate(${m1.l},0)`).call(d3.axisLeft(y1));
sc.append("text").attr("class", "axis-title").attr("x", (W1 + m1.l) / 2).attr("y", H1 - 8).attr("text-anchor", "middle").text("Real (chronological) age");
sc.append("text").attr("class", "axis-title").attr("transform", `translate(14,${(H1 - m1.b) / 2}) rotate(-90)`).attr("text-anchor", "middle").text("Predicted age");
sc.append("line").attr("x1", x1(10)).attr("y1", y1(10)).attr("x2", x1(110)).attr("y2", y1(110)).attr("stroke", "var(--axis)").attr("stroke-width", 2).attr("stroke-dasharray", "4 4");
const gBand = sc.append("g"), gLinks = sc.append("g"), gDots = sc.append("g"), gSel = sc.append("g");

const W2 = 520, H2 = 460, m2 = { t: 10, r: 60, b: 44, l: 52 };
const rs = d3.select("#resid");
const x2 = d3.scaleLinear().domain([10, 110]).range([m2.l, W2 - m2.r]);
const y2 = d3.scaleLinear().domain([-35, 35]).range([H2 - m2.b, m2.t]);
rs.append("g").attr("class", "gridline").attr("transform", `translate(${m2.l},0)`).call(d3.axisLeft(y2).tickSize(-(W2 - m2.l - m2.r)).tickFormat(""));
rs.append("g").attr("class", "axis").attr("transform", `translate(0,${H2 - m2.b})`).call(d3.axisBottom(x2));
rs.append("g").attr("class", "axis").attr("transform", `translate(${m2.l},0)`).call(d3.axisLeft(y2));
rs.append("line").attr("x1", m2.l).attr("x2", W2 - m2.r).attr("y1", y2(0)).attr("y2", y2(0)).attr("stroke", "var(--axis)").attr("stroke-width", 2);
rs.append("text").attr("class", "axis-title").attr("x", (W2 + m2.l - m2.r) / 2).attr("y", H2 - 8).attr("text-anchor", "middle").text("Real age");
rs.append("text").attr("class", "axis-title").attr("transform", `translate(14,${(H2 - m2.b) / 2}) rotate(-90)`).attr("text-anchor", "middle").text("Residual (years)");
const gRDots = rs.append("g"), gRLines = rs.append("g"), gRSel = rs.append("g");

const W3 = 520, H3 = 300, m3 = { t: 10, r: 70, b: 40, l: 52 };
const pc = d3.select("#pert");
const x3 = d3.scaleLinear().domain([0, 0.1]).range([m3.l, W3 - m3.r]);
const y3 = d3.scaleLinear().range([H3 - m3.b, m3.t]);
const gP = pc.append("g");
pc.append("text").attr("class", "axis-title").attr("x", (W3 + m3.l - m3.r) / 2).attr("y", H3 - 6).attr("text-anchor", "middle").text("Measurement noise (SD of beta value)");
pc.append("text").attr("class", "axis-title").attr("transform", `translate(14,${(H3 - m3.b) / 2}) rotate(-90)`).attr("text-anchor", "middle").text("Mean absolute error (years)");

function renderPert(st) {
  gP.selectAll("*").remove();
  const rows = D.perturbation.filter(r => Math.abs(r.drop_frac - st.drop) < 1e-9);
  y3.domain([0, Math.max(10, d3.max(D.perturbation, r => r.mae) * 1.05)]).nice();
  gP.append("g").attr("class", "gridline").attr("transform", `translate(${m3.l},0)`).call(d3.axisLeft(y3).ticks(5).tickSize(-(W3 - m3.l - m3.r)).tickFormat(""));
  gP.append("g").attr("class", "axis").attr("transform", `translate(0,${H3 - m3.b})`).call(d3.axisBottom(x3).ticks(5));
  gP.append("g").attr("class", "axis").attr("transform", `translate(${m3.l},0)`).call(d3.axisLeft(y3).ticks(5));
  gP.append("line").attr("x1", x3(st.noise)).attr("x2", x3(st.noise)).attr("y1", m3.t).attr("y2", H3 - m3.b).attr("stroke", "var(--text-muted)").attr("stroke-dasharray", "3 3");
  CLOCKS.forEach(c => {
    const pts = rows.filter(r => r.clock === c).sort((a, b) => a.noise_sd - b.noise_sd);
    const col = colorOf(c);
    gP.append("path").datum(pts).attr("fill", "none").attr("stroke", col).attr("stroke-width", 2)
      .attr("d", d3.line().x(r => x3(r.noise_sd)).y(r => y3(r.mae)));
    gP.selectAll(null).data(pts).join("circle").attr("cx", r => x3(r.noise_sd)).attr("cy", r => y3(r.mae)).attr("r", 4)
      .attr("fill", col).attr("stroke", "var(--surface-1)").attr("stroke-width", 2)
      .on("mousemove", (ev, r) => showTip(ev, [["Clock", c], ["Noise SD", r.noise_sd], ["Missing CpGs", (r.drop_frac * 100) + "%"], ["MAE", r.mae.toFixed(2) + " y"], ["Bias", r.bias.toFixed(2) + " y"], ["r", r.r.toFixed(3)]]))
      .on("mouseleave", hideTip);
    const last = pts[pts.length - 1];
    if (last) gP.append("text").attr("x", x3(last.noise_sd) + 8).attr("y", y3(last.mae) + 4).attr("fill", "var(--text-secondary)").attr("font-size", 12).text(c);
  });
}

function render() {
  const st = state();
  $("v-thr").textContent = st.thr + " y";
  $("v-noise").textContent = st.noise.toFixed(3);
  $("v-drop").textContent = Math.round(st.drop * 100) + "%";
  const perturbed = st.noise > 0 || st.drop > 0;
  cur = perturbed ? Object.fromEntries(CLOCKS.map(c => [c, predictAll(c, st.noise, st.drop)])) : base;
  const pred = cur[st.clock], col = colorOf(st.clock);
  const ix = d3.range(N).filter(j => passes(S[j], st));

  legend("legend-scatter", [[`${st.clock}: off by more than ${st.thr} y`, col], [`within ${st.thr} y`, css("--neutral-dot")]]);
  legend("legend-resid", CLOCKS.map(c => [`${c} mean per band`, colorOf(c)]));
  legend("legend-pert", CLOCKS.map(c => [c, colorOf(c)]));

  const k = stats(ix, pred), kb = stats(ix, base[st.clock]);
  const big = ix.filter(j => Math.abs(pred[j] - S[j].age) > st.thr).length;
  const tiles = k ? [
    ["People shown", k.n, `of ${N}`],
    [`${st.clock} MAE`, k.mae.toFixed(1) + " y", perturbed ? `without perturbation ${kb.mae.toFixed(1)} y` : `median ${k.medae.toFixed(1)} y`],
    ["Bias (mean residual)", (k.bias > 0 ? "+" : "") + k.bias.toFixed(1) + " y", k.bias < 0 ? "predicts younger on average" : "predicts older on average"],
    ["Correlation r", k.r.toFixed(3), "predicted vs. real age"],
    [`Off by > ${st.thr} y`, big, `${(100 * big / k.n).toFixed(0)}% of shown`],
  ] : [["People shown", 0, "no one matches the filters"]];
  $("kpis").replaceChildren(...tiles.map(([l, v, d]) => {
    const el = document.createElement("div"); el.className = "card kpi";
    const a = document.createElement("div"); a.className = "label"; a.textContent = l;
    const b = document.createElement("div"); b.className = "value"; b.textContent = v;
    const c = document.createElement("div"); c.className = "delta"; c.textContent = d;
    el.append(a, b, c); return el;
  }));

  gBand.selectAll("*").remove();
  gBand.append("path").attr("fill", "var(--grid)").attr("opacity", 0.6)
    .attr("d", `M${x1(10)},${y1(10 + st.thr)} L${x1(110 - st.thr)},${y1(110)} L${x1(110)},${y1(110)} L${x1(110)},${y1(110 - st.thr)} L${x1(10 + st.thr)},${y1(10)} L${x1(10)},${y1(10)} Z`);

  gLinks.selectAll("line").data(perturbed ? ix : [], j => j).join("line")
    .attr("x1", j => x1(S[j].age)).attr("x2", j => x1(S[j].age))
    .attr("y1", j => y1(base[st.clock][j])).attr("y2", j => y1(pred[j]))
    .attr("stroke", "var(--text-muted)").attr("stroke-opacity", 0.35);

  const isBig = j => Math.abs(pred[j] - S[j].age) > st.thr;
  const order = [...ix].sort((a, b) => isBig(a) - isBig(b));
  gDots.selectAll("circle").data(order, j => j).join("circle")
    .attr("cx", j => x1(S[j].age)).attr("cy", j => y1(pred[j])).attr("r", j => isBig(j) ? 4.5 : 3.5)
    .attr("fill", j => isBig(j) ? col : "var(--neutral-dot)")
    .attr("stroke", "var(--surface-1)").attr("stroke-width", 1).style("cursor", "pointer")
    .raise();
  gDots.selectAll("circle").on("mousemove", (ev, j) => showTip(ev, personRows(j))).on("mouseleave", hideTip)
    .on("click", (_, j) => { ui.person = j; render(); });

  gRDots.selectAll("circle").data(ix, j => j).join("circle")
    .attr("cx", j => x2(S[j].age)).attr("cy", j => y2(Math.max(-35, Math.min(35, pred[j] - S[j].age))))
    .attr("r", 3).attr("fill", "var(--neutral-dot)").attr("opacity", 0.7)
    .on("mousemove", (ev, j) => showTip(ev, personRows(j))).on("mouseleave", hideTip)
    .on("click", (_, j) => { ui.person = j; render(); });
  gRLines.selectAll("*").remove();
  CLOCKS.forEach(c => {
    const bins = d3.rollups(ix, v => ({ n: v.length, m: d3.mean(v, j => cur[c][j] - S[j].age) }), j => Math.floor(S[j].age / 5) * 5)
      .filter(([, v]) => v.n >= 5).sort((a, b) => a[0] - b[0]);
    const cc = colorOf(c);
    gRLines.append("path").datum(bins).attr("fill", "none").attr("stroke", cc).attr("stroke-width", 2)
      .attr("d", d3.line().x(([a]) => x2(a + 2.5)).y(([, v]) => y2(v.m)));
    gRLines.selectAll(null).data(bins).join("circle").attr("cx", ([a]) => x2(a + 2.5)).attr("cy", ([, v]) => y2(v.m)).attr("r", 4)
      .attr("fill", cc).attr("stroke", "var(--surface-1)").attr("stroke-width", 2)
      .on("mousemove", (ev, [a, v]) => showTip(ev, [["Clock", c], ["Age band", `${a}-${a + 4}`], ["People", v.n], ["Mean residual", v.m.toFixed(2) + " y"]]))
      .on("mouseleave", hideTip);
    const last = bins[bins.length - 1];
    if (last) gRLines.append("text").attr("x", x2(last[0] + 2.5) + 8).attr("y", y2(last[1].m) + 4).attr("fill", "var(--text-secondary)").attr("font-size", 12).text(c);
  });

  const sel = ui.person != null && passes(S[ui.person], st) ? [ui.person] : [];
  gSel.selectAll("circle").data(sel).join("circle").attr("cx", j => x1(S[j].age)).attr("cy", j => y1(pred[j]))
    .attr("r", 8).attr("fill", "none").attr("stroke", "var(--select)").attr("stroke-width", 2).attr("pointer-events", "none");
  gRSel.selectAll("circle").data(sel).join("circle").attr("cx", j => x2(S[j].age)).attr("cy", j => y2(Math.max(-35, Math.min(35, pred[j] - S[j].age))))
    .attr("r", 7).attr("fill", "none").attr("stroke", "var(--select)").attr("stroke-width", 2).attr("pointer-events", "none");
  renderPerson();
  renderWaterfall(st);
  renderDna(st, ix);
  renderPert(st);
  renderTable(st);
}

function renderPerson() {
  const el = $("person-info");
  if (ui.person == null) {
    const p = document.createElement("p"); p.className = "note";
    p.textContent = "Click a dot in view 1 to see how every CpG pushes that person's predicted age up or down.";
    el.replaceChildren(p);
    return;
  }
  el.replaceChildren();
  const s = S[ui.person], dl = document.createElement("dl");
  const add = (k, v, color) => {
    const dt = document.createElement("dt"); dt.textContent = k;
    const dd = document.createElement("dd");
    if (color) { const sw = document.createElement("span"); sw.className = "swatch"; sw.style.background = color; dd.append(sw); }
    dd.append(v); dl.append(dt, dd);
  };
  add("Sample", s.id); add("Real age", s.age + " y"); add("Sex", s.sex); add("Ethnicity", s.ethnicity); add("Plate", s.plate);
  CLOCKS.forEach(c => {
    const e = cur[c][ui.person] - s.age, eb = base[c][ui.person] - s.age;
    add(c, `${cur[c][ui.person].toFixed(1)} y (error ${e > 0 ? "+" : ""}${e.toFixed(1)})` +
      (cur !== base ? `, without perturbation ${eb > 0 ? "+" : ""}${eb.toFixed(1)}` : ""), colorOf(c));
  });
  el.append(dl);
}

const W4 = 760, m4 = { t: 26, r: 64, b: 30, l: 150 }, ROW = 13, TOP_HORVATH = 18;
const wf = d3.select("#waterfall");
const x4 = d3.scaleLinear().range([m4.l, W4 - m4.r]);
const yearsPerUnit = c => c === "Horvath" ? 21 : 1;
const signed = (v, d = 2) => (v > 0 ? "+" : "") + v.toFixed(d);

const meanBeta = beta.map(col => d3.mean(col));
const avgLinear = Object.fromEntries(CLOCKS.map(c => {
  const { cpgs: ids, w } = D.weights[c];
  return [c, (c === "Horvath" ? D.horvathIntercept : 0) + d3.sum(ids, (id, n) => w[n] * meanBeta[cpgIndex[id]])];
}));
const avgPred = Object.fromEntries(CLOCKS.map(c => [c, c === "Horvath" ? antiTrafo(avgLinear[c]) : avgLinear[c]]));

function contributions(clock, j, mode) {
  const { cpgs: ids, w } = D.weights[clock], k = yearsPerUnit(clock);
  return ids.map((id, n) => {
    const i = cpgIndex[id], b = beta[i][j], m = meanBeta[i];
    const raw = mode === "diff" ? w[n] * (b - m) : w[n] * b;
    return { id, w: w[n], b, m, raw, v: k * raw };
  }).sort((a, b) => Math.abs(b.v) - Math.abs(a.v));
}

function waterfallRows(clock, j, mode) {
  let bars = contributions(clock, j, mode);
  if (clock === "Horvath" && bars.length > TOP_HORVATH) {
    const rest = bars.slice(TOP_HORVATH);
    bars = [...bars.slice(0, TOP_HORVATH),
      { id: `Other ${rest.length} CpGs`, rest: rest.length, raw: d3.sum(rest, d => d.raw), v: d3.sum(rest, d => d.v) }];
  }
  const rows = [];
  let run = 0;
  if (mode === "diff") {
    run = avgPred[clock];
    rows.push({ id: "Average person", kind: "start", marker: true, x0: run, x1: run, v: run });
  } else if (clock === "Horvath") {
    run = 20 + 21 * D.horvathIntercept;
    rows.push({ id: "Intercept", kind: "start", x0: 0, x1: run, v: run });
  }
  bars.forEach(d => { rows.push({ ...d, kind: d.v >= 0 ? "up" : "down", x0: run, x1: run + d.v }); run += d.v; });
  const p = base[clock][j];
  rows.push(mode === "diff"
    ? { id: "Predicted age", kind: "total", marker: true, x0: p, x1: p, v: p, linear: run }
    : { id: "Predicted age", kind: "total", x0: 0, x1: p, v: p, linear: run });
  return rows;
}

function wfTip(clock, r) {
  const s = S[ui.person];
  if (r.kind === "total") {
    const out = [["Predicted age", r.v.toFixed(2) + " y"], ["Real age", s.age + " y"], ["Error", signed(r.v - s.age, 1) + " y"]];
    if (ui.wfMode === "diff") out.push(["vs. average person", signed(r.v - avgPred[clock], 1) + " y"]);
    return out;
  }
  if (r.kind === "start" && ui.wfMode === "diff")
    return [["Average person", r.v.toFixed(2) + " y"], ["Meaning", "prediction with every CpG at its mean beta over all 656 people"]];
  if (r.kind === "start") return [["Intercept", D.horvathIntercept], ["In years", `21 × ${D.horvathIntercept} + 20 = ${r.v.toFixed(2)}`]];
  const out = [[r.rest ? "Group" : "CpG", r.id]];
  if (!r.rest) {
    out.push(["Weight", r.w], ["Beta", r.b.toFixed(4)]);
    if (ui.wfMode === "diff") out.push(["Mean beta", r.m.toFixed(4)], ["β − mean", signed(r.b - r.m, 4)]);
  }
  out.push(["Contribution", signed(r.v) + " y"]);
  if (clock === "Horvath") out.push([ui.wfMode === "diff" ? "Raw w × (β − mean)" : "Raw w × β", signed(r.raw, 4)]);
  out.push(["Running total", r.x1.toFixed(1) + " y"]);
  const sat = D.saturation?.[clock]?.[r.id];
  if (sat) out.push(["Flattens after 70", sat.saturates ? "yes" : "no"]);
  return out;
}

function renderWaterfall(st) {
  const clock = st.clock;
  wf.selectAll("*").remove();
  const diff = ui.wfMode === "diff";
  $("wf-diff").setAttribute("aria-pressed", diff);
  $("wf-raw").setAttribute("aria-pressed", !diff);
  legend("legend-wf", [["pushes up", "var(--wf-up)"], ["pushes down", "var(--wf-down)"],
    ...(diff ? [["average person", "var(--text-muted)"]] : clock === "Horvath" ? [["intercept", "var(--axis)"]] : []),
    [`${clock} prediction`, colorOf(clock)]]);
  $("wf-mode").textContent = diff
    ? `Difference from average: each bar is weight × (this person's beta − mean beta of all 656 people), so it shows only what makes this person's prediction differ from the average person (${avgPred[clock].toFixed(1)} y).`
    : "Raw w × β: each bar is the CpG's full weight × beta term; large constant parts that are the same for everyone dominate, and the bars plus intercept add up to the prediction.";
  $("wf-scale").textContent = clock === "Horvath"
    ? "Horvath values are converted from transformed space (× 21 years); exact for adults over 20. The raw value is in the tooltip."
    : "";
  if (ui.person == null) {
    wf.attr("viewBox", `0 0 ${W4} 0`);
    $("wf-note").textContent = "";
    return;
  }
  const s = S[ui.person], rows = waterfallRows(clock, ui.person, ui.wfMode), pred = rows[rows.length - 1];
  const h = rows.length * ROW, H4 = m4.t + h + m4.b, yRow = i => m4.t + i * ROW;
  wf.attr("viewBox", `0 0 ${W4} ${H4}`);
  x4.domain(d3.extent([...(diff ? [] : [0]), s.age, ...rows.flatMap(r => [r.x0, r.x1])])).nice();

  wf.append("g").attr("class", "gridline").attr("transform", `translate(0,${m4.t})`)
    .call(d3.axisTop(x4).ticks(8).tickSize(-h).tickFormat(""));
  wf.append("g").attr("class", "axis").attr("transform", `translate(0,${m4.t})`).call(d3.axisTop(x4).ticks(8));
  wf.append("text").attr("class", "axis-title").attr("x", m4.l - 8).attr("y", m4.t - 9).attr("text-anchor", "end").text("years");

  wf.append("g").selectAll("line").data(rows.slice(0, -1)).join("line")
    .attr("x1", r => x4(r.x1)).attr("x2", r => x4(r.x1))
    .attr("y1", (_, i) => yRow(i) + ROW - 2).attr("y2", (_, i) => yRow(i + 1) + 2)
    .attr("stroke", "var(--text-muted)").attr("stroke-width", 0.75);

  const fill = { start: diff ? "var(--text-muted)" : "var(--axis)", up: "var(--wf-up)", down: "var(--wf-down)", total: colorOf(clock) };
  const rowData = rows.map((r, i) => ({ r, i }));
  wf.append("g").selectAll("rect").data(rowData.filter(d => !d.r.marker)).join("rect")
    .attr("x", ({ r }) => x4(Math.min(r.x0, r.x1))).attr("width", ({ r }) => Math.max(1, Math.abs(x4(r.x1) - x4(r.x0))))
    .attr("y", ({ i }) => yRow(i) + 2).attr("height", ROW - 4).attr("rx", 2)
    .attr("fill", ({ r }) => fill[r.kind])
    .attr("stroke", ({ r }) => r.id === st.cpg ? "var(--select)" : null).attr("stroke-width", 1.5)
    .style("cursor", ({ r }) => isCpgRow(r) ? "pointer" : null)
    .on("mousemove", (ev, { r }) => showTip(ev, wfTip(clock, r))).on("mouseleave", hideTip)
    .on("click", (_, { r }) => {
      if (!isCpgRow(r)) return;
      ui.cpg = r.id;
      render();
      $("dna-card").scrollIntoView({ behavior: "smooth", block: "nearest" });
    });
  wf.append("g").selectAll("circle").data(rowData.filter(d => d.r.marker)).join("circle")
    .attr("cx", ({ r }) => x4(r.v)).attr("cy", ({ i }) => yRow(i) + ROW / 2).attr("r", 5)
    .attr("fill", ({ r }) => fill[r.kind]).attr("stroke", "var(--surface-1)").attr("stroke-width", 1.5)
    .on("mousemove", (ev, { r }) => showTip(ev, wfTip(clock, r))).on("mouseleave", hideTip);
  if (diff) wf.append("text").attr("x", x4(rows[0].v) + 8).attr("y", yRow(0) + ROW / 2 + 3.5)
    .attr("font-size", 11).attr("fill", "var(--text-secondary)")
    .attr("paint-order", "stroke").attr("stroke", "var(--surface-1)").attr("stroke-width", 4).text(rows[0].v.toFixed(1) + " y");

  wf.append("g").selectAll("text").data(rows).join("text")
    .attr("x", m4.l - 8).attr("y", (_, i) => yRow(i) + ROW / 2 + 3.5).attr("text-anchor", "end")
    .attr("font-size", 10.5).attr("font-weight", r => r.kind === "total" ? 600 : 400)
    .attr("fill", r => r.kind === "up" || r.kind === "down" ? "var(--text-secondary)" : "var(--text-primary)")
    .text(r => r.id);

  wf.append("text").attr("x", x4(pred.v) + 6).attr("y", yRow(rows.length - 1) + ROW / 2 + 3.5)
    .attr("font-size", 11).attr("font-weight", 600).attr("fill", "var(--text-primary)")
    .attr("paint-order", "stroke").attr("stroke", "var(--surface-1)").attr("stroke-width", 4).text(pred.v.toFixed(1) + " y");

  wf.append("line").attr("x1", x4(s.age)).attr("x2", x4(s.age)).attr("y1", m4.t).attr("y2", m4.t + h)
    .attr("stroke", "var(--select)").attr("stroke-width", 1.5).attr("stroke-dasharray", "4 3").attr("pointer-events", "none");
  wf.append("text").attr("x", x4(s.age)).attr("y", m4.t + h + 16).attr("text-anchor", "middle")
    .attr("font-size", 11).attr("fill", "var(--text-primary)").text(`real age ${s.age}`);

  const notes = [diff
    ? `Bars are sorted by size and add up to this prediction − average person = ${signed(pred.v - avgPred[clock], 1)} y (prediction ${pred.v.toFixed(1)} y, error ${signed(pred.v - s.age, 1)} y).`
    : `Bars are sorted by size and add up to the predicted age (${pred.v.toFixed(1)} y, error ${signed(pred.v - s.age, 1)} y).`];
  if (clock === "Horvath") {
    notes.push(`Only the ${TOP_HORVATH} largest CpGs are shown, the rest are combined.` + (diff ? "" : " The +20 y offset of the transformation is in the intercept bar."));
    if (pred.linear < 20) notes.push("This prediction is below 20 y, where Horvath's transformation is not linear, so the bars only add up approximately.");
  }
  if (cur !== base) notes.push("The waterfall uses the measured betas; noise and missing CpGs are not applied here.");
  $("wf-note").textContent = notes.join(" ");
}

const isCpgRow = r => (r.kind === "up" || r.kind === "down") && !r.rest;

const W5 = 760, H5 = 360, m5 = { t: 14, r: 64, b: 44, l: 56 }, YOUNG_BELOW = 60, OLD_FROM = 70;
const dna = d3.select("#dna");
const x5 = d3.scaleLinear().domain([10, 110]).range([m5.l, W5 - m5.r]);
const y5 = d3.scaleLinear().range([H5 - m5.b, m5.t]);
const weightOf = Object.fromEntries(CLOCKS.map(c => [c, Object.fromEntries(D.weights[c].cpgs.map((id, n) => [id, D.weights[c].w[n]]))]));
const satOf = id => CLOCKS.map(c => D.saturation[c]?.[id]).find(Boolean);
const youngIx = d3.range(N).filter(j => S[j].age < YOUNG_BELOW);
const oldIx = d3.range(N).filter(j => S[j].age >= OLD_FROM);

const topSaturating = Object.entries(D.saturation.Horvath).filter(([, s]) => s.saturates)
  .sort((a, b) => b[1].importance - a[1].importance);
ui.cpg = topSaturating.length ? topSaturating[0][0] : cpgs[0];

$("cpg-list").replaceChildren(...cpgs.map(id => {
  const o = document.createElement("option");
  o.value = id;
  o.label = [...CLOCKS.filter(c => id in weightOf[c]), ...(satOf(id)?.saturates ? ["saturates"] : [])].join(" · ");
  return o;
}));

function fitSegment(i, ix, slope) {
  const ma = d3.mean(ix, j => S[j].age), mb = d3.mean(ix, j => beta[i][j]);
  const [lo, hi] = d3.extent(ix, j => S[j].age);
  const at = a => mb + slope * (a - ma) / 10;
  return [[lo, at(lo)], [hi, at(hi)]];
}

function renderDna(st, ix) {
  const id = st.cpg, i = cpgIndex[id], sat = satOf(id);
  if (document.activeElement !== $("f-cpg")) $("f-cpg").value = id;
  $("v-age").textContent = st.age + " y";

  const badge = $("dna-badge");
  badge.classList.toggle("sat", !!sat?.saturates);
  badge.textContent = !sat ? "" : sat.saturates
    ? `Saturates: keeps ${Math.round(100 * sat.slopeOld / sat.slopeYoung)}% of its slope after ${OLD_FROM}`
    : sat.slopeLoss == null ? `No clear age trend under ${YOUNG_BELOW}` : "Does not saturate";
  const perDecade = v => signed(v, 4) + " β/decade";
  $("dna-info").textContent = [
    ...CLOCKS.map(c => id in weightOf[c] ? `${c} weight ${weightOf[c][id]}` : `not in ${c}`),
    ...(sat ? [`under ${YOUNG_BELOW}: ${perDecade(sat.slopeYoung)}`, `${OLD_FROM}+: ${perDecade(sat.slopeOld)}`] : []),
  ].join(" · ");

  legend("legend-dna", [["person", css("--neutral-dot")], ["mean per 5-y band", "var(--select)"],
    ...(st.person != null ? [["selected person", "var(--select)"]] : [])]);

  dna.selectAll("*").remove();
  const shown = ix.length ? ix : d3.range(N);
  y5.domain(d3.extent(shown, j => beta[i][j])).nice();
  dna.append("rect").attr("x", x5(YOUNG_BELOW)).attr("width", x5(OLD_FROM) - x5(YOUNG_BELOW))
    .attr("y", m5.t).attr("height", H5 - m5.b - m5.t).attr("fill", "var(--grid)").attr("opacity", 0.5);
  dna.append("g").attr("class", "gridline").attr("transform", `translate(${m5.l},0)`)
    .call(d3.axisLeft(y5).ticks(6).tickSize(-(W5 - m5.l - m5.r)).tickFormat(""));
  dna.append("g").attr("class", "axis").attr("transform", `translate(0,${H5 - m5.b})`).call(d3.axisBottom(x5));
  dna.append("g").attr("class", "axis").attr("transform", `translate(${m5.l},0)`).call(d3.axisLeft(y5).ticks(6));
  dna.append("text").attr("class", "axis-title").attr("x", (W5 + m5.l - m5.r) / 2).attr("y", H5 - 8)
    .attr("text-anchor", "middle").text("Real age");
  dna.append("text").attr("class", "axis-title").attr("transform", `translate(14,${(H5 - m5.b) / 2}) rotate(-90)`)
    .attr("text-anchor", "middle").text(`Methylation (beta) of ${id}`);

  dna.append("g").selectAll("circle").data(ix).join("circle")
    .attr("cx", j => x5(S[j].age)).attr("cy", j => y5(beta[i][j])).attr("r", 3)
    .attr("fill", "var(--neutral-dot)").attr("opacity", 0.75).style("cursor", "pointer")
    .on("mousemove", (ev, j) => showTip(ev, [...personRows(j).slice(0, 2), ["Beta", beta[i][j].toFixed(4)]]))
    .on("mouseleave", hideTip)
    .on("click", (_, j) => { ui.person = j; render(); });

  if (sat) {
    [[youngIx, sat.slopeYoung, "6 4", `under ${YOUNG_BELOW}`], [oldIx, sat.slopeOld, "2 3", `${OLD_FROM}+`]].forEach(([g, slope, dash, label]) => {
      const seg = fitSegment(i, g, slope);
      dna.append("path").attr("d", d3.line()(seg.map(([a, b]) => [x5(a), y5(b)])))
        .attr("fill", "none").attr("stroke", sat.saturates ? "var(--wf-down)" : "var(--text-secondary)")
        .attr("stroke-width", 2).attr("stroke-dasharray", dash);
      dna.append("text").attr("x", x5(seg[1][0]) + 6).attr("y", y5(seg[1][1]) + 4)
        .attr("font-size", 11).attr("fill", "var(--text-secondary)")
        .attr("paint-order", "stroke").attr("stroke", "var(--surface-1)").attr("stroke-width", 4).text(label);
    });
  }

  const bands = d3.rollups(ix, v => ({ n: v.length, m: d3.mean(v, j => beta[i][j]) }), j => Math.floor(S[j].age / 5) * 5)
    .filter(([, v]) => v.n >= 3).sort((a, b) => a[0] - b[0]);
  dna.append("path").datum(bands).attr("fill", "none").attr("stroke", "var(--select)").attr("stroke-width", 2)
    .attr("d", d3.line().x(([a]) => x5(a + 2.5)).y(([, v]) => y5(v.m)));
  dna.append("g").selectAll("circle").data(bands).join("circle")
    .attr("cx", ([a]) => x5(a + 2.5)).attr("cy", ([, v]) => y5(v.m)).attr("r", 3.5)
    .attr("fill", "var(--select)").attr("stroke", "var(--surface-1)").attr("stroke-width", 1.5)
    .on("mousemove", (ev, [a, v]) => showTip(ev, [["Age band", `${a}-${a + 4}`], ["People", v.n], ["Mean beta", v.m.toFixed(4)]]))
    .on("mouseleave", hideTip);

  const near = ix.filter(j => Math.abs(S[j].age - st.age) <= 2.5);
  const atAge = near.length ? d3.mean(near, j => beta[i][j]) : null;
  dna.append("line").attr("x1", x5(st.age)).attr("x2", x5(st.age)).attr("y1", m5.t).attr("y2", H5 - m5.b)
    .attr("stroke", "var(--text-muted)").attr("stroke-dasharray", "3 3").attr("pointer-events", "none");
  dna.append("text").attr("x", x5(st.age) + 6).attr("y", m5.t + 12).attr("font-size", 11).attr("fill", "var(--text-primary)")
    .attr("paint-order", "stroke").attr("stroke", "var(--surface-1)").attr("stroke-width", 4)
    .text(atAge == null ? `age ${st.age}: no people` : `age ${st.age}: mean β ${atAge.toFixed(3)} (n = ${near.length})`);
  if (atAge != null) dna.append("circle").attr("cx", x5(st.age)).attr("cy", y5(atAge)).attr("r", 5)
    .attr("fill", "var(--text-muted)").attr("stroke", "var(--surface-1)").attr("stroke-width", 1.5).attr("pointer-events", "none");

  if (st.person != null && passes(S[st.person], st)) {
    const j = st.person;
    dna.append("circle").attr("cx", x5(S[j].age)).attr("cy", y5(beta[i][j])).attr("r", 7)
      .attr("fill", "var(--neutral-dot)").attr("stroke", "var(--select)").attr("stroke-width", 2.5).attr("pointer-events", "none");
  }
}

function renderTable(st) {
  const key = st.group;
  const ix = d3.range(N).filter(j => passes(S[j], st, key));
  const groups = d3.groups(ix, j => S[j][key]).sort((a, b) => d3.ascending(String(a[0]), String(b[0])));
  const sortKey = { ageBand: ["<40", "40-49", "50-59", "60-69", "70-79", "80+"] }[key];
  if (sortKey) groups.sort((a, b) => sortKey.indexOf(a[0]) - sortKey.indexOf(b[0]));
  if (key === "plate") groups.sort((a, b) => +a[0] - +b[0]);
  const head = ["Group", "n", "Horvath MAE", "Horvath bias", "Horvath r", "Hannum MAE", "Hannum bias", "Hannum r"];
  const rows = [["All (filtered)", ix], ...groups].map(([g, gi]) => {
    const h = stats(gi, cur.Horvath), n = stats(gi, cur.Hannum);
    const f = (v, d = 1) => isFinite(v) ? v.toFixed(d) : "–";
    const sgn = v => isFinite(v) ? (v > 0 ? "+" : "") + v.toFixed(1) : "–";
    return [g, gi.length, f(h?.mae), sgn(h?.bias), f(h?.r, 3), f(n?.mae), sgn(n?.bias), f(n?.r, 3)];
  });
  const t = $("metrics");
  const thead = document.createElement("thead"), tr = document.createElement("tr");
  head.forEach(h => { const th = document.createElement("th"); th.textContent = h; tr.append(th); });
  thead.append(tr);
  const tbody = document.createElement("tbody");
  rows.forEach(r => { const tr = document.createElement("tr"); r.forEach(v => { const td = document.createElement("td"); td.textContent = v; tr.append(td); }); tbody.append(tr); });
  t.replaceChildren(thead, tbody);
}

["f-clock", "f-sex", "f-eth", "f-amin", "f-amax", "f-thr", "f-noise", "f-drop", "f-group"]
  .forEach(id => $(id).addEventListener("input", render));
$("b-reroll").addEventListener("click", () => { draw(); render(); });
$("wf-diff").addEventListener("click", () => { ui.wfMode = "diff"; render(); });
$("wf-raw").addEventListener("click", () => { ui.wfMode = "raw"; render(); });
$("f-cpg").addEventListener("input", e => {
  const id = e.target.value.trim();
  if (id in cpgIndex && id !== ui.cpg) { ui.cpg = id; render(); }
});
$("f-cpg").addEventListener("change", e => { e.target.value = ui.cpg; });
$("f-age").addEventListener("input", e => { ui.age = +e.target.value; render(); });
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", render);
render();
