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

Training-split dots (idea2/vae_v2/encode_map.py): --latents <npz> holds corpus_idx (a sample of the split the VAE was
trained on), the slide-A hands' own latents (hand_mu, found by part and seed) and per-part training counts. With
--data and --parts for the v2 corpus (data_abde_v2; parts 0,1,4 keep the cloud to ORCA walks A, B, D):
    python -I explore_map.py $I out_v2 --latents $I/campaign_map_v2/train_dots/map_latents_train.npz \
        --table $I/campaign_map_v2/camps_table.json --data $I/vae_data/data_abde_v2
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
    ap.add_argument("--latents", type=Path, help="npz from encode_map.py (default: campaign_map/map_latents.npz)")
    ap.add_argument("--table", type=Path, help="camps_table.json matching --latents (default: campaign_map/)")
    ap.add_argument("--data", type=Path, help="corpus data dir of the latents' model (default: vae_data/data_abcd)")
    ap.add_argument("--n-corpus", type=int, default=N_CORPUS, help="dots drawn (all sampled rows if larger)")
    ap.add_argument("--pics", help='JSON {"orca": [x, y], "<idx>": [x, y], ...}: slide-A picture slots (px, 1600x820) '
                    'when the hands\' dots move (default: map.js\'s v1 slots)')
    ap.add_argument("--even", type=float, default=0.0, help="flatten the cloud over the map: grid of this cell size (map "
                    "units); each hand is drawn with weight (hands in its cell)^-flatten (default 0: uniform over hands)")
    ap.add_argument("--flatten", type=float, default=1.0, help="with --even: 1 = about the same dots per cell, 0.5 = "
                    "density -> its square root, 0 = uniform over hands")
    ap.add_argument("--parts", default=",".join(map(str, CORPUS_PARTS)), help="corpus parts drawn as dots")
    ap.add_argument("--score", choices=("seed", "vsorca"), default="seed", help="pin height: fitness / the campaign's own "
                    "ORCA seed (seed), or the dashboard's fitness.vsOrca, the number the staircase slide shows (vsorca)")
    ap.add_argument("--g1-table", type=Path, help="compute G1 only from the designs in this (older) camps_table.json, so "
                    "a campaign that grew keeps the map's directions: corpus, slide-A hands and old designs stay put")
    a = ap.parse_args()
    cm_dir, data = a.idea2 / "campaign_map", a.data or a.idea2 / "vae_data" / "data_abcd"
    spec_data = a.idea2 / "vae_data" / "data_abcd"   # the slide-A hands' specs (HANDS are data_abcd test indices)
    parts = tuple(int(p) for p in a.parts.split(","))
    L = np.load(a.latents or cm_dir / "map_latents.npz")
    T = sorted((t for t in json.load(open(a.table or cm_dir / "camps_table.json")) if t["enc_i"] is not None), key=lambda t: t["enc_i"])
    assert [t["id"] for t in T] == list(L["camp_ids"])
    cmu = L["corpus_mu"].astype(float); mean, std = cmu.mean(0), cmu.std(0)
    ZC, Z = (cmu - mean) / std, (L["camp_mu"].astype(float) - mean) / std
    row = {t["id"]: i for i, t in enumerate(T)}

    # campaigns, seeds, G1
    camp = {m: [i for i, t in enumerate(T) if t["camp"].startswith(p)] for m, p in CAMPS.items()}
    seed = {m: next(i for i in camp[m] if T[i]["gen"] == 0) for m in CAMPS}
    g1_ids = {t["id"] for t in json.load(open(a.g1_table)) if t["enc_i"] is not None} if a.g1_table else None
    disp = np.array([Z[i] - Z[seed[m]] for m in G1_CAMPS for i in camp[m] if g1_ids is None or T[i]["id"] in g1_ids])
    B = np.linalg.svd(disp, full_matrices=False)[2][:2]
    # SVD signs are arbitrary: orient so Astra 6.3's edits head +x and Astra 6's +y (the v1 slide's [-1, 1] flip)
    for k, m in ((0, "Astra 6.3"), (1, "Astra 6")):
        if (np.array([Z[i] - Z[seed[m]] for i in camp[m] if g1_ids is None or T[i]["id"] in g1_ids]) @ B[k]).mean() < 0:
            B[k] = -B[k]

    def radial(v):   # exact length, G1 direction
        g = v @ B.T; r = np.linalg.norm(v, axis=-1); th = np.arctan2(g[..., 1], g[..., 0])
        return np.stack([r * np.cos(th), r * np.sin(th)], -1)

    designs, pos, err = [], {}, 0.0
    for m in CAMPS:
        rows = sorted(camp[m], key=lambda i: T[i]["gen"])
        fit0 = T[seed[m]]["fit"]
        scored = [i for i in rows if T[i]["fit"] is not None]
        best = max(scored, key=lambda i: T[i]["vsOrca"] if a.score == "vsorca" else T[i]["fit"])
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
                            "rel": (None if t["fit"] is None else
                                    round(t["vsOrca"], 3) if a.score == "vsorca" else round(t["fit"] / fit0, 3))})
    print(f"designs: {len(designs)}, worst distance error {err:.1e}")

    # corpus sample and slide-A hands (same rows and order as encode_all.py)
    o = Z[row[ORCA_ID]]
    own_hands = "hand_mu" in L.files
    idx = L["corpus_idx"] if "corpus_idx" in L.files else split_rows(data)
    assert len(idx) == len(cmu) and (np.load(data / "part.npy")[idx] == L["corpus_part"]).all()
    abd = np.nonzero(np.isin(L["corpus_part"], parts))[0]
    rng = np.random.default_rng(0)
    if a.even > 0:   # flatten over the map: bin every sampled hand's map position, weight hands by their cell's count
        cell = np.floor(radial(ZC[abd] - o) / a.even).astype(np.int64)
        _, inv_c, cnt = np.unique(cell, axis=0, return_inverse=True, return_counts=True)
        w = cnt[inv_c.ravel()].astype(float) ** -a.flatten
        n = min(a.n_corpus, len(abd))
        pick = np.sort(rng.choice(abd, n, replace=False, p=w / w.sum()))
        print(f"even: cell {a.even}, flatten {a.flatten}, {len(cnt)} cells -> {len(pick)} dots from {len(abd)}")
    else:
        pick = abd if a.n_corpus >= len(abd) else np.sort(rng.choice(abd, a.n_corpus, replace=False))
    corpus = [[round(float(x), 2), round(float(y), 2)] for x, y in radial(ZC[pick] - o)]
    specs = {}
    with gzip.open(spec_data / "test_specs.jsonl.gz", "rt") as f:
        for line in f:
            r = json.loads(line)
            if r["idx"] in HANDS:
                specs[r["idx"]] = r["spec"]
    hands = []
    (a.out / "specs").mkdir(parents=True, exist_ok=True)
    for j, (h, label) in enumerate(HANDS.items()):
        if own_hands:
            assert int(L["hand_v1_idx"][j]) == h
            zh = (L["hand_mu"][j].astype(float) - mean) / std
        else:
            zh = ZC[int(np.nonzero(idx == h)[0][0])]
        p = radial(zh - o)
        hands.append({"idx": h, "label": label, "x": round(float(p[0]), 3), "y": round(float(p[1]), 3),
                      "d": round(float(np.linalg.norm(zh - o)), 2), "digits": len(specs[h]["digits"]),
                      "z": [round(float(v), 2) for v in zh]})
        (a.out / "specs" / f"{h}.json").write_text(json.dumps(clean_spec(specs[h]), indent=1) + "\n")
    dc = np.linalg.norm(ZC[abd] - o, axis=1)
    out = {"designs": designs, "corpus": corpus, "hands": hands, "orca_z": [round(float(v), 2) for v in o],
           "corpus_dist_pct": {str(q): round(float(np.percentile(dc, q)), 2) for q in (5, 50, 95, 99)},
           "source": "taskx-astra-analysis/idea2/campaign_map (map_latents.npz, camps_table.json); scripts/explore_map.py"}
    if a.even > 0:
        out["corpus_even_cell"] = a.even; out["corpus_flatten"] = a.flatten
    if a.pics:
        out["pics"] = json.loads(a.pics)
    if "train_counts" in L.files:   # for the caption: how many training hands the dots are drawn from
        out["corpus_split"] = str(L["corpus_split"])
        inv = {0: "A", 1: "B", 2: "C", 3: "S", 4: "D", 5: "E"}
        tc = json.loads(str(L["train_counts"]))
        out["train_total"] = sum(tc.values()); out["train_shown_parts"] = sum(tc.get(inv[p], 0) for p in parts)
    (a.out / "data.json").write_text(json.dumps(out, indent=1) + "\n")
    (a.out / "data.js").write_text("// written by scripts/explore_map.py\nconst DATA = " + json.dumps(out, separators=(",", ":")) + ";\n")
    print(f"{len(corpus)} corpus dots, hands {[(h['idx'], h['d']) for h in hands]} -> {a.out}")


if __name__ == "__main__":
    main()
