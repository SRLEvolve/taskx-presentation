// Task X presentation: cover, one file per subchapter in content/, references.
// Build: typst compile --font-path template/fonts slides.typ   (live: typst watch …)
#import "template/template.typ": *

#show: presentation

// Cover: "Evolve" over the teaser video.
#title-slide[
  #placeholder([teaser video], height: 7cm)
  #place(center + horizon, text(font: heading-font, size: 2.4em, weight: "bold")[Evolve])
]

#show: content-slides

#include "content/01_introduction.typ"
#include "content/02_method.typ"
#include "content/03_results.typ"
#include "content/04_conclusion.typ"

#slide[
  = References

  #bibliography("main.bib")
]
