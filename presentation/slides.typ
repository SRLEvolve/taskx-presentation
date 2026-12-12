// Task X presentation: cover, one file per subchapter in content/, references.
// Build: typst compile --font-path template/fonts slides.typ   (live: typst watch …)
#import "template/template.typ": *

#show: presentation

// Cover: "Evolve" over one lineage of evolved hands (fastiter campaign 20261116), CAD rendered in
// Blender with scripts/lineage_cover.py. Equal columns line up with the hands in the render.
#title-slide[
  #text(font: heading-font, size: 2.4em, weight: "bold")[Evolve]
  #v(0.2em)
  #align(center, block(width: 21cm, {
    image("figures/lineage/lineage_cover.png", width: 100%)
    v(-0.5em)
    grid(
      columns: (1fr,) * 4,
      align: center,
      ..(
        ([Gen 0], [ORCA]),
        ([Gen 2], [little finger turned in]),
        ([Gen 3], [longer little fingertip]),
        ([Gen 6], [middle finger removed]),
      ).map(((gen, what)) => text(size: 0.55em)[#text(fill: muted)[#gen] #h(0.3em) #what]),
    )
  }))
  #v(1.2cm)
  // Todo add ETH logo too
]

#show: content-slides

#include "content/01_introduction.typ"
#include "content/02_evolve.typ"
#include "content/03_results.typ"
#include "content/04_conclusion.typ"

#slide[
  = References

  #bibliography("main.bib")
]
