"""The "best hands" slide: the evolved hands as a grid that seems to go on (the best 16 in the middle, the rest
around them, fading out at the edges), then the best two and the hand we built large, with their task scores.

    python -I best_hands.py <evolve>/results/design_tree/mirror figures/best_hands [--top 90] [--max-from "GPT-6.3 Astra=1"]

Reads the campaign mirror that evolve's `tools/design_tree.py --fetch` copies from Brev (campaign.json and
nodes/*.json per campaign). Ranks every finished, evolved design (generation >= 1; seeds and the simplify
campaigns' seed copies are left out) by fitness relative to ORCA (`fitness.vsOrca`). Each campaign scores its own
task set, so the ratio is the only number that compares across campaigns. `--max-from MODEL=N` keeps only the N best
hands evolved by that model (the slide keeps one GPT-6.3 Astra hand: its best ones are near copies of each other).

For every hand it keeps the per-learner progress on each fitness and filter task, and the same task's per-learner
values of its campaign's ORCA replica seed (the red dots, as the dashboard's "compare to" on a design page).
<out>/extra_tasks.json adds tasks a hand's own campaign did not score, trained afterwards so the three hands shown
large cover the same tasks (role "extra"; ORCA = the seed of a campaign that scores the task, see its "note"), and its
"rescore" section makes every row the CPU score with the same ORCA replica dots on all three hands (ea05's campaign
ranked some tasks on training progress and started from a 4-finger ORCA knockout).

The pictures are Blender renders of each hand's CAD model, <out>/renders/<short id>.png (RGBA, transparent
background), made with lineage_cover.py as in scripts/README.md; `--list` prints the chosen hands and their spec
files for that. They go into index.html as data URIs (between /*DATA*/ and /*END*/) so the page opens offline and
presio needs no extra assets; data.json keeps the numbers without them.
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import subprocess
from pathlib import Path

MODELS = {"openai-codex/gpt-6.3-astra": "GPT-6.3 Astra", "openai-codex/gpt-6-astra": "GPT-6 Astra",
          "openai-codex/gpt-6.2": "GPT-6.2", "openai-codex/gpt-6.1-sol": "GPT-6.1 Sol"}
# The hand we printed and built for the demo: the third hand shown large (no mark on the grid).
BUILT = "ea05"
SHORT = {"G2Sphere": "G2", "G4CylinderSmall": "G4", "C4Fidget": "C4", "H5Pinch": "H5", "V2Stick": "V2",
         "C1Thread": "C1", "H1Scissors": "H1", "G1Wheel": "G1"}


def load(mirror: Path, extra_file: Path | None = None) -> list[dict]:
    extra: dict[str, list[dict]] = {}
    rescore: dict[tuple[str, str], dict] = {}  # (hand, task) -> CPU-scored dots / ORCA replica dots (see "rescore")
    if extra_file and extra_file.exists():
        xf = json.loads(extra_file.read_text())
        for x in xf["tasks"]:
            extra.setdefault(x["hand"], []).append(x)
        for x in (xf.get("rescore") or {}).get("tasks", []):
            rescore[(x["hand"], x["task"])] = x
    hands = []
    for camp in sorted(p for p in mirror.iterdir() if (p / "campaign.json").exists()):
        if "simplify" in camp.name:
            continue  # their designs restart from copies of the astra 6.3 hands
        cj = json.loads((camp / "campaign.json").read_text())
        nodes = [json.loads(f.read_text()) for f in sorted((camp / "nodes").glob("*.json"))]
        seed = next((n for n in nodes if n["generation"] == 0 and n.get("scores")), None)
        model = (cj.get("models") or {}).get("evolver", {}).get("model", "")
        for n in nodes:
            fit = n.get("fitness") or {}
            if n["status"] != "done" or n["generation"] < 1 or not fit.get("vsOrca"):
                continue
            tasks = []
            for task, s in (n.get("scores") or {}).items():
                if s.get("role") not in ("fitness", "filter") or not s.get("values"):
                    continue
                o = (seed or {}).get("scores", {}).get(task) or {}
                r = rescore.get((n["id"][-4:], task))
                if r:
                    o = {"values": r["orca_values"], "mean": sum(r["orca_values"]) / len(r["orca_values"])}
                    if "values" in r:
                        s = {**s, "values": r["values"], "mean": sum(r["values"]) / len(r["values"])}
                tasks.append({"task": task, "short": SHORT.get(task, task[:2]), "role": s["role"],
                              "mean": round(s["mean"], 4), "values": [round(v, 4) for v in s["values"]],
                              "orca_mean": round(o["mean"], 4) if o.get("values") else None,
                              "orca_values": [round(v, 4) for v in o.get("values", [])]})
            for x in extra.get(n["id"][-4:], []):
                o = x["orca_values"]
                tasks.append({"task": x["task"], "short": SHORT.get(x["task"], x["task"][:2]), "role": "extra",
                              "mean": round(sum(x["values"]) / len(x["values"]), 4), "values": x["values"],
                              "orca_mean": round(sum(o) / len(o), 4), "orca_values": o, "run": x["run"]})
            tasks.sort(key=lambda t: t["role"] == "filter")  # fitness and extra tasks first, then the filter
            hands.append({"id": n["id"], "short": n["id"][-4:], "campaign": camp.name, "generation": n["generation"],
                          "accepted": bool(n.get("accepted")), "model": MODELS.get(model, model), "model_id": model,
                          "vs_orca": fit["vsOrca"], "fitness": round(fit["mean"], 4), "fitness_sem": round(fit["sem"], 4),
                          "summary": (n.get("design") or {}).get("summary"), "tasks": tasks})
    hands.sort(key=lambda h: -h["vs_orca"])
    return hands


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mirror", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--top", type=int, default=90, help="hands in the grid (the slide shows the best 16 in the middle)")
    ap.add_argument("--max-from", action="append", default=[], metavar="MODEL=N",
                    help='keep only the N best hands of this evolver model, e.g. "GPT-6.3 Astra=1"')
    ap.add_argument("--list", action="store_true", help="print the chosen hands (short id, spec) and stop")
    a = ap.parse_args(argv)

    cap = {m: int(n) for m, n in (x.rsplit("=", 1) for x in a.max_from)}
    hands, used = [], {}
    found = load(a.mirror, a.out / "extra_tasks.json")
    if not a.list:  # hands without a render are left out before the --max-from caps, so a newer, unrendered hand
        # does not push a rendered one of the same model off the slide
        missing = [h["short"] for h in found[: a.top] if not (a.out / "renders" / f"{h['short']}.png").exists()]
        if missing:
            print("no render yet, left out:", " ".join(missing))
        found = [h for h in found if (a.out / "renders" / f"{h['short']}.png").exists()]
    for h in found:
        used[h["model"]] = used.get(h["model"], 0) + 1
        if used[h["model"]] <= cap.get(h["model"], a.top):
            hands.append(h)
    hands = hands[: a.top]
    if a.list:
        for h in hands:
            print(h["short"], a.mirror.parent / "specs" / f"{h['id']}.json")
        return
    (a.out / "data.json").write_text(json.dumps({"source": str(a.mirror), "hands": hands}, indent=1) + "\n")

    page = []
    for i, h in enumerate(hands):
        png = a.out / "renders" / f"{h['short']}.png"
        if i >= 2 and h["short"] != BUILT:  # only the best two and the built hand are shown large: smaller copies
            # of the rest keep the page (data URIs) a few MB
            small = a.out / "renders_small" / png.name
            if not small.exists() or small.stat().st_mtime < png.stat().st_mtime:
                small.parent.mkdir(exist_ok=True)
                subprocess.run(["magick", str(png), "-resize", "256x256", str(small)], check=True)
            png = small
        webp = (a.out / "renders_webp" / png.name).with_suffix(".webp")   # WebP in the page: ~5x smaller than PNG
        if not webp.exists() or webp.stat().st_mtime < png.stat().st_mtime:
            webp.parent.mkdir(exist_ok=True)
            subprocess.run(["magick", str(png), "-quality", "85", str(webp)], check=True)
        img = base64.b64encode(webp.read_bytes()).decode()
        video = f"{h['short']}_turntable.mp4"  # next to index.html: blender_hand_video.py, see scripts/README.md
        page.append({k: h[k] for k in ("id", "short", "model", "generation", "vs_orca", "tasks")}
                    | {"img": img, "video": video if (a.out / video).exists() else None,
                       "built": h["short"] == BUILT})
    html = a.out / "index.html"
    text = html.read_text()
    text = re.sub(r"/\*DATA\*/.*?/\*END\*/", lambda _: "/*DATA*/" + json.dumps(page) + "/*END*/", text, flags=re.S)
    html.write_text(text)
    for i, h in enumerate(hands, 1):
        print(f"{i:2d} {h['short']} {h['vs_orca']:.3f}x  {h['model']:14s} gen {h['generation']:2d}  {h['campaign']}")


if __name__ == "__main__":
    main()
