"""Dark version of the POMDAR benchmark overview figure for the black slides.

The PDF (figures/pomdar/benchmark_overview_colored.pdf, from the POMDAR paper's overview) has a transparent background, but
black text and lines and dark family colours that vanish on black. This converts it to SVG (pdftocairo, poppler) and
recolours: black -> near-white, each family colour -> the lighter one the slides use (scatter plot in 01_introduction.typ).
Usage: python -I scripts/benchmark_overview_dark.py figures/pomdar/benchmark_overview_colored.pdf figures/pomdar/benchmark_overview_dark.svg
"""
import subprocess
import sys
import tempfile
from pathlib import Path

RECOLOR = {
    "rgb(0%, 0%, 0%)": "rgb(92%, 92%, 92%)",  # text, arrows, outlines
    "rgb(3.137207%, 25.489807%, 36.077881%)": "#5aa9e6",  # horizontal
    "rgb(75.294495%, 0%, 0%)": "#ef5350",  # continuous
    "rgb(32.940674%, 50.98114%, 20.783997%)": "#8bc34a",  # vertical
    "rgb(75.686646%, 56.863403%, 0%)": "#f5b700",  # grasping (labels)
    "rgb(100%, 75.294495%, 0%)": "#f5b700",  # grasping (frame)
}

src, dst = map(Path, sys.argv[1:3])
with tempfile.TemporaryDirectory() as tmp:
    svg = Path(tmp) / "fig.svg"
    subprocess.run(["pdftocairo", "-svg", str(src), str(svg)], check=True)
    text = svg.read_text()
for old, new in RECOLOR.items():
    for attr in ("fill", "stroke"):
        text = text.replace(f'{attr}="{old}"', f'{attr}="{new}"')
dst.write_text(text)
print(f"wrote {dst}")
