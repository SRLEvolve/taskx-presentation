// Method: included from slides.typ, which applies the show rules.
// OWNER: Ben. Order (from the 2026-12-12 call): design → loop → tree of everything we tried.
#import "../template/template.typ": *

#section-slide[02][Evolution]

#slide[
  = What is a "Design"?

  // Left: a trimmed piece of the JSON spec of b1f7 (gen 6, middle finger removed; evolve's
  // results/design_tree/specs/20261119-0902-g6s2c0-b1f7.json). Right: its CAD, rendered alone at full
  // finish with scripts/lineage_cover.py (the same hand as the last one on the cover).
  #grid(
    columns: (1.3fr, 1fr),
    column-gutter: 1.5em,
    align: horizon,
    text(size: 0.68em)[
      ```json
      {
        "schema_version": "2.1",
        "material": "rigid_plastic",
        "palm": { "parts": [ … 3 convex hulls … ] },
        "digits": [
          { "name": "thumb", … },
          { "name": "index",
            "base_pos_m": [-0.0305, -0.0007, 0.0744],
            "links": [
              { "shape": "capsule",
                "length_m": 0.038, "radius_m": 0.0105,
                "joint": { "mode": "actuated",
                           "range_deg": [-20, 110] } },
              …
            ] },
          { "name": "ring", … },
          { "name": "little", … }
        ]
      }
      ```
    ],
    align(center)[
      #image("../figures/design/b1f7_render.png", height: 8.5cm)
      #text(size: 0.55em, fill: muted)[b1f7 · gen 6 · middle finger removed]
    ],
  )

  // #v(1fr)
  // #align(center, text(size: 0.8em)[
  //   A design is a plain text file, so the whole evolution lives in git: every child is a diff of its parent.
  // ])
]

#slide[
  = Evolution loop

  // One generation of the trainlab loop on Brev, as an HTML animation (figures/evolve_loop/index.html).
  // TODO: maybe replace the dots with small renders of the hands, to make it more visually interesting.
  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/evolve_loop/index.html"),
    name: "evolve_loop.html", // both HTML figures are index.html; presio needs distinct attachment names
    assets: (path("../figures/evolve_loop/Inter-Regular.ttf"), path("../figures/evolve_loop/Inter-SemiBold.ttf")),
    placeholder: image("../figures/evolve_loop/poster.png", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    duration: 31.2, // three scripted generations of 10.4 s each, then it repeats
    loop: true,
    width: size.width,
    height: size.height,
  )))
]

// Every hand design we tried, as a radial tree that grows out from ORCA (scripts/design_tree_radial.py).
// An HTML animation: presio plays it (hover a node for its details); other PDF viewers show the poster.
#slide[
  = Evolution

  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/design_tree/index.html"),
    assets: (path("../figures/design_tree/Inter-Regular.ttf"), path("../figures/design_tree/Inter-SemiBold.ttf")),
    placeholder: image("../figures/design_tree/poster.png", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    duration: 5, // the tree finishes growing at about 4.5 s
    loop: false, // stop on the grown tree
    width: size.width,
    height: size.height,
  )))
]

#slide[
  = Some more details

  // TODO(Ben): screenshots of the dashboard UI, the Telegram bot; a lighthearted note on how bad the
  // early (open) models were at this. Could move to the backup slides.
  #placeholder(height: 1fr)[Dashboard · Telegram bot · early models going off the rails]
]
