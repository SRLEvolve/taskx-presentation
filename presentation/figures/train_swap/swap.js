// "What else we tried": the evolution loop with its Train step swapped, one page per click (stepN.html sets STEP).
// Each page starts on the previous page's end state and animates to its own, so the clicks look like one animation.
// States: 0 PPO, 1 MPPI planner, 2 world model, 3 LLM writes the controller, 4 expand (the PPO vs Astra Pinch video),
// 5-8 the video blurs, Patrik's evolved hand zooms up and one more link turns blue per click (16 -> 12 motors).
// Stage units: 1600 x 690 (the slide body under the title). ?t=<s> shows one moment, ?end the end state (poster).
const W = 1600, H = 690, DUR = 1100;  // transition length (ms)
const C = { ink: "#fff", ink2: "#969696", edge: "#4a4a4a", green: "#2fd14a", red: "#ff5555", amber: "#ffb347",
            blue: "#3d9bff" };

// What sits in the Train slot, and the right-hand rows (bar = time per task relative to PPO).
const METHODS = [
  { slot: "Train", det: "PPO: 8 policies per task", row: "PPO", bar: 1, lbl: "45 min / task",
    notes: [[C.ink2, "what we use"]] },
  { slot: "Plan", det: "MPPI planner, no training", row: "MPPI planner", bar: 1 / 5.6, lbl: "5.6× less GPU",
    notes: [[C.red, "ranks hands differently"]] },
  { slot: "World model", det: "policy learned in a model", row: "World model", bar: 1 / 2.9, lbl: "2.9× faster",
    notes: [[C.red, "contacts break it"]] },
  { slot: "LLM controller", det: "Astra writes the code", row: "LLM controller", bar: 5 / 45, lbl: "5 min / task",
    notes: [[C.green, "solves tasks PPO can't"], [C.amber, "scores are noisy"]] },
];

const stage = document.getElementById("stage");
const NS = "http://www.w3.org/2000/svg";
const svgEl = (tag, attrs, parent) => { const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]); parent.appendChild(e); return e; };
const div = (cls, html, parent = stage, style = {}) => { const d = document.createElement("div");
  d.className = cls; d.innerHTML = html; Object.assign(d.style, style); parent.appendChild(d); return d; };

// --- the loop (same look as figures/evolve_loop, smaller, on the left) ---
const loop = div("layer", ""); const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H }, loop);
const CX = 420, CY = 360, R = 215;
const ANG = [0, 1, 2, 3, 4].map(i => -90 + i * 72), rad = a => a * Math.PI / 180;
const pt = (a, r) => [CX + r * Math.cos(rad(a)), CY + r * Math.sin(rad(a))];
ANG.forEach(a => {
  const [x0, y0] = pt(a + 12, R), [x1, y1] = pt(a + 60, R), [mx, my] = pt(a + 36, R);
  svgEl("path", { d: `M${x0} ${y0} A${R} ${R} 0 0 1 ${x1} ${y1}`, fill: "none", stroke: C.edge, "stroke-width": 2 }, svg);
  svgEl("path", { d: "M-7 -8 L6 0 L-7 8 Z", fill: C.edge, transform: `translate(${mx} ${my}) rotate(${a + 126})` }, svg);
});
const NAMES = ["Evolver", "Build", "Train", "Score", "Judge"];
const station = NAMES.map((nm, i) => {
  const [x, y] = pt(ANG[i], R);
  const ring = svgEl("circle", { cx: x, cy: y, r: 26, fill: "#000", stroke: C.edge, "stroke-width": 2 }, svg);
  const num = svgEl("text", { x, y, fill: C.ink2, "font-size": 20, "font-weight": 600, "text-anchor": "middle",
                              "dominant-baseline": "central" }, svg); num.textContent = i + 1;
  return { x, y, ring, num, i };
});
// labels as HTML (easier to cross-fade); Train's label is one per method, stacked
const label = (i, name, det, cls = "") => {
  const { x, y } = station[i], a = ANG[i], cos = Math.cos(rad(a)), sin = Math.sin(rad(a));
  const lx = x + 44 * cos, ly = y + 44 * sin;
  const d = div("lbl " + cls, `<b>${name}</b>` + (det ? `<span>${det}</span>` : ""));
  const ax = Math.abs(cos) < 0.3 ? -0.5 : cos > 0 ? 0 : -1, ay = sin < -0.5 ? -1 : sin > 0.5 ? 0 : -0.5;
  Object.assign(d.style, { left: lx + "px", top: ly + "px", transform: `translate(${ax * 100}%, ${ay * 100}%)`,
                           textAlign: ax === 0 ? "left" : ax === -1 ? "right" : "center" });
  return d;
};
const fixedLbl = [0, 1, 3, 4].map(i => label(i, NAMES[i], ""));
const slotLbl = METHODS.map(m => label(2, m.slot, m.det, "slot"));

// --- the rows on the right ---
const PX = 920, PW = 680, BARW = 420;
const rows = METHODS.map((m, k) => {
  const r = div("row", `<b>${m.row}</b><div class="bar"><i></i><em>${m.lbl}</em></div>` +
    m.notes.map(([c, t]) => `<p><s style="background:${c}"></s>${t}</p>`).join(""), stage,
    { left: PX + "px", top: (40 + k * 158) + "px", width: PW + "px" });
  r.querySelector("i").style.width = (BARW * m.bar) + "px";
  r.querySelector("i").style.background = k === 3 ? C.green : k === 0 ? C.ink2 : "#fff";
  return r;
});

// --- expand: the PPO vs Astra video, large, and the evolution run scored with the LLM controller ---
// Accepted line of Patrik's behaviour-cloning tree (content/02c_behavior_cloning.typ, line-steps): motors per hand,
// fitness 1.02 -> 1.07 (ORCA = 1), one motor coupled or fixed per step, all five fingers kept.
// hand16..12.webp: from Patrik's Blender renders (figures/bc_lineage/still.webp, regions tree_93f4 and end);
// blue = joints that lost their own motor. hand15..13 are composited from the single-change renders
// (ring0, little0, fixed, pair0). Click 6 (STEP 5) brings the hand in; clicks 6-9 (STEP 5-8) light one more link each.
const MOTORS = [16, 15, 14, 13, 12];
// Big hand: 560 px tall, centre at x = HC (right of centre, the labels are all on the left).
// All callouts sit left of the hand: the hand leans right, so lines to the right cross the index finger or thumb.
// Pin, elbow and label height come from scripts/train_swap_routes.py (pin on the blue link, the line crosses only its
// own link, no other finger and no other line), computed for HC = 800 and LX = 450; SH shifts them.
const HK = 560 / 827, HC = 950, HX = HC - 735 * HK / 2, HY = 30, SH = HC - 800;
const LX = 450 + SH;  // right edge of the labels
const CALLS = [
  { at: [644, 116], ex: 472, y: 130, t: "Ring finger", s: "one motor bends both joints" },
  { at: [557, 251], ex: 502, y: 310, t: "Little finger", s: "outer joint follows the knuckle" },
  { at: [693, 355], ex: 607, y: 220, t: "Ring side joint", s: "now a fixed mount" },
  { at: [757, 184], ex: 652, y: 40, t: "Middle knuckle", s: "bends with the ring knuckle" },
].map(c => ({ ...c, at: [c.at[0] + SH, c.at[1]], ex: c.ex + SH }));
// Before click 6 the hand is hidden, slightly smaller, so it grows into place as the video blurs.
const SMALL = "scale(0.85)";
const big = div("layer", `
  <div class="bgw">
  <video id="vid" muted playsinline preload="auto"></video>
  <div class="cap"><span><b>PPO</b> 45 min training · <em style="color:${C.red}">stalls</em></span>
                   <span><b>Astra</b> 5 min writing code · <em style="color:${C.green}">finishes</em></span></div>
  <p class="catch"><s style="background:${C.amber}"></s>Score depends on which controller Astra writes</p></div>
  <div class="hand" style="left:${HX}px; top:${HY}px; width:${735 * HK}px; height:560px">
    ${MOTORS.map(() => "<img>").join("")}</div>
  <div class="cnt">${MOTORS.slice(1).map(n => `<span><b>${n}</b> motors${n === 12 ?
    ` · <em style="color:${C.green}">same score</em>` : ""}</span>`).join("")}</div>`);
big.classList.add("big");
const bgw = big.querySelector(".bgw"), hand = big.querySelector(".hand");
// src set from script, not in the HTML above: presio maps a page's file names to its own URLs in the page's HTML
// and in .src / setAttribute, but not in markup added later with innerHTML (the video and hands stayed blank there).
// Only the files this step shows, the ones 03e_other_approaches.typ attaches: the video on click 5 (STEP 4), hands
// 16 .. MOTORS[STEP - 4] from click 6 on; an <img> without src draws nothing, a missing file a broken-image icon.
if (STEP === 4) big.querySelector("#vid").src = "pinch.mp4";
const handImgs = [...hand.querySelectorAll("img")];
handImgs.forEach((im, j) => { if (STEP >= 5 && j <= STEP - 4) im.src = `hand${MOTORS[j]}.webp`; });
const handCnts = [...big.querySelectorAll(".cnt span")];
const calls = CALLS.map(c => {
  const g = div("layer", "", big), sv = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H }, g);
  const pts = [[LX + 22, c.y - 12], [c.ex, c.y - 12], c.at];
  const d = pts.map(p => p.join(",")).join(" ");
  svgEl("polyline", { points: d, fill: "none", stroke: "#061428", "stroke-width": 8, "stroke-linejoin": "round" }, sv);
  svgEl("polyline", { points: d, fill: "none", stroke: C.blue, "stroke-width": 3.5, "stroke-linejoin": "round" }, sv);
  svgEl("circle", { cx: c.at[0], cy: c.at[1], r: 11, fill: "#fff", stroke: "#081529", "stroke-width": 3 }, sv);
  svgEl("circle", { cx: c.at[0], cy: c.at[1], r: 6, fill: C.blue }, sv);
  div("call", `<b>${c.t}</b><span>${c.s}</span>`, g, { right: `${W - LX}px`, top: `${c.y - 40}px`, textAlign: "right" });
  return g;
});

// --- states: what every element looks like in state k ---
function look(k) {
  const L = new Map();
  const on = k >= 0 && k <= 3, op = v => ({ opacity: v });
  L.set(loop, op(on ? 1 : 0));
  fixedLbl.forEach((d, j) => L.set(d, op(!on ? 0 : (k === 3 && j === 0) ? 1 : 0.45)));
  slotLbl.forEach((d, j) => L.set(d, op(on && j === k ? 1 : 0)));
  rows.forEach((r, j) => L.set(r, { opacity: on && j <= k ? (j === k ? 1 : 0.4) : 0,
                                    transform: on && j <= k ? "none" : "translateX(30px)" }));
  L.set(big, op(k >= 4 ? 1 : 0));
  const h = Math.max(0, k - 4), zoom = k >= 5;  // h: links lit on the hand
  L.set(bgw, { filter: zoom ? "blur(9px) brightness(0.3)" : "blur(0px) brightness(1)" });
  L.set(hand, { transform: zoom ? "none" : SMALL, opacity: zoom ? 1 : 0 });
  handImgs.forEach((d, j) => L.set(d, op(j <= h ? 1 : 0)));
  handCnts.forEach((d, j) => L.set(d, op(j === h - 1 ? 1 : 0)));
  calls.forEach((d, j) => L.set(d, op(j < h ? 1 : 0)));
  return L;
}
// SVG station colours (attributes, set directly; Train and, for the LLM, Evolver are lit)
function lightStations(k) {
  station.forEach(s => { const lit = (s.i === 2 && k <= 3) || (s.i === 0 && k === 3);
    const col = k === 3 && lit ? C.green : C.ink;
    s.ring.setAttribute("stroke", lit ? col : C.edge); s.ring.setAttribute("stroke-width", lit ? 3 : 2);
    s.num.setAttribute("fill", lit ? col : C.ink2); });
}

const fit = () => { const s = Math.min(innerWidth / W, innerHeight / H);
  stage.style.transform = `translate(${(innerWidth - W * s) / 2}px, ${(innerHeight - H * s) / 2}px) scale(${s})`; };
addEventListener("resize", fit); fit();

const q = new URLSearchParams(location.search), END = q.has("end"), AT = q.has("t") ? parseFloat(q.get("t")) : null;
const from = look(STEP - 1), to = look(STEP), anims = [], LATE = new Set([...handImgs, ...handCnts, ...calls]);
for (const [elm, v] of to) {
  const f = from.get(elm) || { opacity: 0 };
  // on the zoom click the blue link, its callout and the count follow once the hand is big
  const delay = STEP === 5 && LATE.has(elm) ? 700 : 0;
  anims.push(elm.animate([f, v], { delay, duration: DUR, easing: "cubic-bezier(.45,0,.2,1)", fill: "both" }));
}
// bar of the new row grows
if (STEP <= 3) anims.push(rows[STEP].querySelector("i").animate([{ transform: "scaleX(0)" }, { transform: "none" }],
  { delay: 300, duration: 900, easing: "cubic-bezier(.3,0,.2,1)", fill: "both" }));
lightStations(STEP <= 3 ? STEP : 3);
const vid = document.getElementById("vid");
if (END || AT !== null) {
  const t = END ? 99 : AT;
  anims.forEach(a => { a.pause(); a.currentTime = t * 1000; });
  if (STEP === 4 && !END) vid.currentTime = Math.max(0, t - 0.8);
} else if (STEP === 4) setTimeout(() => vid.play(), 800);
// the video's last frame stands in for it at the end of click 5 and on the hand clicks after it
if (STEP > 4 || (STEP === 4 && END)) {
  const im = document.createElement("img"); im.src = "pinch_poster.jpg"; im.id = "vid"; vid.replaceWith(im); }
