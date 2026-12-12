# Behaviour-cloning lineage (NOT IN THE DECK)

**Not used in the talk.** Patrik, 13 Dec 2026: I would not include this animation; it repeats the slide
"Evolution: similar scores, four motors fewer" and costs 24 s. It is kept for reference. The slide that would
embed it is `content/02d_bc_lineage_NOT_IN_DECK.typ`, which `slides.typ` does not include.
`preview.mp4` is a recording of the animation, to watch it without presio.

Made by GPT-6.3 Astra on 12 Dec 2026 from the tree `20261212-0152-tree_e54d` (Patrik's behaviour-cloning run).

Open `index.html` locally for the 24-second animation. Append `?t=6.5` to freeze
a moment or `?static` for the final pose. The page runs offline. Its 1920 × 844
layout fits the content area below the slide heading. Presio receives the HTML,
two Inter fonts and six WebP sheets through `content/02d_bc_lineage_NOT_IN_DECK.typ`.
The PDF fallback is a separate screenshot of the last frame.

## Rebuild

Run from `presentation/` on the laptop that holds the tree (`TREE` below). Use the Task X environment
with MuJoCo 3.9, SciPy, NumPy and Pillow with WebP support. Blender 5.2 runs
the middle command with its own Python.

```bash
PY=/home/patrik/rwr/taskx/.venv/bin/python
S="$PWD/scripts/bc_lineage_render.py"
D="$PWD/figures/bc_lineage"
W=/tmp/bc_lineage_render   # work folder, about 150 rendered poses
TREE=/home/patrik/rwr/taskx_reduced_hands/evo_bridge/root/evolution/20261212-0152-tree_e54d
"$PY" -I "$S" export "$W" --tree "$TREE"
blender -b --factory-startup -t 22 --python-exit-code 1 -P "$S" -- render "$W" --cpu --samples 16
"$PY" -I "$S" pack "$W"
google-chrome --headless --hide-scrollbars --user-data-dir="$W/chrome" \
  --window-size=1920,844 --force-device-scale-factor=1 --virtual-time-budget=2000 \
  --screenshot="$D/poster.png" "file://$D/index.html?static"
typst compile --font-path template/fonts slides.typ
```

Omit `--cpu` for automatic OptiX or CUDA selection. Use `--resume` after an
interruption with unchanged inputs. For a preview add `--only tree_93f4 ring36
little36 fixed pair24 end` to the render command. Packing needs all 149 poses.

## Geometry and playback

The exporter checks every parent on the path and the disappearing position
actuators. It applies joint equalities before MuJoCo forward kinematics.
The wrist flange aligns models despite small changes to their root offsets.
Blender uses the model's capsule dimensions and triangulated palm hulls.
Narrow graphite bands separate links. Four area lights, pale ASA, aluminium
and AgX follow the deck's task renderer. Blue marks the affected links.
The camera also projects the joint anchors for the white markers.

The packer copies Inter from the template and replaces the generated data
between `/*ATLAS*/` and `/*END*/` in the HTML. It stores one still per motion
plus the changing area of each pose. The HTML draws the poses in both directions,
updates the angles and holds the final illustration. The motion demonstrates
constraints. It is independent of the controllers used for scoring.
