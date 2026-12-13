"""Data for the two map slides (figures/explore_map): "Similar hands, close dots" (embed.html) and "Better models explore
further" (index.html). Every design of three campaigns, a sample of the generated corpus and a few corpus hands, on one
2-D map of the hand VAE's 64-D latent space.

Input (Brev, srl-nvidia): the Astra analysis' encodings, taskx-astra-analysis/idea2/
  campaign_map/map_latents.npz   64-D latent means of 31,444 test-split corpus hands and of 165 campaign designs
                                 (tree VAE after GLSO, run vae_runs/final_abcd_l64_g20/s0; written by encode_all.py)
  campaign_map/camps_table.json  per campaign design: campaign, parent, generation, status, fitness, row in camp_mu
  vae_data/data_abcd/            split.npy (to replay encode_all.py's corpus row choice) and test_specs.jsonl.gz

The map. Latents are z-scored per dimension against the corpus sample. Distance = Euclidean distance in that space.
  - Each campaign design keeps its exact distance to ORCA (its own campaign's seed) and to its parent: it sits where the
    two circles meet, on the side the G1 view puts it. So every step of a lineage is drawn at its true size.
  - Corpus hands keep their exact distance to ORCA (the Astra 6 seed 0f08, from which generators A, B and D walk); their
    direction comes from G1.
  G1 = the top two singular directions of the Astra 6 and Astra 6.3 designs' displacements from their seeds (x flipped).
  The first version of the slide plotted G1 itself; that keeps 0.96 Spearman for the campaign designs but only 0.60 for
  the corpus, and shows Astra 6.3's later edits at 8-27% of their size, so the slide now uses this layout instead.

ORCA's 64 z-scored latent values ("orca_z") are shown as a column vector in the intro; each hand also carries its own ("z").

Writes <out>/data.js (const DATA = ..., loaded by both pages), <out>/data.json (the same, readable) and
<out>/specs/<idx>.json (the slide-A hands' specs, cleaned for evolve's CAD build; see scripts/README.md).

    # on Brev, any Python with numpy
    python -I explore_map.py /data/oliver/rwr/outputs/taskx-astra-analysis/idea2 <out dir>
"""
import argparse, gzip, json
from pathlib import Path

import numpy as np

CAMPS = {"Sol": "20261113-2027", "Astra 6": "20261208-0926", "Astra 6.3": "20261211-2228"}   # label -> campaign prefix
G1_CAMPS = ("Astra 6", "Astra 6.3")
ORCA_ID = "20261208-orca_replica-seed-0f08"   # the seed the corpus generators A, B and D walk from
CORPUS_PARTS = (0, 1, 4)   # generators A, B, D (walks from ORCA); C (hands from scratch) is a separate island, left out
N_CORPUS = 2700            # dots drawn
# slide A: corpus hands (data_abcd index), picked from a contact sheet of near / mid / far candidates
HANDS = {252893: "little finger splayed", 37147: "no thumb", 299394: "three digits"}


def split_rows(data: Path, n=40000, seed=0):
    """encode_all.py's corpus rows: checks.split_idx(data, 'test', n, seed) (layout.SPLIT_ID['test'] == 2)."""
    sp = np.load(data / "split.npy")
    test_id = 2
    idx = np.nonzero(sp == test_id)[0]
    if n < len(idx):
        idx = np.sort(np.random.default_rng(seed).choice(idx, n, replace=False))
    return idx


def clean_spec(spec):
    """Corpus specs carry an adapter block (MJCF names) from the evolve version that generated them; current evolve
    resolves roles itself and fails on the stale names, so drop both."""
    s = json.loads(json.dumps(spec))
    s.pop("adapter", None)
    for d in s["digits"]:
        d.pop("role", None)
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("idea2", type=Path); ap.add_argument("out", type=Path)
    a = ap.parse_args()
    cm_dir, data = a.idea2 / "campaign_map", a.idea2 / "vae_data" / "data_abcd"
    L = np.load(cm_dir / "map_latents.npz")
    T = sorted((t for t in json.load(open(cm_dir / "camps_table.json")) if t["enc_i"] is not None), key=lambda t: t["enc_i"])
    assert [t["id"] for t in T] == list(L["camp_ids"])
    cmu = L["corpus_mu"].astype(float); mean, std = cmu.mean(0), cmu.std(0)
    ZC, Z = (cmu - mean) / std, (L["camp_mu"].astype(float) - mean) / std
    row = {t["id"]: i for i, t in enumerate(T)}

    # campaigns, seeds, G1
    camp = {m: [i for i, t in enumerate(T) if t["camp"].startswith(p)] for m, p in CAMPS.items()}
    seed = {m: next(i for i in camp[m] if T[i]["gen"] == 0) for m in CAMPS}
    disp = np.array([Z[i] - Z[seed[m]] for m in G1_CAMPS for i in camp[m]])
    B = np.linalg.svd(disp, full_matrices=False)[2][:2] * np.array([[-1.0], [1.0]])

    def radial(v):   # exact length, G1 direction
        g = v @ B.T; r = np.linalg.norm(v, axis=-1); th = np.arctan2(g[..., 1], g[..., 0])
        return np.stack([r * np.cos(th), r * np.sin(th)], -1)

    designs, pos, err = [], {}, 0.0
    for m in CAMPS:
        rows = sorted(camp[m], key=lambda i: T[i]["gen"])
        fit0 = T[seed[m]]["fit"]
        scored = [i for i in rows if T[i]["fit"] is not None]
        best = max(scored, key=lambda i: T[i]["fit"])
        lin, i = set(), best
        while i is not None:
            lin.add(i); i = row.get(T[i]["parent"])
        zo = Z[seed[m]]
        for i in rows:
            t = T[i]
            if i == seed[m]:
                p = np.zeros(2)
            else:
                j = row[t["parent"]]; pp = pos[j]
                r, s, rp = np.linalg.norm(Z[i] - zo), np.linalg.norm(Z[i] - Z[j]), np.linalg.norm(pp)
                g = (Z[i] - zo) @ B.T
                if rp < 1e-9:   # child of ORCA: only its distance is fixed; direction from G1
                    p = radial(Z[i] - zo)
                else:           # intersection of circle(ORCA, r) and circle(parent, s), on G1's side
                    u = pp / rp; n = np.array([-u[1], u[0]]); x = (r * r - s * s + rp * rp) / (2 * rp)
                    h = np.sqrt(max(r * r - x * x, 0.0)); c1, c2 = x * u + h * n, x * u - h * n
                    p = c1 if np.linalg.norm(c1 - g) <= np.linalg.norm(c2 - g) else c2
                err = max(err, abs(np.linalg.norm(p) - r), abs(np.linalg.norm(p - pp) - s))
            pos[i] = p
            designs.append({"m": m, "id": t["id"][-4:], "gen": t["gen"], "parent": t["parent"][-4:], "status": t["status"],
                            "lin": i in lin, "x": round(float(p[0]), 3), "y": round(float(p[1]), 3),
                            "d": round(float(np.linalg.norm(Z[i] - zo)), 2),
                            "rel": round(t["fit"] / fit0, 3) if t["fit"] is not None else None})
    print(f"designs: {len(designs)}, worst distance error {err:.1e}")

    # corpus sample and slide-A hands (same rows and order as encode_all.py)
    o = Z[row[ORCA_ID]]
    idx = split_rows(data)
    assert len(idx) == len(cmu) and (np.load(data / "part.npy")[idx] == L["corpus_part"]).all()
    abd = np.nonzero(np.isin(L["corpus_part"], CORPUS_PARTS))[0]
    pick = np.sort(np.random.default_rng(0).choice(abd, N_CORPUS, replace=False))
    corpus = [[round(float(x), 2), round(float(y), 2)] for x, y in radial(ZC[pick] - o)]
    specs = {}
    with gzip.open(data / "test_specs.jsonl.gz", "rt") as f:
        for line in f:
            r = json.loads(line)
            if r["idx"] in HANDS:
                specs[r["idx"]] = r["spec"]
    hands = []
    (a.out / "specs").mkdir(parents=True, exist_ok=True)
    for h, label in HANDS.items():
        k = int(np.nonzero(idx == h)[0][0]); p = radial(ZC[k] - o)
        hands.append({"idx": h, "label": label, "x": round(float(p[0]), 3), "y": round(float(p[1]), 3),
                      "d": round(float(np.linalg.norm(ZC[k] - o)), 2), "digits": len(specs[h]["digits"]),
                      "z": [round(float(v), 2) for v in ZC[k]]})
        (a.out / "specs" / f"{h}.json").write_text(json.dumps(clean_spec(specs[h]), indent=1) + "\n")
    dc = np.linalg.norm(ZC[abd] - o, axis=1)
    out = {"designs": designs, "corpus": corpus, "hands": hands, "orca_z": [round(float(v), 2) for v in o],
           "corpus_dist_pct": {str(q): round(float(np.percentile(dc, q)), 2) for q in (5, 50, 95, 99)},
           "source": "taskx-astra-analysis/idea2/campaign_map (map_latents.npz, camps_table.json); scripts/explore_map.py"}
    (a.out / "data.json").write_text(json.dumps(out, indent=1) + "\n")
    (a.out / "data.js").write_text("// written by scripts/explore_map.py\nconst DATA = " + json.dumps(out, separators=(",", ":")) + ";\n")
    print(f"{len(corpus)} corpus dots, hands {[(h['idx'], h['d']) for h in hands]} -> {a.out}")


if __name__ == "__main__":
    main()
