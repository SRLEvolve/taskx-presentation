// Task X presentation: cover, one file per subchapter in content/, references.
// Build: typst compile --font-path template/fonts slides.typ   (live: typst watch …)
#import "template/template.typ": *

#show: presentation

// Cover: "Evolve" over one lineage of evolved hands (fastiter campaign 20261116), CAD rendered in
// Blender with scripts/lineage_cover.py. Equal columns line up with the hands in the render.
#slide[
  #text(font: heading-font, size: 2.4em, weight: "bold")[Evolve] \
  #v(0.4em)
  #text(size: 0.7em)[
    Klaus Moeri
    Nelson Wierzbinski
    Benedict Armstrong
    Lorenzo Schenk
    Patrik Pesti
    Oliver Baumgartner
    Andreas Tauge
  ]
  #v(2em)
  #let w = 25cm
  #align(center, block(width: w, {
    // An arrow on each boundary between the render's four equal slots, at palm height.
    let img = image("figures/lineage/lineage_cover.png", width: w)
    context box(width: w, {
      img
      // The last hand in drifting fog: a looping video of the fourth slot (scripts/fog_cover.py), laid over it.
      place(top + left, dx: 3 * w / 4, media(
        path("figures/lineage/lineage_cover_fog.mp4"),
        placeholder: image("figures/lineage/lineage_cover_fog_poster.jpg", width: w / 4),
        controls: false,
        autoplay: true,
        loop: true,
        width: w / 4,
        height: measure(img).height,
      ))
      for i in range(1, 4) {
        place(top + left, dx: i * w / 4, dy: 0.6 * measure(img).height, move(dx: -0.5em, dy: -0.5em, text(
          size: 1.1em,
          fill: muted,
        )[→]))
      }
    })
    v(1em)
    // grid(
    //   columns: (1fr,) * 4,
    //   align: center,
    //   ..(
    //     ([Gen 0], [ORCA]),
    //     ([Gen 2], [little finger in]),
    //     ([Gen 3], [longer fingertip]),
    //     ([Gen 6], [no middle finger]),
    //   ).map(((gen, what)) => text(size: 0.55em)[#text(fill: muted)[#gen] #h(0.3em) #what]),
    // )
  }))
  #v(1em)
  #place(bottom + left, image("template/assets/srl_logo_white.svg", height: 1.6cm))
  #place(bottom + right, dy: -0.25cm, image("template/assets/eth_logo_white.png", height: 0.75cm))
]

#show: content-slides

#include "content/01_introduction.typ"
// One file per slide group and owner, so people can edit in parallel (owners in each file's header).
#include "content/02_evolve.typ" // Ben
#include "content/02b_engineering.typ" // Klaus, Ben
#include "content/03_results.typ" // Ben
#include "content/03b_model_comparison.typ" // Oliver
#include "content/03c_best_lineage.typ" // Ben
#include "content/03d_demo.typ" // Nelson, Andreas
#include "content/03e_other_approaches.typ" // Oliver: other ways to score a hand (BC, MPPI, world model, screen)
#include "content/04_conclusion.typ" // Ben, Klaus; limitations (04b) Patrik

#slide[
  = References

  #bibliography("main.bib", style: "ieee")
]

// TODO: rollouts of the craziest hands (content/03f_crazy_hands.typ) on interesting tasks
#include "content/05_appendix.typ" // backup slides (demo backup: Nelson, Andreas)
#include "content/05b_embedding_pipeline.typ" // Oliver: backup, hand -> tree -> encoder -> 64 numbers, training loss
#include "content/03f_crazy_hands.typ" // Lorenzo: the craziest hands, wall of all designs -> 3x3 grid
#include "content/02c_behavior_cloning.typ" // Patrik: behaviour cloning, backup slides after the appendix
