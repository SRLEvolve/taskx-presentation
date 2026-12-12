// Task X presentation: cover, one file per subchapter in content/, references.
// Build: typst compile --font-path template/fonts slides.typ   (live: typst watch …)
#import "template/template.typ": *

#show: presentation

#title-slide[
  #text(size: 1.3em, weight: "bold")[Task X: title]

  #text(size: 0.8em, fill: muted)[Robot Learning, ETH Zurich · Team #team-name]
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
