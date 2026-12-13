"""The radial design tree (every hand design we tried) as an HTML animation for the Evolution slide.

    python -I taskx-presentation/presentation/scripts/design_tree_radial.py \
        evolve/results/design_tree/tree.json taskx-presentation/presentation/figures/design_tree \
        --d3 path/to/d3.min.js

Writes <out>/index.html (data and d3 inlined, Inter loaded from the copied font files) for presio's
`media(...)`. It is the "Radial" layout of evolve's tools/design_tree_view.py, restyled for the black
slides: ORCA replica in the centre, the campaigns on the first ring, each design under its parent. The tree
grows outward one generation at a time (CSS animations, so presio plays and seeks it), and hovering a
node shows its id, campaign, status, fitness and mutation. The tree itself comes from evolve's
tools/design_tree.py (`--fetch` to refresh it from Brev).

Poster frame for the PDF: open index.html?static in headless Chrome, see scripts/README.md.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

FONTS = Path(__file__).resolve().parents[1] / "template" / "fonts"


def slim(n: dict) -> dict:
    """Only what the page draws (as in evolve's design_tree_view.py)."""
    out = {"id": n["id"], "kind": n["kind"], "children": [slim(c) for c in n.get("children", [])]}
    if n["kind"] == "design":
        f = n.get("fitness") or {}
        out.update(status=n.get("status"), reason=n.get("status_reason"), accepted=n.get("accepted"),
                   gen=n.get("generation"), name=n.get("name"), campaign=n.get("campaign"),
                   fit=f.get("mean"), sem=f.get("sem"), vs=f.get("vs_orca"),
                   mutation=(n.get("mutation") or "")[:240], angle=n.get("angle"))
        out["label"] = re.sub(r"^\d{8}-(\d{4}-)?(orca_replica-)?", "", n["id"])
    elif n["kind"] == "campaign":
        out.update(title=n.get("title"), tasks=n.get("fitness_tasks"), created=n.get("created"),
                   label=n.get("title") or n["id"])
    else:
        out["label"] = "ORCA"
    return out


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Hand designs tried</title>
<style>
  @font-face { font-family: Inter; src: url("Inter-Regular.ttf"); font-weight: 400; }
  @font-face { font-family: Inter; src: url("Inter-SemiBold.ttf"); font-weight: 600; }
  :root { --surface:#000; --ink:#fff; --ink2:#969696; --edge:#4a4a4a;
          --kept:#2fd14a; --rejected:#8a8a8a; --failed:#ff5555; --running:#3d9bff; --step:0.55s; }
  html,body { margin:0; height:100%; background:var(--surface); color:var(--ink); overflow:hidden;
              font:14px/1.35 Inter, system-ui, sans-serif; }
  svg.chart { position:absolute; inset:0; width:100%; height:100%; }
  .edge { fill:none; stroke:var(--edge); stroke-width:1.3px; }
  .lbl { fill:var(--ink); font-size:16px; font-weight:600; paint-order:stroke; stroke:var(--surface);
         stroke-width:4px; stroke-linejoin:round; }
  .lbl.root { font-size:20px; }
  .hit { fill:transparent; cursor:pointer; }
  /* grow outward one depth at a time */
  .d { opacity:0; animation: in 0.6s ease-out forwards; animation-delay: calc(var(--k) * var(--step)); }
  .static .d { animation:none; opacity:1; }
  @keyframes in { from { opacity:0; } to { opacity:1; } }
  .legend { position:absolute; right:2%; top:50%; transform:translateY(-50%); display:grid; gap:0.7vw;
            color:var(--ink2); font-size:1.15vw; }
  .legend .row { display:flex; align-items:center; gap:9px; }
  .legend .total { color:var(--ink); font-weight:600; font-size:1.35vw; margin-bottom:4px; }
  #tip { position:fixed; pointer-events:none; max-width:360px; background:#161616; color:var(--ink);
         border:1px solid #333; border-radius:8px; padding:8px 10px; font-size:12px; display:none; }
  #tip b { font-weight:600; } #tip .m { color:var(--ink2); }
</style></head>
<body>
<svg class="chart" id="svg" role="img" aria-label="Radial tree of every hand design tried: ORCA in the centre, campaigns on the first ring, each design under its parent"></svg>
<div class="legend" id="legend"></div>
<div id="tip"></div>
<script>__D3__</script>
<script>
const DATA = __DATA__;
if (new URLSearchParams(location.search).has("static")) document.body.classList.add("static");
const STATUS = {
  kept:     {label:"kept as parent", color:"var(--kept)",     shape:"dot"},
  rejected: {label:"rejected",       color:"var(--rejected)", shape:"dot"},
  failed:   {label:"failed",         color:"var(--failed)",   shape:"cross"},
  running:  {label:"in progress",    color:"var(--running)",  shape:"ring"},
};
const stateOf = d => d.kind !== "design" ? d.kind : d.accepted ? "kept" : d.status === "failed" ? "failed"
  : d.status === "done" ? "rejected" : "running";

function mark(g, st, s = 1) {
  if (st === "root")     return g.append("path").attr("d", d3.symbol(d3.symbolDiamond, 260*s*s)()).attr("fill","var(--ink)");
  if (st === "campaign") return g.append("rect").attr("x",-5*s).attr("y",-5*s).attr("width",10*s).attr("height",10*s).attr("rx",2).attr("fill","var(--ink)");
  const c = STATUS[st].color, sh = STATUS[st].shape;
  if (sh === "cross") return g.append("path").attr("d",`M${-4*s},${-4*s}L${4*s},${4*s}M${4*s},${-4*s}L${-4*s},${4*s}`).attr("stroke",c).attr("stroke-width",2.4).attr("stroke-linecap","round");
  if (sh === "ring")  return g.append("circle").attr("r",4*s).attr("fill","var(--surface)").attr("stroke",c).attr("stroke-width",2);
  return g.append("circle").attr("r",4.8*s).attr("fill",c).attr("stroke","var(--surface)").attr("stroke-width",1.5);
}

// legend
const designs = []; (function w(n){ if (n.kind==="design") designs.push(n); (n.children||[]).forEach(w); })(DATA.tree);
const cnt = d3.rollup(designs, v => v.length, stateOf);
const lg = d3.select("#legend");
lg.append("div").attr("class","total").text(`${designs.length} designs · ${DATA.tree.children.length} campaigns`);
for (const [k, s] of [["root",{label:"ORCA (seed)"}], ["campaign",{label:"campaign"}], ...Object.entries(STATUS)]) {
  const row = lg.append("div").attr("class","row");
  mark(row.append("svg").attr("width",16).attr("height",16).append("g").attr("transform","translate(8,8)"), k, 1.15);
  row.append("span").text(STATUS[k] ? `${s.label} (${cnt.get(k)||0})` : s.label);
}

// tooltip
// campaign names without dates (the slide shows no dates): the big campaigns by id prefix, the rest by title
const NAMES = [["20261129", "ORCA replica 1"], ["20261208", "ORCA replica 2"], ["20261210-0144", "keep all fingers"],
               ["20261210-1954", "minus middle finger"], ["20261113", "task set v1"], ["20261116", "fastiter"],
               ["20261211-2228", "GPT-6.3 Astra"], ["20261212-1649", "simplify 3af4"], ["20261212-1650", "simplify 84b1"]];
const TITLES = new Map(DATA.tree.children.map(c => [c.id, c.title]));
const campName = id => (NAMES.find(([k]) => id.startsWith(k)) || [, TITLES.get(id) || id])[1];
const shortId = id => id.slice(-4);
const tip = document.getElementById("tip");
const fmt = x => x == null ? "–" : (+x).toFixed(3);
function tipHtml(d) {
  if (d.kind === "root") return `<b>ORCA replica</b><div class="m">seed of every campaign</div>`;
  if (d.kind === "campaign") return `<b>${campName(d.id)}</b><div class="m">${d.title}</div><div>fitness tasks: ${(d.tasks||[]).join(", ")}</div>`;
  return `<b>${shortId(d.id)}</b><div class="m">${d.name||""} · gen ${d.gen} · ${campName(d.campaign||"")}</div>
    <div>${STATUS[stateOf(d)].label}${d.reason && d.reason!=="accepted" ? " – "+d.reason : ""}</div>
    <div>fitness ${fmt(d.fit)} ± ${fmt(d.sem)}${d.vs!=null ? ` (×ORCA ${(+d.vs).toFixed(2)})` : ""}</div>
    ${d.mutation ? `<div class="m">${d.angle ? d.angle+": " : ""}${d.mutation}</div>` : ""}`;
}

// radial tree (evolve's design_tree_view.py "Radial")
const root = d3.hierarchy(DATA.tree);
const R = 460;
d3.tree().size([2*Math.PI, R]).separation((a,b) => (a.parent===b.parent ? 1 : 2)/a.depth)(root);
const maxDepth = d3.max(root.descendants(), d => d.depth), r1 = 0.2*R, r2 = r1 + 0.22*R;
root.each(d => { d.y = d.depth === 0 ? 0 : d.depth === 1 ? r1 : r2 + (d.depth - 2) * (R - r2) / Math.max(1, maxDepth - 2); });
const P = d => [Math.sin(d.x)*d.y, -Math.cos(d.x)*d.y];
const svg = d3.select("#svg"), g = svg.append("g");
g.append("g").selectAll("path").data(root.links()).join("path").attr("class","edge d").style("--k", d => d.target.depth)
  .attr("d", d3.linkRadial().angle(d=>d.x).radius(d=>d.y));
const n = g.append("g").selectAll("g").data(root.descendants()).join("g").attr("class","d").style("--k", d => d.depth)
  .attr("transform", d => `translate(${P(d)})`);
n.each(function(d){ mark(d3.select(this), stateOf(d.data)); });
n.append("circle").attr("class","hit").attr("r",9);
n.on("pointerenter", (e,d) => { tip.innerHTML = tipHtml(d.data); tip.style.display = "block"; })
 .on("pointermove", e => { tip.style.left = Math.min(e.clientX+14, innerWidth-380)+"px"; tip.style.top = Math.min(e.clientY+14, innerHeight-120)+"px"; })
 .on("pointerleave", () => tip.style.display = "none");

// labels: ORCA, and the big campaigns (5+ designs) just outside the ring of design trees
const SHORT = d => campName(d.id);
const big = root.children.filter(c => c.descendants().length > 5);
g.append("text").attr("class","lbl root d").style("--k",0).attr("y",-16).attr("text-anchor","middle").text("ORCA");
// just outside the campaign's own subtree, and past any other branch near the label's angle (no overlaps)
const outer = d => { const a = d3.mean(d.leaves(), l => l.x);
  return d3.max(root.descendants().filter(e => e === d || e.ancestors().includes(d) || Math.abs(e.x - a) < 0.16), e => e.y) + 16; };
g.append("g").selectAll("text").data(big).join("text").attr("class","lbl d").style("--k", maxDepth)
  .attr("transform", d => { const a = d3.mean(d.leaves(), l => l.x); d.a = a; return `translate(${[Math.sin(a)*outer(d), -Math.cos(a)*outer(d)]})`; })
  .attr("text-anchor", d => Math.abs(Math.sin(d.a)) < 0.25 ? "middle" : Math.sin(d.a) > 0 ? "start" : "end")
  .attr("dy", d => Math.cos(d.a) > 0.75 ? "-0.2em" : Math.cos(d.a) < -0.75 ? "0.9em" : "0.32em")
  .text(d => `${SHORT(d.data)} (${d.descendants().length - 1})`);

// fit: the tree in the left part of the frame, the legend on the right
function fit() {
  const b = g.node().getBBox(), W = innerWidth, H = innerHeight, L = document.getElementById("legend").offsetWidth;
  const avail = W - L - W*0.06, k = Math.min(avail/(b.width+20), H/(b.height+20));
  const cx = (avail)/2 + W*0.01;
  g.attr("transform", `translate(${cx - k*(b.x+b.width/2)},${H/2 - k*(b.y+b.height/2)}) scale(${k})`);
}
fit(); addEventListener("resize", fit);
if (document.fonts) document.fonts.ready.then(fit);
</script></body></html>
"""


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("tree", type=Path, help="evolve's results/design_tree/tree.json")
    ap.add_argument("out", type=Path, help="output folder (index.html and the fonts it loads)")
    ap.add_argument("--d3", type=Path, required=True, help="d3 v7 d3.min.js to inline")
    a = ap.parse_args(argv)
    tree = json.loads(a.tree.read_text())
    data = {"generated": tree["generated"], "tree": slim(tree["tree"])}
    html = PAGE.replace("__D3__", a.d3.read_text()).replace("__DATA__", json.dumps(data).replace("</", "<\\/"))
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "index.html").write_text(html)
    for f in ("Inter-Regular.ttf", "Inter-SemiBold.ttf"):
        shutil.copy(FONTS / f, a.out / f)
    print(a.out / "index.html")


if __name__ == "__main__":
    main()
