# Task X · Astra and the ORCA hand

Open [index.html](index.html) locally after downloading the folder. All media and links work offline. GitHub shows HTML source, so download the files to use the interactive controls.

- [13.5-second video for slides](figs/astra_replay.mp4)
- [Interactive evolution replay](replay.html) follows 0f08 → 6f45 → 2214 → f928.
- [Palm geometry and validity explorer](lab.html) lets you adjust the clearance region and compare 3,600 random mutation trials with and without repair.
- [Four talk figures and six exploratory figures](figs/)

## What changed?

From 2214 to f928, Astra retained all four original palm pieces and all finger links. It added a mount and shifted the ring base 45 mm forward while rotating it 180°. Equal joint angles now curl the ring finger in opposite directions. The animation reconstructs motion from the hand specifications without simulating contact.

Mean H5Pinch progress fell from 0.895 to 0.393 across eight learners per design. This is a progress score, not a success probability. The experiment cannot isolate the mount, shift or rotation. The clearance box is an illustrative region. Grid estimates of the mount fronts (22 and 42 mm) differ from exact spec dimensions (24 and 44 mm).

## Reading the comparisons

The random mutator's edit distribution depends on the chosen settings. The 11× comparison in exploratory Figure 6 uses one operation. Only valid hands have measured latent distances. Model first attempts and repaired campaign designs have different selection criteria. Large first patches were rare, especially for Luna (one example).

## Sources

The archived 20261208-0926-orca_replica_evolution campaign supplied [scores and learner measurements](data/lineage.csv). Sibling designs 054c and 4fa9 are included for context. The [palm measurements](data/palm_slices_meta.json) and [validity sweep](data/validity_sweep.json) come from the Task X analysis suite. This is a presentation snapshot. The full training corpus and working analysis environment remain outside the package.
