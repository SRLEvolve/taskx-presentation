const DATA = {
  // score = the dashboard's fitness vs ORCA (node fitness.vsOrca: mean task progress / ORCA's, trainlab nodes 2026-12-13)
  // valid = physically valid proposals (build + collision checks, readable proposals; offline sample, standard prompt)
  models: [
    { name: "GLM 5.3",   score: null, valid: 0.00, hand: null },                  // 20261109-*: no child ever finished
    { name: "Sol",       score: 1.25, valid: 0.80, hand: "hand_sol.webp" },        // 20261113-2027 (gpt-6.1-sol), best a1e2 1.250; valid: gpt-6.2-sol, 45/56
    { name: "Astra 6",   score: 1.89, valid: 0.81, hand: "hand_astra6.webp" },     // 20261208-0926, best 2214 1.893; valid 13/16
    // TODO: 2.22 (3af4) for now; update the Astra 6.3 score and hand once all runs of 20261211-2228 are in.
    { name: "Astra 6.3", score: 2.22, valid: 0.96, hand: "hand_astra63.webp", hi: true }, // 20261211-2228, 3af4 2.223 (chosen by the user; 9bd3 2.285 is higher); valid 27/28
  ],
  next: true,
};

const NS = "http://www.w3.org/2000/svg", svg = document.getElementById("s");
const el = (tag, at, p = svg) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); p.appendChild(e); return e; };
const txt = (s, at, p) => { const e = el("text", at, p); e.textContent = s; return e; };
const set = (e, at) => { for (const k in at) e.setAttribute(k, at[k]); };
const clamp = x => Math.max(0, Math.min(1, x)), seg = (t, a, b) => clamp((t - a) / (b - a));
const out3 = u => 1 - Math.pow(1 - u, 3), io = u => u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
const lerp = (a, b, u) => a + (b - a) * u;

// layout
const BASE = 740, UNIT = 215, BW = 110, HS = 190, XS = [250, 560, 870, 1180], XN = 1440;
const CELLS = 20, COLS = 5, SQ = 36, GAP = 9, GRID_Y = 290, HAND_Y2 = 50;
const XI = 7, XL = Math.SQRT2 * (SQ - 2 * XI); // X inset in its cell, length of one stroke

const orcaLine = el("line", { x1: 120, x2: 1530, y1: BASE - UNIT, y2: BASE - UNIT, stroke: "#555", "stroke-dasharray": "7 8" });
const orcaTxt = txt("ORCA", { x: 122, y: BASE - UNIT - 14, class: "ref" });
el("line", { x1: 120, x2: 1530, y1: BASE, y2: BASE, stroke: "#333" });
let ghost = null;
if (DATA.next) {
  ghost = el("g", {});
  el("rect", { x: XN - BW / 2, y: BASE - 2.85 * UNIT, width: BW, height: 2.85 * UNIT, fill: "none", stroke: "#555", "stroke-dasharray": "9 9" }, ghost);
  txt("?", { x: XN, y: BASE - 1.25 * UNIT, fill: "#666", "font-size": 72, "text-anchor": "middle" }, ghost);
  txt("next", { x: XN, y: BASE + 44, class: "name" }, ghost);
}
const M = DATA.models.map((m, i) => {
  const x = XS[i], o = { ...m, x };
  o.bar = el("rect", { x: x - BW / 2, width: BW, fill: m.hi ? "#fff" : ["#2e2e2e", "#3d3d3d", "#6b6b6b"][i] });
  o.val = txt(m.score ? m.score.toFixed(2).replace(/0$/, "") + "×" : "", { x, class: "val", fill: m.hi ? "#000" : "#fff" });
  o.name = txt(m.name, { x, y: BASE + 44, class: "name" + (m.hi ? " hi" : "") });
  if (m.hand) o.img = el("image", { href: m.hand, width: HS, height: HS, preserveAspectRatio: "xMidYMax meet" });
  else o.cross = txt("✗", { x, y: BASE - 34, fill: "#777", "font-size": 64, "text-anchor": "middle" });
  // proposals: the broken ones spread over the grid (deterministic)
  let s = 17 + i * 31; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const nOk = Math.round(m.valid * CELLS), order = [...Array(CELLS).keys()].sort(() => rnd() - .5), bad = new Set(order.slice(nOk));
  o.cells = [...Array(CELLS).keys()].map(k => {
    const cx = x + ((k % COLS) - (COLS - 1) / 2) * (SQ + GAP) - SQ / 2, cy = GRID_Y + Math.floor(k / COLS) * (SQ + GAP);
    const c = { r: el("rect", { x: cx, y: cy, width: SQ, height: SQ, rx: 6, fill: "#fff", opacity: 0 }), bad: bad.has(k), cy, d: rnd() };
    // a broken proposal: its square gives way to a red X, drawn stroke by stroke
    if (c.bad) c.x = [[cx + XI, cy + XI, cx + SQ - XI, cy + SQ - XI], [cx + SQ - XI, cy + XI, cx + XI, cy + SQ - XI]].map(([x1, y1, x2, y2]) =>
      el("line", { x1, y1, x2, y2, stroke: "#e5484d", "stroke-width": 6, "stroke-linecap": "round", "stroke-dasharray": XL, "stroke-dashoffset": XL, opacity: 0 }));
    return c;
  });
  o.pct = txt(Math.round(m.valid * 100) + "%", { x, y: 580, class: "pct", opacity: 0 });
  return o;
});
const pv = txt("physically valid", { x: 715, y: 650, class: "lbl", opacity: 0 });

// timeline (s): beat 1 = bars 0.3-3.2; beat 2 starts at B2 (phase 2 starts there)
const B2 = 4.0, END1 = 3.4, END2 = B2 + 4.4;
function frame(t) {
  M.forEach((m, i) => {
    const g = out3(seg(t, .3 + i * .3, 1.9 + i * .3)), fall = io(seg(t, B2, B2 + .8)), mv = io(seg(t, B2 + .4, B2 + 1.4));
    const h = (m.score || 0) * UNIT * g * (1 - fall), top = BASE - h;
    set(m.bar, { y: top, height: h });
    set(m.val, { y: top + 48, opacity: (1 - fall) * seg(t, 1.5 + i * .3, 2.0 + i * .3) });
    if (m.img) { const y1 = BASE - (m.score || 1) * UNIT * g - HS - 8; set(m.img, { x: m.x - HS / 2, y: lerp(y1, HAND_Y2, mv), opacity: g }); }
    else set(m.cross, { opacity: seg(t, .3, .8), y: lerp(BASE - 34, 200, mv) });
    m.cells.forEach((c, k) => {
      const ap = seg(t, B2 + 1.4 + k * .02, B2 + 1.8 + k * .02), br = io(seg(t, B2 + 2.2 + c.d * .7, B2 + 2.8 + c.d * .7));
      set(c.r, { opacity: c.bad ? ap * (1 - br) : ap });
      // hidden outright until it draws: some viewers show a dash-hidden stroke (or its round caps) anyway
      if (c.x) c.x.forEach((l, j) => { const u = seg(br, j * .45, .55 + j * .45); set(l, { "stroke-dashoffset": XL * (1 - u), opacity: u > 0 ? 1 : 0 }); });
    });
    set(m.pct, { opacity: seg(t, B2 + 3.4, B2 + 4.0) });
  });
  const ref = seg(t, 1.0, 1.4) * (1 - seg(t, B2, B2 + .4));
  set(orcaLine, { opacity: ref }); set(orcaTxt, { opacity: ref });
  if (ghost) set(ghost, { opacity: seg(t, 2.8, 3.3) * (1 - seg(t, B2, B2 + .4)) });
  set(pv, { opacity: seg(t, B2 + 3.6, B2 + 4.2) });
}

const q = new URLSearchParams(location.search);
let phase = q.get("phase") || document.documentElement.dataset.phase || "all";
if (phase === "all") phase = null;
const T0 = phase === "2" ? B2 : 0, T1 = phase === "1" ? END1 : END2;
if (q.has("static")) {
  frame(phase === "1" ? END1 + .4 : T1 + 1); // beat 1's still must stay before B2, where beat 2 starts moving
  const bars = "Bars: best fitness relative to ORCA (same tasks).",
        props = "Proposals: physically valid share, offline sample, standard prompt (Sol: 6.2).";
  txt(phase === "1" ? bars : phase === "2" ? props : bars + " " + props, { x: 40, y: 808, class: "note" });
} else if (q.has("t")) frame(+q.get("t"));
else {
  frame(T0);
  document.fonts.ready.then(() => {
    const s0 = performance.now();
    // without a phase, pause 2 s between the beats
    const loop = now => { let tt = T0 + (now - s0) / 1000; if (!phase && tt > END1) tt = Math.max(END1, tt - 2.0) ; frame(tt); if (tt < T1 + .5) requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
  });
}
