# Presentation

The Task X talk in Typst (polylux, same stack as the Robotics Seminar decks). Material it builds on is in [../research/](../research/).

| Path | What it is |
|---|---|
| `slides.typ` | The deck: cover, then each subchapter from `content/`, then references |
| `content/` | One file per subchapter (`01_introduction.typ`, …), included from `slides.typ` |
| `template/` | `template.typ` (slide setup, look and helpers), `assets/` (SRL logo), `fonts/` (Inter) |
| `figures/` | Figures used on the slides; `figures/videos/` holds the hand turntable videos |
| `scripts/` | `hand_turntable.py` (looping hand videos), `lineage_cover.py` (the cover's Blender render of a lineage) and `design_tree_radial.py` (the radial tree of every design on the Evolution slide); see `scripts/README.md` |
| `main.bib` | Bibliography; cite with `#cite(<key>)` |

Build with Typst 0.15 and the bundled Inter fonts: `typst compile --font-path template/fonts slides.typ`, or live with `typst watch --font-path template/fonts slides.typ`. In VS Code, Tinymist picks up the fonts from `.vscode/settings.json`.

Videos are embedded with presio `media(...)`: they play in the [presio.xyz](https://presio.xyz) viewer, and other PDF viewers show the poster frame.
