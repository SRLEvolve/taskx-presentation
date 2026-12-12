#!/usr/bin/env python3
"""Numbers for the "From hours to minutes per generation" slide (figures/speedup).

One bar per milestone: the wall-clock of one evaluation job (one hand design on one task), split into the phases
the dashboard's job timeline uses (dashboard src/components/job-timeline.tsx, trainlab/src/timing.ts): export,
preflight, train, screen, cpu_score ("CPU score wait") and other. Per campaign and task: the median of each phase over
the finished jobs of finished designs; the bar is the mean of those per-task medians over the campaign's fitness and
filter tasks. Queue wait is left out (the dashboard hides it by default) but written to data.json.

The first bar is not a campaign (no evolution ever trained on the CPU sim): it is the ORCA CPU baselines
(references/cpu/baselines.json, pomdar_sim PPO, 1 learner x 1M samples), training wall only, one unsplit segment.

    python -I scripts/speedup_bars.py figures/speedup                 # collect on Brev (ssh srl-nvidia, read only)
    python -I scripts/speedup_bars.py figures/speedup --raw raw.json  # reuse a saved collection (--save-raw to make one)

Writes <out>/data.json and puts the same numbers into <out>/index.html (between the DATA markers).
"""
import argparse
import json
import re
import statistics
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# Runs on Brev (python3 -), read only: campaigns, their nodes, events and the runs' iteration timing.
COLLECT = r'''
import json, os, glob, sys
L = os.path.expanduser("~/lschen_pomdar"); ROOT = L + "/trainlab"
KEEP = {"node_created","child_submitted","training_started","node_trained","node_failed","phase","generation_done"}
def jl(p):
    try: lines = open(p).read().splitlines()
    except OSError: return []
    out = []
    for l in lines:
        try: out.append(json.loads(l))
        except Exception: pass
    return out
def rj(p):
    try: return json.load(open(p))
    except Exception: return None
camps = []
for cdir in sorted(glob.glob(ROOT + "/evolution/*")):
    if not os.path.isdir(cdir + "/nodes"): continue
    cj = rj(cdir + "/campaign.json") or {}
    ev = [{k: e.get(k) for k in ("t","type","node","generation","phase") if k in e}
          for e in jl(cdir + "/events.jsonl") if e.get("type") in KEEP]
    nodes, ids = [], set()
    for f in sorted(glob.glob(cdir + "/nodes/*.json")):
        n = rj(f) or {}
        runs = {t: {"role": r.get("role"), "runIds": r.get("runIds", [])} for t, r in (n.get("runs") or {}).items()}
        for r in runs.values(): ids.update(r["runIds"])
        nodes.append({k: n.get(k) for k in ("id","generation","status","statusReason")} | {"runs": runs})
    runs = {}
    for rid in sorted(ids):
        rd = ROOT + "/runs/" + rid; its = {}
        for e in jl(rd + "/events.jsonl"):
            ty = str(e.get("type", ""))
            if ty not in ("iteration_queued","iteration_started","iteration_finished"): continue
            it = its.setdefault(str(e.get("iteration")), {}); it[ty[10:]] = e.get("t")
            if ty == "iteration_finished": it["status"] = e.get("status")
            if ty == "iteration_queued": it["samples"] = e.get("samples"); it["learners"] = e.get("learners")
        for k, it in its.items():
            res = rj(rd + "/iterations/" + k + "/result.json") or {}
            it["phases"] = {p: {"wall_s": v.get("wall_s"), "task_wall_s": v.get("task_wall_s")}
                            for p, v in (res.get("phases") or {}).items()} or None
            it["wall_s"] = res.get("wall_s")
        runs[rid] = {"task": (rj(rd + "/run.json") or {}).get("task"), "iterations": its}
    camps.append({"id": os.path.basename(cdir), "title": cj.get("title"), "createdAt": cj.get("createdAt"),
                  "events": ev, "nodes": nodes, "runs": runs})
cpu = rj(L + "/references/cpu/baselines.json")
json.dump({"root": ROOT, "collected": __import__("time").strftime("%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime()),
           "campaigns": camps, "cpu_baselines": cpu}, sys.stdout)
'''

# The bars, in time order. include_seed: count generation 0 (the seed) as a design; only for the first campaign,
# whose seed is its only finished design (its gen-1 child was stopped before training).
MILESTONES = [
    {"key": "cpu", "label": "CPU simulation", "sub": "MuJoCo on CPU"},
    {"key": "20261109-1240-orca_evolution_1_restart", "label": "GPU twin", "sub": "MJWarp, 8 parallel learners", "include_seed": True},
    {"key": "20261113-2027-task_set_v1_g2_g4_c4_h5_", "label": "Solver + contact tuning", "sub": "fewer iterations, contact pruning"},
    {"key": "20261116-2028-fastiter_v1_train_fitnes", "label": "Shorter training", "sub": "1.8M instead of 2.4M samples"},
    {"key": "20261208-0926-orca_replica_evolution", "label": "8 Dec", "sub": "evolution", "shown": False},
    {"key": "20261210-0144-orca_replica_keep_all_fi", "label": "10 Dec", "sub": "keep all fingers", "shown": False},
    {"key": "20261211-2228-orca_replica_astra_6_3_n", "label": "Faster screening", "sub": "today"},
]
# the CPU bar averages the current campaign's tasks (the astra campaign's fitness tasks + filter)
CPU_TASKS = ["G2Sphere", "G4CylinderSmall", "C4Fidget", "H5Pinch", "V2Stick", "H1Scissors"]
PHASES = ["export", "preflight", "train", "screen", "cpu_score", "other"]
MIN_OTHER_S = 5  # as trainlab/src/timing.ts


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def job_timing(it):
    """One finished iteration -> {phase: s}, queue_s; None if it has no phase record."""
    ph = it.get("phases")
    if it.get("status") != "done" or not ph:
        return None
    seg = {p: (ph.get(p) or {}).get("wall_s") or 0.0 for p in PHASES[:-1]}
    s = sum(seg.values())
    span = ts(it["finished"]) - ts(it["started"]) if it.get("finished") and it.get("started") else None
    # the 9 Nov runs re-logged iteration_started after a supervisor restart, so their started->finished is shorter
    # than the phases they ran; there the phases' sum is the job time
    total = span if span is not None and span >= s - MIN_OTHER_S else max(s, it.get("wall_s") or 0.0)
    seg["other"] = total - s if total - s > MIN_OTHER_S else 0.0
    queue = None
    if it.get("queued") and it.get("finished"):
        queue = max(0.0, ts(it["finished"]) - total - ts(it["queued"]))
    return {"seg": seg, "total": sum(seg.values()), "queue": queue, "cpu_task_s": (ph.get("cpu_score") or {}).get("task_wall_s"),
            "samples": it.get("samples"), "learners": it.get("learners")}


def campaign_bar(c, include_seed=False):
    tasks, excluded = {}, {}
    for n in c["nodes"]:
        if n["status"] != "done" or (not n["generation"] and not include_seed):
            why = "seed (generation 0)" if n["status"] == "done" else f"status {n['status']}"
            excluded[why] = excluded.get(why, 0) + 1
            continue
        for task, r in n["runs"].items():
            if r["role"] not in ("fitness", "filter"):
                continue
            for rid in r["runIds"]:
                for it in (c["runs"].get(rid) or {}).get("iterations", {}).values():
                    j = job_timing(it)
                    if j:
                        tasks.setdefault(task, {"role": r["role"], "jobs": []})["jobs"].append(j | {"node": n["id"], "run": rid})
    per_task = {}
    for task, v in tasks.items():
        J = v["jobs"]
        med = {p: statistics.median(j["seg"][p] for j in J) for p in PHASES}
        mean = {p: statistics.fmean(j["seg"][p] for j in J) for p in PHASES}
        qs = [j["queue"] for j in J if j["queue"] is not None]
        per_task[task] = {
            "role": v["role"], "jobs": len(J), "designs": len({j["node"] for j in J}),
            "samples": sorted({j["samples"] for j in J if j["samples"]}), "learners": sorted({j["learners"] for j in J if j["learners"]}),
            "median_s": {p: round(x, 1) for p, x in med.items()}, "mean_s": {p: round(x, 1) for p, x in mean.items()},
            "median_total_s": round(statistics.median(j["total"] for j in J), 1),
            "median_queue_s": round(statistics.median(qs), 1) if qs else None,
            "runs": sorted({j["run"] for j in J}),
        }
    avg = lambda key: {p: round(statistics.fmean(t[key][p] for t in per_task.values()), 1) for p in PHASES}
    seg = avg("median_s")
    designs = sorted({j["node"] for v in tasks.values() for j in v["jobs"]})
    qs = [t["median_queue_s"] for t in per_task.values() if t["median_queue_s"] is not None]
    return {
        "segments": seg, "total_s": round(sum(seg.values()), 1),
        "total_s_from_means": round(sum(avg("mean_s").values()), 1),
        "mean_of_median_totals_s": round(statistics.fmean(t["median_total_s"] for t in per_task.values()), 1),
        "queue_s": round(statistics.fmean(qs), 1) if qs else None,
        "designs": len(designs), "excluded_nodes": excluded, "tasks": per_task,
    }


def generations(c):
    """Generation wall-clock (propose -> generation_done) and designs trained per generation."""
    start, done = {}, {}
    for e in c["events"]:
        if e["type"] == "phase" and e.get("phase") == "propose":
            start.setdefault(e["generation"], e["t"])
        if e["type"] == "generation_done":
            done[e["generation"]] = e["t"]
    out = []
    for g in sorted(done):
        if g in start:
            out.append({"generation": g, "min": round((ts(done[g]) - ts(start[g])) / 60, 1),
                        "children": sum(1 for n in c["nodes"] if n["generation"] == g),
                        "done": sum(1 for n in c["nodes"] if n["generation"] == g and n["status"] == "done")})
    return out


def cpu_bar(cpu):
    per_task = {}
    for t in CPU_TASKS:
        seeds = cpu["tasks"][t]["seeds"]
        per_task[t] = {"train_wall_h": [s["train_wall_h"] for s in seeds], "samples": sorted({s["samples"] for s in seeds}),
                       "pomdar_sim": sorted({s["pomdar_sim"][:8] for s in seeds}), "cost": sorted({s["train_cost"] for s in seeds})}
    total = statistics.fmean(statistics.fmean(v["train_wall_h"]) for v in per_task.values()) * 3600
    return {"segments": None, "total_s": round(total, 1), "tasks": per_task, "unsplit": True}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path, help="figure folder (figures/speedup)")
    ap.add_argument("--raw", type=Path, help="read a saved collection instead of ssh")
    ap.add_argument("--save-raw", type=Path, help="also save the collection here")
    ap.add_argument("--host", default="srl-nvidia")
    a = ap.parse_args()
    if a.raw:
        raw = json.loads(a.raw.read_text())
    else:
        p = subprocess.run(["ssh", a.host, "python3", "-"], input=COLLECT, capture_output=True, text=True, check=True)
        raw = json.loads(p.stdout)
    if a.save_raw:
        a.save_raw.write_text(json.dumps(raw))
    camps = {c["id"]: c for c in raw["campaigns"]}

    bars = []
    for m in MILESTONES:
        if m["key"] == "cpu":
            b = cpu_bar(raw["cpu_baselines"])
            b["source"] = (f"srl-nvidia:~/lschen_pomdar/references/cpu/baselines.json (updated {raw['cpu_baselines']['updated']}): "
                           "ORCA trained on the CPU sim (pomdar_sim ppo_continuous_action.py, 1 learner x 1M samples, 8 envs), "
                           "train_wall_h per task, mean over seeds, then over the tasks " + ", ".join(CPU_TASKS) +
                           ". Training only; no phase split exists. Not an evolution campaign.")
        else:
            c = camps[m["key"]]
            b = campaign_bar(c, m.get("include_seed", False))
            b["generations"] = generations(c)
            b["source"] = (f"srl-nvidia:{raw['root']}/evolution/{m['key']} (nodes, events.jsonl) and runs/<run>/events.jsonl + "
                           "iterations/<k>/result.json phases of the runs listed per task")
            b["title"] = c["title"]
        bars.append({"key": m["key"], "label": m["label"], "sub": m["sub"], "shown": m.get("shown", True), **b})

    shown = [b for b in bars if b["shown"]]
    data = {
        "what": "Wall-clock of one evaluation job (one hand design on one task), mean over the campaign's fitness + filter tasks "
                "of the per-task median of each phase over finished jobs of finished designs (generation >= 1). Queue wait "
                "not in the bars (queue_s). Phases as the dashboard's job timeline (trainlab/src/timing.ts).",
        "collected": raw.get("collected"), "phases": PHASES,
        "speedup": round(shown[0]["total_s"] / shown[-1]["total_s"], 1),
        "speedup_first_campaign": round(next(b for b in bars if b["key"].startswith("20261109"))["total_s"] / shown[-1]["total_s"], 1),
        "bars": bars,
    }
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "data.json").write_text(json.dumps(data, indent=1) + "\n")

    # the page gets only what it draws (it must open from file:// without fetching)
    slim = {"speedup": data["speedup"], "phases": PHASES,
            "bars": [{"label": b["label"], "sub": b["sub"], "total_s": b["total_s"], "segments": b["segments"]} for b in shown]}
    html = a.out / "index.html"
    if html.exists():
        t = html.read_text()
        t2 = re.sub(r"/\*DATA\*/.*?/\*END\*/", lambda _: "/*DATA*/" + json.dumps(slim) + "/*END*/", t, flags=re.S)
        html.write_text(t2)
    for b in bars:
        print(f"{b['label']:7s} {b['sub']:20s} {b['total_s'] / 60:6.1f} min" + ("" if b["shown"] else "  (not shown)"))
    print(f"speedup {data['speedup']}x (first campaign -> now {data['speedup_first_campaign']}x)")


if __name__ == "__main__":
    sys.exit(main())
