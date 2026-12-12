"""Data for the exploration map (figures/explore_map): every design of three campaigns on a 2-D view of the hand VAE.

Input: recommended_coords.json from the Astra analysis (taskx-astra-analysis/idea2/campaign_map, projection G1):
the 64-D latent of each design (tree VAE after GLSO, trained on the generated corpus) projected onto the top two
directions in which the Astra 6 and Astra 6.3 campaigns moved away from ORCA. ORCA is the origin; distance from ORCA
in the picture tracks the 64-D distance (Spearman 0.96 over the campaign designs).

Writes <out>/data.json and puts the same numbers into <out>/index.html (between the DATA markers).

    python -I taskx-presentation/presentation/scripts/explore_map.py recommended_coords.json \
        taskx-presentation/presentation/figures/explore_map
"""
import argparse, json, re
from pathlib import Path

CAMPS = {"Sol": "Sol", "Astra 6": "Astra 6", "Astra 6.3": "Astra 6.3"}   # coords file label -> label on the slide
CORPUS_PARTS = (0, 1, 4)   # generator A, B, D (walks from ORCA); C (hands from scratch) is a separate island, left out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("coords"); ap.add_argument("out")
    a = ap.parse_args()
    d = json.load(open(a.coords))
    r2 = lambda v: round(float(v), 2)  # noqa: E731
    designs = []
    for c in CAMPS:
        rows = [r for r in d["campaign"] if r["campaign"] == c]
        seed = next(r for r in rows if r["gen"] == 0)
        for r in rows:
            designs.append({"m": CAMPS[c], "id": r["id"][-4:], "gen": r["gen"], "parent": (r["parent"] or "")[-4:],
                            "status": r["status"], "lin": bool(r["on_best_lineage"]), "x": r2(r["x"]), "y": r2(r["y"]),
                            "rel": round(r["fit"] / seed["fit"], 3) if r.get("fit") else None})
    cs = d["corpus_sample"]
    corpus = [[r2(x), r2(y)] for x, y, p in zip(cs["x"], cs["y"], cs["part"]) if p in CORPUS_PARTS]
    data = {"designs": designs, "corpus": corpus, "spearman_2d_64d": r2(d["honesty"]["spearman_all"]),
            "source": "taskx-astra-analysis/idea2/campaign_map projection G1"}
    out = Path(a.out)
    (out / "data.json").write_text(json.dumps(data, indent=1) + "\n")
    html = out / "index.html"
    t = html.read_text()
    html.write_text(re.sub(r"/\*DATA\*/.*?/\*END\*/", lambda _: "/*DATA*/" + json.dumps(data, separators=(",", ":")) + "/*END*/", t, flags=re.S))
    print(f"{len(designs)} designs, {len(corpus)} corpus points -> {out}")


if __name__ == "__main__":
    main()
