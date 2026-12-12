# Task X · How does Astra explore hand designs?

Download the folder and open [index.html](index.html). Everything works offline. GitHub shows only the HTML source.

## Files

| File | What it is |
|---|---|
| [index.html](index.html) | Landing page: 01 model comparison, 02 evolution replay, 03 edit validity, 04 3D challenge, 05 prompt comparison |
| [figs/cross_standard_prompt.png](figs/cross_standard_prompt.png) · [.svg](figs/cross_standard_prompt.svg) | Standard prompt comparison across Astra 6.3, Astra 6, Sol 6.2 and Luna 5.6 (examples, edit size, physical validity, sibling cosine) |
| [figs/cross_large_edit_prompt.png](figs/cross_large_edit_prompt.png) · [.svg](figs/cross_large_edit_prompt.svg) | Large-edit prompt comparison (examples, edit size, physical validity, sibling cosine) |
| [figs/hand_edits.png](figs/hand_edits.png) · [.svg](figs/hand_edits.svg) · [.html](figs/hand_edits.html) | Headline figure: Astra, Sol and Luna edits from a common parent |
| [figs/slide1_how_astra_searches.png](figs/slide1_how_astra_searches.png) | Original comparison slide with rendered hands |
| [figs/astra_replay.mp4](figs/astra_replay.mp4) | 13.5-second replay video for slides |
| [figs/slide2_evolution_over_generations.png](figs/slide2_evolution_over_generations.png) | Fitness and edited body part per generation |
| [figs/slide3_palm_case_study.png](figs/slide3_palm_case_study.png) | Palm recess case study |
| [figs/slide4_validity_vs_edit_size.png](figs/slide4_validity_vs_edit_size.png) | First-attempt validity vs. edit size, and failure reasons |
| [figs/fig6_astra_vs_mutator_e3.png](figs/fig6_astra_vs_mutator_e3.png) | Backup: Astra vs. a random mutator, Sol and Luna |
| [replay.html](replay.html) | Interactive replay of 0f08 → 6f45 → 2214 → f928 |
| [lab.html](lab.html) | Palm clearance and validity explorer (3,600 random trials) |
| [orbit.html](orbit.html) | 3D challenge: spot Astra's hand in eight trios |
| [figs/orca_lineup.glb](figs/orca_lineup.glb) | First lineup for Blender (metres; parent 0f08, Astra, Sol, Luna left to right) |

## Samples

Astra's search numbers use 20 edits at the two campaign parents 0f08 and 6f45 (palm share 9.0%, sibling cosine 0.024). Sol and Luna use 45 and 55 offline edits. Slide 1's palm panel pools all 65 Astra campaign edits (17%). Edit size is 64-dimensional VAE distance.

## Sources

- [data/lineage.csv](data/lineage.csv): scores and learner measurements from the archived 20261208-0926-orca_replica_evolution campaign
- [data/model_comparison.json](data/model_comparison.json): edit size, sibling cosine and palm share per model
- [data/validity_sweep.json](data/validity_sweep.json): first-attempt validity counts
- [data/palm_slices_meta.json](data/palm_slices_meta.json): palm cross-section measurements
- [data/cross_proposals.csv](data/cross_proposals.csv): per-proposal validity and 84-D descriptor edit distances across standard and large-edit prompt sets
- [data/cross_sibling_cos.json](data/cross_sibling_cos.json): within-parent sibling cosine similarity (distinct sibling calls, 95% bootstrap CI)

This is a presentation snapshot. The training corpus and analysis environment are not included.
