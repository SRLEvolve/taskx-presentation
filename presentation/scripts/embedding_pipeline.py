"""Panels for the backup slide "From hand to embedding" (content/05_appendix.typ).

Input: figures/embedding_pipeline/orca.json, real outputs of the v2 Tree VAE (run final_abde_v2_l64_g20/s0) for ORCA,
written on Brev by taskx-astra-analysis/idea2/vae_v2/slide_pipeline_export.py (enc + geo stages, z = mu).
Output: transparent PNGs next to it: tree.png (the hand as a tree, nodes coloured by joint type) and latent.png (the
64 numbers). The three training pictures are Blender renders: scripts/embedding_blender.py.

  uv run --no-project --with matplotlib python scripts/embedding_pipeline.py
"""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / "figures" / "embedding_pipeline"
for f in (HERE / "template" / "fonts").glob("*.ttf"):
    font_manager.fontManager.addfont(str(f))
plt.rcParams.update({"font.family": "Inter", "font.size": 11, "text.color": "white", "axes.edgecolor": "white"})

WHITE, MUTED, YELLOW = "#ffffff", "#969696", "#f5b700"
BLUE, GREEN, ORANGE = "#5aa9e6", "#8bc34a", "#e8956b"
TYPE_COL = {1: MUTED, 2: BLUE, 3: "#5c5c5c", 4: "#b39ddb", 5: "#f48fb1"}   # base, actuated, fixed, coupled, passive (as the slide legend)
DIG = ["thumb", "index", "middle", "ring", "little"]
d = json.load(open(OUT / "orca.json"))


def save(fig, name):
    fig.savefig(OUT / name, dpi=300, transparent=True)
    plt.close(fig)
    print("wrote", OUT / name)


def tree():
    """Palm node, then per digit a chain base -> links, coloured by node type. Thumb first (canonical order)."""
    T = np.array(d["type_true"])
    fig, ax = plt.subplots(figsize=(3.4, 3.0))
    ax.set_axis_off(); ax.set_aspect("equal")
    xs = np.linspace(-2.0, 2.0, 5)
    palm = (0.0, 0.0)
    for i, x in enumerate(xs):
        chain = [p for p in range(T.shape[1]) if T[i, p] > 0]
        pts = [(x, 1.0 + 0.62 * k) for k in range(len(chain))]
        ax.plot([palm[0], pts[0][0]], [palm[1], pts[0][1]], color=MUTED, lw=1.4, zorder=1)
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=MUTED, lw=1.4, zorder=1)
        for (px, py), p in zip(pts, chain):
            t = T[i, p]
            ax.scatter(px, py, s=120 if t == 1 else 95, color=TYPE_COL[t], marker="s" if t == 1 else "o",
                       zorder=3, edgecolors="black", linewidths=0.6)
        ax.text(x, 1.0 + 0.62 * 4 + 0.35, DIG[i], ha="center", va="bottom", fontsize=10, color=MUTED)
    ax.add_patch(FancyBboxPatch((-0.55, -0.3), 1.1, 0.6, boxstyle="round,pad=0.02,rounding_size=0.12",
                                facecolor="#333333", edgecolor=WHITE, lw=1.2, zorder=3))
    ax.text(0, 0, "palm", ha="center", va="center", fontsize=10, zorder=4)
    ax.set_xlim(-2.5, 2.5); ax.set_ylim(-0.45, 4.15)
    fig.subplots_adjust(0, 0, 1, 1)
    save(fig, "tree.png")


def latent():
    """The 64 numbers of z = mu as a 16 x 4 block, diverging colours."""
    mu = np.array(d["mu"]).reshape(16, 4)
    v = np.abs(mu).max()
    fig, ax = plt.subplots(figsize=(0.9, 3.0))
    ax.imshow(mu, cmap="coolwarm", vmin=-v, vmax=v, aspect="equal")
    ax.set_xticks(np.arange(-0.5, 4, 1), minor=True); ax.set_yticks(np.arange(-0.5, 16, 1), minor=True)
    ax.grid(which="minor", color="black", lw=0.8); ax.tick_params(which="both", length=0, labelbottom=False, labelleft=False)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.subplots_adjust(0, 0, 1, 1)
    save(fig, "latent.png")


if __name__ == "__main__":
    tree(); latent()
