# Presentation

The Task X talk in Typst (polylux, same stack as the Robotics Seminar decks). Material it builds on is in [../research/](../research/).

| Path | What it is |
|---|---|
| `slides.typ` | The deck: cover, then each subchapter from `content/`, then references and the appendix |
| `content/` | One file per subchapter (`01_introduction.typ`, …), included from `slides.typ` |
| `template/` | `template.typ` (slide setup, look and helpers), `assets/` (SRL logo), `fonts/` (Inter) |
| `figures/` | Figures used on the slides; `figures/videos/` holds the hand turntable videos |
| `scripts/` | `hand_turntable.py` (looping hand videos), `lineage_cover.py` (the cover's Blender render of a lineage) and `design_tree_radial.py` (the radial tree of every design on the Evolution slide); see `scripts/README.md` |
| `main.bib` | Bibliography; cite with `#cite(<key>)` |

## Who edits what

Each slide group is its own file in `content/`, with its owner in the header and `TODO(name)` notes on what goes on each slide. Edit your own file (or add a new one and `#include` it in `slides.typ`), so we rarely touch the same lines. Animations go in `figures/<name>/index.html` as HTML, like `figures/evolve_loop/`.

| File | Slides | Owner |
|---|---|---|
| `01_introduction.typ` | Hook (LLMs and 3D), the task, POMDAR (credit Dennis); task videos with a panning camera rendered by Patrik | Ben |
| `02_evolve.typ` | Design spec, evolution loop, tree of all designs, UI and bot | Ben |
| `02b_engineering.typ` | What we changed (GPU sim, start poses, training); time per generation | Klaus; speedup chart Ben |
| `02c_behavior_cloning.typ` | LLM as teacher, behaviour cloning results (see the hint in the file) | Patrik |
| `03_results.typ` | Best hands grid and top three (`figures/best_hands/`, `scripts/best_hands.py`), best fitness vs ORCA | Ben |
| `03b_model_comparison.typ` | Score per model (open → Sol → 6.2 → 6.3 Astra), how Astra searches | Oliver |
| `03c_best_lineage.typ` | Replay of the best lineage, changes highlighted | Ben |
| `03d_demo.typ` | Live demo | Nelson, Andreas |
| `04b_limitations.typ` | Tasks, not models, are the bottleneck | Patrik |
| `04_conclusion.typ` | Conclusion; outlook (reusable pipeline) | Ben; outlook Klaus |
| `05_appendix.typ` | Appendix after the references: demo backup video | Nelson, Andreas |

Goal: a rough full draft to Dennis by the end of 2026-12-12.

Build with Typst 0.15 and the bundled Inter fonts: `typst compile --font-path template/fonts slides.typ`, or live with `typst watch --font-path template/fonts slides.typ`. In VS Code, Tinymist picks up the fonts from `.vscode/settings.json`. `slides.pdf` is gitignored: CI builds and deploys it (see the top-level README).

Videos are embedded with presio `media(...)`: they play in the [presio.xyz](https://presio.xyz) viewer, and other PDF viewers show the poster frame.
