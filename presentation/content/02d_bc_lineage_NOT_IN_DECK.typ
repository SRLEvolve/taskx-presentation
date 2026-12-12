// ============================================================================================
// NOT IN THE DECK. Kept for reference only; slides.typ does not include this file.
//
// Patrik (owner), 13 Dec 2026: I would NOT include this slide. It repeats the slide before it
// ("Evolution: similar scores, four motors fewer" in 02c_behavior_cloning.typ) and costs 24 s.
//
// What it is: a 24-second HTML animation (figures/bc_lineage/, made by GPT-6.3 Astra): the tree of the
// 11 hands of the behaviour-cloning run, then each of the four motor removals shown on a rendered hand.
// Watch it without building anything: figures/bc_lineage/preview.mp4.
// To try it in the deck anyway: add  #include "content/02d_bc_lineage_NOT_IN_DECK.typ"  after the 02c
// line in slides.typ (adds about 4 MB to the PDF).
// ============================================================================================
#import "../template/template.typ": *

// The four mechanical changes on the path to 9d78. Rebuild with scripts/bc_lineage_render.py.
#slide[
  = The 12-motor hand keeps all five fingers

  #speaker-notes("Eleven designs. Follow the green path. One motor now curls the ring finger. The little finger works the same way, except the outer joint bends about half as far. Watch the ring finger swing sideways. We fixed that angle. Finally, the ring motor takes over the middle knuckle too. Twelve motors, all five fingers."
    + " The angles illustrate the couplings. Fitness on this run was about 1.07 relative to ORCA. The difference from the starting hand is smaller than the variation between runs. Source is the 12 December behaviour-cloning tree 20261212-0152-tree_e54d, from 93f4 through 838c, 6b4d and a716 to 9d78.")

  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/bc_lineage/index.html"),
    name: "bc_lineage.html",
    assets: (
      path("../figures/bc_lineage/Inter-Regular.ttf"),
      path("../figures/bc_lineage/Inter-SemiBold.ttf"),
      path("../figures/bc_lineage/tree.webp"),
      path("../figures/bc_lineage/still.webp"),
      path("../figures/bc_lineage/ring.webp"),
      path("../figures/bc_lineage/little.webp"),
      path("../figures/bc_lineage/side.webp"),
      path("../figures/bc_lineage/pair.webp"),
    ),
    placeholder: image("../figures/bc_lineage/poster.png", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    duration: 24,
    loop: false,
    width: size.width,
    height: size.height,
  )))
]
