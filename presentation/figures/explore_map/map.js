// The hand map for two slides: embed.html ("Similar hands, close dots") and index.html ("Better models explore further").
// One dot = one hand. Distance from ORCA (and, for campaign designs, the length of every edit) is the true distance
// between the hands' 64 VAE numbers; directions follow G1 (see scripts/explore_map.py, which writes data.js).
// Both pages draw with this file and the same camera, so index.html's first frame is embed.html's last one.
// Each page sets PAGE = { scene(t), end } before loading this file. URL: ?static = last frame (poster), ?t=<s> a moment,
// ?failed also marks failed proposals (red x).

// ---------------------------------------------------------------- setup
const W = 1600, H = 820;
const cv = document.getElementById("c"), cx = cv.getContext("2d");
let K = 1, OX = 0, OY = 0;
function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2), w = innerWidth, h = innerHeight;
  cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
  K = Math.min(w / W, h / H) * dpr; OX = (cv.width - W * K) / 2; OY = (cv.height - H * K) / 2;
}
const q = new URLSearchParams(location.search), SHOW_FAILED = q.has("failed");
const clamp = x => Math.max(0, Math.min(1, x)), seg = (t, a, b) => clamp((t - a) / (b - a));
const io = u => u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2, out3 = u => 1 - Math.pow(1 - u, 3);
const lerp = (a, b, u) => a + (b - a) * u;

const MODELS = [   // grey ramp as on the previous slides; the best model in white
  { m: "Sol",       col: [150, 150, 150] },
  { m: "Astra 6",   col: [175, 175, 175] },
  { m: "Astra 6.3", col: [255, 255, 255] },
];
const byM = Object.fromEntries(MODELS.map(M => [M.m, M]));
const D = DATA.designs;
D.forEach(d => { d.M = byM[d.m]; });
const lineage = Object.fromEntries(MODELS.map(M => [M.m, D.filter(d => d.m === M.m && d.lin).sort((a, b) => a.gen - b.gen)]));
const best = Object.fromEntries(MODELS.map(M => [M.m, D.filter(d => d.m === M.m && d.rel != null).reduce((a, b) => (b.rel > a.rel ? b : a))]));
const maxGen = Object.fromEntries(MODELS.map(M => [M.m, Math.max(...D.filter(d => d.m === M.m).map(d => d.gen))]));

// ---------------------------------------------------------------- camera
// map units -> logical px. Top-down first; then tilt (theta), a little yaw (phi) and a pan to the campaigns.
const S = 30, ZP = 300;                // px per map unit; px per 1.0x of fitness above the ORCA plane (at full tilt)
const ORCA_PX = [760, 418];            // where ORCA sits in the top-down view
const C_TOP = [0, 0], C_TILT = [3.6, 0];
let cam = { th: 0, ph: 0, c: C_TOP, at: ORCA_PX };
function P(x, y, z = 0) {
  const dx = x - cam.c[0], dy = y - cam.c[1];
  const rx = dx * Math.cos(cam.ph) - dy * Math.sin(cam.ph), ry = dx * Math.sin(cam.ph) + dy * Math.cos(cam.ph);
  return [cam.at[0] + S * rx, cam.at[1] - S * ry * Math.cos(cam.th) - z * ZP * Math.sin(cam.th), ry];
}
function setTilt(u) {   // u: 0 top-down .. 1 tilted
  cam = { th: u * 56 * Math.PI / 180, ph: u * 6 * Math.PI / 180, c: [lerp(C_TOP[0], C_TILT[0], u), lerp(C_TOP[1], C_TILT[1], u)],
          at: [lerp(ORCA_PX[0], 800, u), lerp(ORCA_PX[1], 520, u)] };
}

// ---------------------------------------------------------------- drawing helpers (logical px)
const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
function dot(p, r, fill) { cx.beginPath(); cx.arc(p[0], p[1], r, 0, 7); cx.fillStyle = fill; cx.fill(); }
function ring(p, r, col, w) { cx.beginPath(); cx.arc(p[0], p[1], r, 0, 7); cx.strokeStyle = col; cx.lineWidth = w; cx.stroke(); }
function text(s, x, y, { size = 26, col = "#969696", w = 400, align = "left", a = 1 } = {}) {
  if (a <= 0) return; cx.globalAlpha = a; cx.font = `${w} ${size}px Inter, system-ui, sans-serif`;
  cx.fillStyle = col; cx.textAlign = align; cx.textBaseline = "middle"; cx.fillText(s, x, y); cx.globalAlpha = 1;
}
function line(a, b, col, w) { cx.beginPath(); cx.moveTo(a[0], a[1]); cx.lineTo(b[0], b[1]); cx.strokeStyle = col; cx.lineWidth = w; cx.stroke(); }
function cross(p, a) { cx.globalAlpha = a; line([p[0] - 6, p[1] - 6], [p[0] + 6, p[1] + 6], "#e5484d", 2.5); line([p[0] - 6, p[1] + 6], [p[0] + 6, p[1] - 6], "#e5484d", 2.5); cx.globalAlpha = 1; }
function img(im, c, h, a) {   // image centred at c, h px tall
  if (a <= 0 || !im.complete || !im.naturalWidth) return;
  const w = h * im.naturalWidth / im.naturalHeight;
  cx.globalAlpha = a; cx.drawImage(im, c[0] - w / 2, c[1] - h / 2, w, h); cx.globalAlpha = 1;
}

// ---------------------------------------------------------------- map layers
// corpus: random valid hands (generators A, B, D), faint; u = 0..1 fades them in from ORCA outward
// more dots -> fainter and smaller, so the cloud keeps the same overall brightness (2,700 dots: alpha .24, radius 1.6)
const NC = DATA.corpus.length, C_ALPHA = .24 * Math.min(1, Math.pow(2700 / NC, .45)), C_R = NC > 2700 ? 1.25 : 1.6;
function drawCorpus(u, a = 1) {
  let last = -1;   // fillStyle only when the alpha changes: once the cloud is in, all 40k dots share one
  DATA.corpus.forEach(([x, y]) => {
    const r = Math.hypot(x, y) / 16, f = seg(u, r * .75, r * .75 + .25) * C_ALPHA * a;
    if (f <= 0) return;
    if (NC > 2700) { const p = P(x, y); if (f !== last) { cx.fillStyle = `rgba(255,255,255,${f})`; last = f; } cx.fillRect(p[0] - C_R, p[1] - C_R, 2 * C_R, 2 * C_R); }   // cheap for 40k
    else dot(P(x, y), C_R, `rgba(255,255,255,${f})`);
  });
}
function drawOrca(a, label = 1) {
  const p = P(0, 0); if (a > 0) dot(p, 9, `rgba(255,255,255,${a})`);
  text("ORCA", p[0] - 18, p[1] + 28, { size: 24, col: "#fff", w: 600, align: "right", a: a * label });
}

// slide A's hands: a picture, its embedding as a column vector on the outer side, a leader line to its dot
// picture slots (logical px) and vector side (+ right, - left); DATA.pics (written by explore_map.py --pics) overrides
// them when another encoder puts the dots elsewhere, so no leader line crosses the map
const PICS = DATA.pics || { orca: [1300, 190], 252893: [1300, 590], 37147: [300, 620], 299394: [300, 330] };
const slot = k => ({ at: PICS[k], vec: PICS[k][0] > 800 ? 180 : -180 });
const HANDS = [{ src: "hand_orca.webp", x: 0, y: 0, d: 0, z: DATA.orca_z, ...slot("orca") }].concat(
  DATA.hands.map(h => ({ src: `hand_${h.idx}.webp`, x: h.x, y: h.y, d: h.d, z: h.z, ...slot(h.idx) })));
HANDS.forEach(h => { h.img = new Image(); h.img.src = h.src; });
function drawHand(h, u, a = 1) {   // u: 0..1 build-up (dot, line, picture, vector)
  if (u <= 0 || a <= 0) return;
  const p = P(h.x, h.y), pic = h.at, ln = io(seg(u, .1, .6));
  const dir = [p[0] - pic[0], p[1] - pic[1]], len = Math.hypot(...dir), s = [pic[0] + dir[0] / len * 105, pic[1] + dir[1] / len * 105];
  if (ln > 0) line(s, [lerp(s[0], p[0], ln), lerp(s[1], p[1], ln)], `rgba(255,255,255,${.55 * a})`, 2);
  dot(p, h.d ? 7 : 9, `rgba(255,255,255,${a * seg(u, 0, .15)})`);
  ring(p, 13, `rgba(255,255,255,${.7 * a * seg(u, 0, .15)})`, 2);
  img(h.img, pic, 170, a * out3(seg(u, .35, .8)));
  drawColVec(h.z, [pic[0] + h.vec, pic[1]], .6, a * seg(u, .55, .7), seg(u, .55, 1));
}
// a 64-D embedding as a column vector (3Blue1Brown style): the first entries, a vertical ellipsis, the last entry, in
// brackets. c centre, k scale (1 = 28 px text), a alpha, rev 0..1 reveals the rows top to bottom
function drawColVec(z, c, k, a, rev = 1) {
  if (a <= 0 || k <= .02 || !z) return;
  const rows = z.slice(0, 6).map(v => v.toFixed(2).replace("-", "\u2212")).concat(["\u22EE", z[z.length - 1].toFixed(2).replace("-", "\u2212")]);
  const rh = 38 * k, h = rows.length * rh, top = c[1] - h / 2, hw = 58 * k;
  rows.forEach((s, i) => { const dots = s === "\u22EE";
    text(s, c[0] + (dots ? -4 : 34) * k, top + (i + .5) * rh, { size: (dots ? 34 : 28) * k, col: "#fff", align: dots ? "center" : "right",
                                                            a: a * seg(rev * rows.length, i, i + 1) }); });
  cx.strokeStyle = `rgba(255,255,255,${.8 * a})`; cx.lineWidth = Math.max(1, 2.5 * k);
  [-1, 1].forEach(sd => { const x = c[0] + sd * hw; cx.beginPath();
    cx.moveTo(x - sd * 10 * k, top - 6 * k); cx.lineTo(x, top - 6 * k); cx.lineTo(x, top + h + 6 * k); cx.lineTo(x - sd * 10 * k, top + h + 6 * k); cx.stroke(); });
}
// what the grey dots are (only when data.js carries the training counts, i.e. dots drawn from the training split):
// bottom right, faint. Like the citation, for the PDF only (the ?static poster); the talk says it instead
function corpusNote(a) {
  if (!DATA.train_shown_parts || !q.has("static")) return;
  const k = n => n >= 1e6 ? (n / 1e6).toFixed(1) + "M" : Math.round(n / 1e3) + "k";
  text(`Grey dots: ${DATA.corpus.length.toLocaleString("en-US")} of the ${k(DATA.train_shown_parts)} ORCA variants the encoder was trained on` +
       (DATA.corpus_even_cell ? (DATA.corpus_flatten >= 1 ? ", spread evenly over the map" : ", dense regions thinned") : ""),
       1560, 800, { size: 18, col: "#777", align: "right", a });
}
// the citation is for the PDF only: drawn in the ?static poster (the placeholder), not in the video
const footnote = a => q.has("static") && text("Encoder of a tree VAE, adapted from GLSO (Hu et al., CoRL 2022)", 40, 800, { size: 17, col: "#5c5c5c", a });

// ---------------------------------------------------------------- run
function frame(t) {
  cx.setTransform(1, 0, 0, 1, 0, 0); cx.fillStyle = "#000"; cx.fillRect(0, 0, cv.width, cv.height);
  cx.setTransform(K, 0, 0, K, OX, OY);
  PAGE.scene(t);
}
addEventListener("resize", () => { resize(); if (still !== null) frame(still); });
let still = null;
resize();
// fonts.ready alone resolves before Inter is first requested; load both weights explicitly so frame 0 has them
Promise.all([document.fonts.load("400 20px Inter"), document.fonts.load("600 20px Inter"),
             ...HANDS.map(h => h.img.decode().catch(() => {}))]).then(() => {
  if (q.has("static")) { still = PAGE.end + 1; frame(still); }
  else if (q.has("t")) { still = +q.get("t"); frame(still); }
  else {
    const s0 = performance.now();
    const loop = now => { const tt = (now - s0) / 1000; frame(tt); if (tt < PAGE.end + .5) requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
  }
});
