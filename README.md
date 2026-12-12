# Task X · Astra vs. Sol vs. Luna and the ORCA evolution replay

Open [index.html](index.html) locally after downloading the folder. All media and links work offline. GitHub shows HTML source, so download the files to use the interactive controls.

- [3D challenge](orbit.html) lets you rotate eight trios and reveal their designers. Five rounds are scored. Three bonus rounds show geometry ties. The cases were selected for illustration.
- [3D lineup for Blender or a GLB viewer](figs/orca_lineup.glb) shows the first case in metres. From left to right in the front view (+Z camera), the hands are parent 0f08, Astra, Sol and Luna. Mint indicates changed fingers. The static file includes no joints or contact simulation.
- [Scientific comparison figure](figs/hand_edits.png) · [Scalable SVG](figs/hand_edits.svg) · [Standalone HTML](figs/hand_edits.html)
- [Interactive model comparison](comparison.html) separates first-attempt validity and edit size from campaign search behavior.
- [13.5-second video for slides](figs/astra_replay.mp4)
- [Interactive evolution replay](replay.html) follows 0f08 → 6f45 → 2214 → f928.
- [Palm geometry and validity explorer](lab.html) lets you adjust the clearance region and compare 3,600 random mutation trials with and without repair.
- [Four talk figures and six exploratory figures](figs/)

## Astra vs. Sol vs. Luna

| Model | First attempts passing | Median valid first edit | Median search edit | Sibling cosine | Palm share |
|---|---:|---:|---:|---:|---:|
| Astra | 18/29 | 2.71 | 5.24 | 0.024 | 9.0% |
| Sol | 45/66 | 1.94 | 1.94 | 0.280 | 3.0% |
| Luna | 55/90 | 3.22 | 3.22 | 0.298 | 0.0% |

The first two columns use the [first-attempt benchmark](data/validity_sweep.json). The final three use [20 Astra edits at two campaign parents and 45 Sol and 55 Luna offline edits](data/model_comparison.json). Astra’s campaign edits can include feedback. The original slide uses all 65 Astra edits for its 17% palm figure. Edit size is 64-dimensional VAE distance. Sibling cosine measures average directional alignment.

[Comparison slide with rendered hands](figs/slide1_how_astra_searches.png) · [Validity sweep](figs/slide4_validity_vs_edit_size.png)

## What changed?

From 2214 to f928, Astra retained all four original palm pieces and all finger links. It added a mount and shifted the ring base 45 mm forward while rotating it 180°. Equal joint angles now curl the ring finger in opposite directions. The animation reconstructs motion from the hand specifications without simulating contact.

Mean H5Pinch progress fell from 0.895 to 0.393 across eight learners per design. This is a progress score, not a success probability. The experiment cannot isolate the mount, shift or rotation. The clearance box is an illustrative region. Grid estimates of the mount fronts (22 and 42 mm) differ from exact spec dimensions (24 and 44 mm).

## Reading the comparisons

The random mutator's edit distribution depends on the chosen settings. The 11× comparison in exploratory Figure 6 uses one operation. Only valid hands have measured latent distances. Model first attempts and repaired campaign designs have different selection criteria. Large first patches were rare, especially for Luna (one example).

## Sources

The archived 20261208-0926-orca_replica_evolution campaign supplied [scores and learner measurements](data/lineage.csv). Sibling designs 054c and 4fa9 are included for context. The [palm measurements](data/palm_slices_meta.json) and [validity sweep](data/validity_sweep.json) come from the Task X analysis suite. This is a presentation snapshot. The full training corpus and working analysis environment remain outside the package.
