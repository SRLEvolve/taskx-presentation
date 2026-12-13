"""Hand renders for the evolution-loop animation (figures/evolve_loop/index.html): the base and the children of its three
scripted generations, inlined as data URIs between /*HANDS*/ and /*END*/ so the page needs no extra assets.

    python -I evolve_loop_hands.py figures/evolve_loop/index.html

The renders are the best-hands grid stills (figures/best_hands/renders/<id>.png, see README) and ORCA from
figures/built_hand/orca_trim.png, shrunk to 160 px with `magick`. The hands are real designs of the keep-all-fingers
campaign (20261210-0144), placed to illustrate the loop: ORCA -> ebef (kept in generation 1) -> 6763 (kept in
generation 2). Failed children (red) use stand-ins, since a failed design has no render. The order of each
generation's children follows GENS in index.html (r rejected, k kept, f failed).
"""
from __future__ import annotations

import base64
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FIG = Path(__file__).resolve().parent.parent / "figures"
BASE = ["orca", "ebef", "6763"]
KIDS = [["e5a3", "ebef", "2cdc", "17fa"],   # r k f r
        ["3c9f", "794e", "50c9", "6763"],   # r r r k
        ["fb74", "4668", "7c1e", "0a04"]]   # f r r r


def uri(name: str, tmp: Path) -> str:
    src = FIG / "built_hand" / "orca_trim.png" if name == "orca" else FIG / "best_hands" / "renders" / f"{name}.png"
    out = tmp / f"{name}.webp"   # WebP: ~5x smaller than PNG in the page
    subprocess.run(["magick", str(src), "-trim", "+repage", "-resize", "160x160", "-gravity", "center",
                    "-background", "none", "-extent", "176x176", "-quality", "85", str(out)], check=True)
    return "data:image/webp;base64," + base64.b64encode(out.read_bytes()).decode()


def main() -> None:
    html = Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        data = {"BASE": [uri(n, tmp) for n in BASE], "KIDS": [[uri(n, tmp) for n in g] for g in KIDS]}
    text = re.sub(r"/\*HANDS\*/.*?/\*END\*/", lambda _: "/*HANDS*/" + json.dumps(data) + "/*END*/", html.read_text(),
                  flags=re.S)
    html.write_text(text)


if __name__ == "__main__":
    main()
