// Conclusion: included from slides.typ, which applies the show rules.
// OWNER: Ben (conclusion), Klaus (outlook: the reusable pipeline), Patrik (limitations, own file).
#import "../template/template.typ": *

#section-slide[04][Conclusion]

#include "04b_limitations.typ"

#slide[
  = Conclusion

  // Story of the talk: when we started, the models could not do this; this week (GPT-6.3 Astra) it works.
  - When we started, LLMs could not design hands: no valid designs from open models, few from Sol
  - With GPT-6.3 Astra the loop finds hands ~2× better than ORCA on our tasks
  - TODO(Ben): one line on the physical hand
]

#slide[
  = Outlook

  // TODO(Klaus): sell the pipeline as a product: plug in a newer model and get better hands; nothing in
  // it is specific to the ORCA hand or POMDAR, so it works for other design/optimisation problems.
  - A finished pipeline: plug in the next model, get better designs
  - Not tied to ORCA or POMDAR: any text-specified design with a simulator score
  - Harder tasks, as better models become better teachers
]
