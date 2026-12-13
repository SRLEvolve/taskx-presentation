// Method: included from slides.typ, which applies the show rules.
// OWNER: Ben. Order (from the 2026-12-12 call): design → loop → tree of everything we tried.
#import "../template/template.typ": *

#section-slide[02][Evolution]

#slide[
  = What is a "Hand Design"?

  // Left: a trimmed piece of the JSON spec of b1f7 (gen 6, middle finger removed; evolve's
  // results/design_tree/specs/20261119-0902-g6s2c0-b1f7.json). Right: its CAD turning, rendered in Blender (the same
  // hand as the last one on the cover).
  #v(1fr)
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
      #only("2-")[
        // b1f7 turning (blender_hand_video.py turntable of figures/lineage/cad/b1f7, 8 s, 720 px, as the best hands)
        #media(
          path("../figures/design/b1f7_turntable.mp4"),
          placeholder: image("../figures/design/b1f7_turntable_poster.jpg", height: 8.5cm),
          controls: false,
          autoplay: true, // turns as soon as it appears
          loop: true,
          width: 8.5cm,
          height: 8.5cm,
        )
        #text(size: 0.55em, fill: muted)[b1f7 · gen 6 · middle finger removed]
      ]
    ],
  )
  #v(1fr)

  // #v(1fr)
  // #align(center, text(size: 0.8em)[
  //   A design is a plain text file, so the whole evolution lives in git: every child is a diff of its parent.
  // ])
]

#slide[
  = Evolution loop

  // One generation of the trainlab loop on Brev, as an HTML animation (figures/evolve_loop/index.html). Bigger step
  // names and one short line each (2026-12-13 dry run: less text, but say where training happens and what the score is);
  // the details are in the speaker notes.
  // The children and the base are small hand renders (scripts/evolve_loop_hands.py); the ring colour gives the
  // outcome (blue in flight, green kept, grey rejected, red failed a check), so there is no legend.
  #speaker-notes(
    "One generation. Evolver: an LLM agent reads the last rollouts and its notes and proposes 4 children, each a patch to the JSON spec plus start poses. Build: schema, buildability and static checks; broken hands stop here (red). Train: this is where the time goes, for every task we train 8 PPO policies on the GPU twin. Score: each learner is scored on the CPU benchmark; the score is task progress from 0 to 1, averaged over learners and tasks, and divided by ORCA's, so 2x means twice ORCA's progress. Judge: a child is kept only if it beats its parent by a margin (Welch test), and the judge agent writes notes for the next round. The kept child is the new base.",
  )
  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/evolve_loop/index.html"),
    name: "evolve_loop.html", // both HTML figures are index.html; presio needs distinct attachment names
    assets: (path("../figures/evolve_loop/Inter-Regular.ttf"), path("../figures/evolve_loop/Inter-SemiBold.ttf")),
    placeholder: image("../figures/evolve_loop/poster.jpg", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    duration: 78, // three scripted generations of 26 s each (SLOW = 2.5 in the page), then it repeats
    loop: true,
    width: size.width,
    height: size.height,
  )))
]

// Every hand design we tried, as a radial tree that grows out from ORCA (scripts/design_tree_radial.py).
// An HTML animation: presio plays it (hover a node for its details); other PDF viewers show the poster.
#slide[
  = Evolution

  // Tree of 13 Dec 2026, 22:55: 230 designs in 25 campaigns. Campaign names and hover details carry no dates.
  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/design_tree/index.html"),
    assets: (path("../figures/design_tree/Inter-Regular.ttf"), path("../figures/design_tree/Inter-SemiBold.ttf")),
    placeholder: image("../figures/design_tree/poster.jpg", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    duration: 5, // the tree finishes growing at about 4.5 s
    loop: false, // stop on the grown tree
    width: size.width,
    height: size.height,
  )))
]

#slide[

  = Infrastructure

  // Left: the dashboard (lineage graph, and one node's task scores and accept decision).
  // Right: the Telegram bot posting each child's plan and scores to the group.
  //
  // TODO: Move the following to olivers section:
  // a lighthearted note on how bad the
  // early (open) models were at this. Could move to the backup slides.
  #block(height: 1fr, width: 100%, grid(
    columns: (1fr, auto),
    column-gutter: 1em,
    align: center + horizon,
    // The two dashboard shots overlap diagonally, so each can be larger than half the height.
    block(height: 100%, width: 100%, {
      let shot(file) = image("../figures/infrastructure/" + file, width: 100%) // window captures bring their own frame
      place(top + left, box(width: 68%, shot("dashboard_lineage.png")))
      uncover("2-")[
        #place(top + right, dx: -0.5em, dy: 1em, box(width: 68%, shot("dashboard_decision.png")))
      ]
    }),
    uncover("3-")[
      #image("../figures/infrastructure/telegram_bot.png", height: 100%)
    ],
  ))
]
