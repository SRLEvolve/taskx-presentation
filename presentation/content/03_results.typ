// Results: included from slides.typ, which applies the show rules.
// OWNER: Ben. At most three angles: best hands (here), model comparison (03b, Oliver),
// best lineage (03c, Ben); then the demo (03d, Nelson).
#import "../template/template.typ": *

#section-slide[03][Results]

#slide[
  = The hands

  // The evolved hands by fitness vs ORCA (all campaigns, only the best GPT-6.3 Astra hand: its top ones are near
  // copies): the best 16 as a 4x4 grid, then the view pulls back and the other ~70 appear around them, fading out at
  // the edges, so the grid seems to go on ("we tried a lot of hands"); the hand we built (ea05) sits next to the block (no mark).
  // Then the best two and the built hand (ea05) large, with their score, the evolver model and per-learner
  // progress on each fitness task (blue) against ORCA (red), as on the dashboard. CAD models rendered in Blender (cover style).
  // HTML animation (figures/best_hands/index.html, data and renders from scripts/best_hands.py).
  // Each campaign scores its own task set (astra 6.3: G2 G4 C4 H5 V2; gpt-6: G2 C1 H5 V2), so the ×ORCA
  // ratio is what compares across campaigns.
  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/best_hands/index.html"),
    name: "best_hands.html", // the HTML figures are all index.html; presio needs distinct attachment names
    // the top three's turntables (blender_hand_video.py) play once they are large; the poster has the stills
    assets: (path("../figures/best_hands/Inter-Regular.ttf"), path("../figures/best_hands/Inter-SemiBold.ttf"))
      + ("3af4", "ce76", "ea05").map(s => path("../figures/best_hands/" + s + "_turntable.mp4")),
    placeholder: image("../figures/best_hands/poster.jpg", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    duration: 60, // grid, pull-back by ~4 s, the three featured hands move out at 7.5 s, details by ~9.6 s; then they keep turning
    loop: false, // hold the final frame
    width: size.width,
    height: size.height,
  )))
]

#slide[
  = Our best hand

  // Case-opening reel (scripts/case_opening.py, Blender): the evolved hands slide past the line with a click per card,
  // tier bar coloured by × ORCA, stop on the gold "?" card, which opens on the best hand so far (3af4, GPT-6.3 Astra,
  // 2.22× ORCA), then turning for 20 s (27 s in all). Sound: a case-opening clip from its first click; the strip passes
  // a card at each click burst and the flash lands on the clip's reveal hit. Holds the last frame.
  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/case_opening/case_opening.mp4"),
    placeholder: image("../figures/case_opening/poster.jpg", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    autoplay: true,
    loop: false,
    width: size.width,
    height: size.height,
  )))
]

// The same two tasks as the POMDAR slide (ORCA's PPO fails H5 Pinch), now with the best hand: its best learner per task,
// best of 8 seeds, rendered with the ORCA clips' cameras, the hand from its CAD build (scripts/README.md, policy_rollout.py).
// 3af4 pulls the rod through in 4.6 s (ORCA: 0.33 of the way); on G2 Sphere it peaks at 0.85 (ORCA 0.86).
#let rollout(name) = media(
  path("../figures/videos/" + name + ".mp4"),
  placeholder: image("../figures/videos/" + name + "_poster.jpg"),
  controls: false,
  width: 100%,
  aspect-ratio: 16 / 9,
)
#let family-label(name, col) = [#box(baseline: -0.15em, circle(radius: 0.28em, fill: col)) #h(0.25em) #text(fill: col, weight: "bold", name)]

// presio autoplays only one plain video per slide, so each slide's two clips are one side-by-side video
// (scripts/README.md, "Side-by-side video pairs"); the shorter clip holds its last frame.
#let pair(name) = grid.cell(colspan: 2, media(
  path("../figures/videos/" + name + ".mp4"),
  placeholder: image("../figures/videos/" + name + "_poster.jpg"),
  controls: false,
  width: 100%,
  aspect-ratio: 1988 / 540,
))

#slide[
  = Our best hand on the tasks

  #v(1fr)
  #grid(
    columns: (1fr, 1fr),
    column-gutter: 1.5em,
    row-gutter: 0.6em,
    family-label("H5 Pinch", rgb("#5aa9e6")), family-label("G2 Sphere", rgb("#f5b700")),
    pair("3af4_pair"), // H5 Pinch | G2 Sphere, one video so both start together
  )
  #v(1fr)
]
