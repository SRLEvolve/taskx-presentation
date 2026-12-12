// Which LLM drives the evolution. Included from slides.typ.
// OWNER: Oliver. Material: ../research/astra-hand-exploration/ (figs/slide1..4, fig6, hand_edits).
#import "../template/template.typ": *

#slide[
  = Better models, better hands

  // TODO(Oliver): one chart, score going up per model: open model (0, label "no valid designs"),
  // GPT-5.6 Sol, GPT-6.2 Astra, GPT-6.3 Astra (campaign 20261211-2228, best ~2.2x the seed).
  // Fine to pick the fairest score per model; say which one in a footnote.
  #placeholder(height: 1fr)[Best (or mean) fitness per model: open model → Sol → 6.2 Astra → 6.3 Astra]
]

#slide[
  = How Astra searches

  // TODO(Oliver): one or two of your figures, e.g. validity vs edit size, or the design space Astra
  // explored. Don't overload: one message per slide.
  #placeholder(height: 1fr)[Validity of proposals · edit sizes · explored design space]
]
