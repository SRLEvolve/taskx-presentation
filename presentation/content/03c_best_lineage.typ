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
// it. Renders: figures/built_hand/ (blender_hand_video.py stills of the ORCA replica seed cdf3, d774 and ea05, 1200 px,
// 64 samples, then trimmed; see scripts/README.md, "The hand we built").
#slide[
  = The hand we built

  #speaker-notes(
    "This is the hand we printed, step by step from ORCA. It is not our best hand: the best ones change the hand so much that we could no longer teleoperate them. There is no single best hand, it is a trade-off, and this one still scores 1.58 times ORCA. Step 1, the seed (Andreas): the middle finger is gone, the ring finger moved in, and the little finger is turned 35 degrees towards the wrist, so it can brace the object from the side: 1.31 times ORCA. Step 2, the evolver: the little finger's first link 40 percent longer, so it reaches the object: 1.58 times ORCA. Fitness: CPU-scored task progress on G2, G4, C4 and H5, 8 learners each, divided by ORCA's.",
  )

  // The steps from ORCA: the seed of campaign 20261210-1954-orca_minus_middle_little (d774, an operator design) and
  // its first evolved child ea05.
  #let hand(file, name, score, what) = stack(
    spacing: 0.6em,
    block(height: 7cm, align(center + bottom, image("../figures/built_hand/" + file, height: 100%))),
    text(size: 0.8em)[*#name* #h(0.3em) #text(fill: muted, score)],
    block(height: 2.4em, text(size: 0.6em, what)),
  )
  #let arrow = text(size: 1.6em, fill: muted)[→]
  #v(1fr)
  #grid(
    columns: (1fr, auto, 1fr, auto, 1fr),
    column-gutter: 0.5em,
    align: center + top,
    hand("orca_trim.png", [ORCA], [1.00×], []),
    pad(top: 3.2cm, arrow),
    hand("d774_trim.png", [d774], [1.31×], [no middle finger, ring finger moved in, \ little finger turned 35°]),
    pad(top: 3.2cm, arrow),
    hand("ea05_trim.png", [ea05], [1.58×], [little finger's first link 40% longer]),
  )
  #v(1fr)
]

// The hand we built on the POMDAR slide's two tasks: ea05's best learner per task, best of 8 seeds, ORCA clips' cameras,
// the hand from its CAD build (scripts/README.md). It pulls the rod through in 6.2 s; G2 Sphere peaks at 0.81.
#let rollout(name) = media(
  path("../figures/videos/" + name + ".mp4"),
  placeholder: image("../figures/videos/" + name + "_poster.png"),
  controls: false,
  width: 100%,
  aspect-ratio: 16 / 9,
)
#let family-label(name, col) = [#box(baseline: -0.15em, circle(radius: 0.28em, fill: col)) #h(0.25em) #text(fill: col, weight: "bold", name)]

#slide[
  = The hand we built on the tasks

  #v(1fr)
  #grid(
    columns: (1fr, 1fr),
    column-gutter: 1.5em,
    row-gutter: 0.6em,
    family-label("H5 Pinch", rgb("#5aa9e6")), family-label("G2 Sphere", rgb("#f5b700")),
    rollout("ea05_h5_pinch_rollout"), rollout("ea05_g2_sphere_rollout"),
  )
  #v(1fr)
]
