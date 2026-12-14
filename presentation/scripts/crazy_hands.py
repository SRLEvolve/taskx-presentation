"""The "craziest hands" slide: every design as a wall of tiles, then nine unusual ones move out into a 3x3 grid.

    python -I crazy_hands.py figures/best_hands figures/crazy_hands     (needs pillow)

The wall is the hands of the "best hands" slide (figures/best_hands/data.json and renders/) plus the renders in
figures/crazy_hands/renders/. The nine hands, their names and captions are PICKS below. Scores are fitness relative to
ORCA, as on the other slides. Four picks come from campaign 20261209-1338-open_ideas_v1_fix_copy_c (creative angle,
GPT-6.2 Astra), which is not in the design tree; that campaign's ORCA replica seed scores 1.50x on this scale, so
its children are not better than their seed. Triad's score comes from its own campaign's runs (see PICKS). Their pictures and Triad's are Blender renders of the simulation model
(capsules, no CAD build): blender_hand_video.py turntable --primitives, see scripts/README.md.

Writes index.html (pictures as data URIs between /*DATA*/ and /*END*/); ?static shows the last frame, ?t=<s> a moment.
"""
from __future__ import annotations

import base64
import io
import json
import random
import sys
from pathlib import Path

from PIL import Image

# short id, name, what it is, score line
PICKS = [
    ("3af4", "Keelshoe", "the best hand so far", "2.22× ORCA"),
    ("054c", "Two thumbs", "a second, hooked thumb below the little finger", "1.85× ORCA · not kept"),
    ("0ffd", "Key chuck", "a spindle in the palm turns a folding jaw", "1.89× ORCA · not kept"),
    ("c8a6", "Four fingers", "no middle finger, thumb swung inward", "1.66× ORCA · not kept"),
    ("52bb", "Feed drum", "a powered rubber drum as the index fingertip", "1.38× ORCA · not kept"),
    ("320e", "Ball applicator", "a pusher in the palm ejects the sphere", "1.35× ORCA · not kept"),
    ("f928", "Reverse ring clamp", "the ring finger turned 180° to face the others", "1.19× ORCA · not kept"),
    ("b820", "Fruit-picker fork", "a fork on the palm around the sphere's post", "failed in training"),
    # Triad: its own campaign (evolve branch lorenzo/triad), best hand e1_c2 after 10 generations. Not the dashboard's
    # number: against ORCA from the benchmark start pose (experiments/orca_rebaseline there, 30 Nov, 3 learners, CPU
    # scored), Triad / ORCA is sphere 0.744 / 0.548, small cylinder 0.705 / 0.663, spinner 0.739 / 0.217, pinch
    # 0 / 0.082: mean of the four ratios 1.46, ratio of the sums 1.45. Scissors (the filter) 0.752 / 1.000.
    ("triad", "Triad", "three digits: prompted by us, then evolved", "1.45× ORCA"),
]


def uri(path: Path, px: int) -> str:
    im = Image.open(path).convert("RGBA")
    im.thumbnail((px, px), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=82)
    return base64.b64encode(buf.getvalue()).decode()


def main() -> None:
    best, out = Path(sys.argv[1]), Path(sys.argv[2])
    picks = {p[0]: p for p in PICKS}
    files = {p.stem: p for p in sorted((best / "renders").glob("*.png"))}
    files.update({p.stem: p for p in sorted((out / "renders").glob("*.png"))})
    missing = [s for s in picks if s not in files]
    if missing:
        sys.exit(f"no render for {missing}")
    order = [h["short"] for h in json.loads((best / "data.json").read_text())["hands"] if h["short"] in files]
    order += [s for s in files if s not in order]
    random.Random(7).shuffle(order)   # the picks sit scattered over the wall
    data = []
    for s in order:
        p = picks.get(s)
        data.append({"short": s, "img": uri(files[s], 420 if p else 150),
                     **({"pick": PICKS.index(p), "name": p[1], "what": p[2], "score": p[3]} if p else {})})
    page = (out / "index.html").read_text()
    a, b = page.index("/*DATA*/") + len("/*DATA*/"), page.index("/*END*/")
    (out / "index.html").write_text(page[:a] + json.dumps(data) + page[b:])
    print(f"{len(data)} hands, {len(picks)} picks -> {out / 'index.html'}")


if __name__ == "__main__":
    main()
