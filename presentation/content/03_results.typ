// Results: included from slides.typ, which applies the show rules.
// OWNER: Ben. At most three angles: best hands (here), model comparison (03b, Oliver),
// best lineage (03c, Ben); then the demo (03d, Nelson).
#import "../template/template.typ": *

#section-slide[03][Results]

#slide[
  = The best hands

  // The 16 best evolved hands by fitness vs ORCA (all campaigns, only the best GPT-6.3 Astra hand: its top ones are
  // near copies), then the top three large with their score, the evolver model and per-learner progress on each
  // fitness task (blue) against ORCA (red), as on the dashboard. CAD models rendered in Blender (cover style).
  // HTML animation (figures/best_hands/index.html, data and renders from scripts/best_hands.py).
  // Each campaign scores its own task set (astra 6.3: G2 G4 C4 H5 V2; gpt-6: G2 C1 H5 V2), so the ×ORCA
  // ratio is what compares across campaigns.
  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/best_hands/index.html"),
    name: "best_hands.html", // the HTML figures are all index.html; presio needs distinct attachment names
    // the top three's turntables (blender_hand_video.py) play once they are large; the poster has the stills
    assets: (path("../figures/best_hands/Inter-Regular.ttf"), path("../figures/best_hands/Inter-SemiBold.ttf"))
      + ("3af4", "ce76", "8662").map(s => path("../figures/best_hands/" + s + "_turntable.mp4")),
    placeholder: image("../figures/best_hands/poster.png", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    duration: 60, // grid (held 5 s), the top three move out turning, details by ~7.6 s; then they keep turning
    loop: false, // hold the final frame
    width: size.width,
    height: size.height,
  )))
]

#slide[
  = How good can it get?

  // TODO(Ben): fitness relative to ORCA (= 1.0) of the best hands per task (G2, G4, C4, H5),
  // e.g. the 6.3 Astra campaign at ~2.2. Chart rather than table if it reads better.
  #placeholder(height: 1fr)[
    Best fitness per task vs ORCA \
    Show of the specialist here if there is time
  ]
]

