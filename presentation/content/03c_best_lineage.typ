// The best lineage, replayed on the intro animation's layout. Included from slides.typ.
// OWNER: Ben.
#import "../template/template.typ": *

#slide[
  = Our best hand

  // TODO(Ben): reuse figures/task_intro (ORCA → blurred hand), unblur the best evolved hand at the end,
  // and morph through its lineage with each change highlighted (red / a "pop" around the edit).
  // Ends on: "and now in the real world" → demo.
  #placeholder(height: 1fr)[
    Lineage replay: ORCA → … → best hand, changes highlighted \
    Still rendering.
  ]
]

// The hand we printed and built: ea05 (campaign 20261210-1954-orca_minus_middle_little, gen 1), next to ORCA. Not
// the best hand (that is 3af4 at 2.22x): we built one that stays close to a human hand, so we can still teleoperate
// it. Renders: figures/built_hand/ (blender_hand_video.py stills of the ORCA replica seed cdf3 and ea05, 1200 px,
// 64 samples, then trimmed; see scripts/README.md, "The hand we built").
#slide[
  = The hand we built

  //TODO: make a blender evolution render

  #speaker-notes(
    "This is the hand we printed. It is not our best hand: the best ones change the hand so much that we could no longer teleoperate them. There is no single best hand, it is a trade-off, and this one still scores 1.58 times ORCA. Three changes: the middle finger is gone, the ring finger moved in, and the little finger is turned 35 degrees towards the wrist with its first link 40 percent longer, so it can brace the object from the side. The operator (Andreas) set the first part as the seed; the evolver added the longer little finger. Fitness: CPU-scored task progress on G2, G4, C4 and H5, 8 learners each, divided by ORCA's.",
  )

  #let hand(file, name, score) = stack(
    spacing: 0.6em,
    image("../figures/built_hand/" + file, height: 8.5cm),
    text(size: 0.8em)[*#name* #h(0.3em) #text(fill: muted, score)],
  )
  #v(1fr)
  #grid(
    columns: (1fr, auto, 1fr),
    align: center + horizon,
    hand("orca_trim.png", [ORCA], [1.00×]),
    text(size: 1.6em, fill: muted)[→],
    hand("ea05_trim.png", [ea05], [1.58× ORCA]),
  )
  #v(0.8em)
  #align(center, text(size: 0.7em)[
    no middle finger #h(0.6em)·#h(0.6em) ring finger moved in #h(0.6em)·#h(0.6em) little finger turned 35°, first link 40% longer
  ])
  #v(0.3em)
  #align(center, text(size: 0.6em, fill: muted)[
    Not our best hand: one we can still teleoperate
  ])
  #v(1fr)
]
