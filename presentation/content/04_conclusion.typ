// Conclusion: included from slides.typ, which applies the show rules.
// OWNER: Ben (conclusion), Klaus (outlook: the reusable pipeline), Patrik (limitations, own file).
#import "../template/template.typ": *

#section-slide[05][Conclusion]

#include "04b_limitations.typ"

#slide[
  = Conclusion

  #text(fill: red)[WIP]

  // Story of the talk: when we started, the models could not do this; this week (GPT-6.3 Astra) it works.
  - When we started, LLMs could not design hands: no valid designs from open models, few from Sol

  - With GPT-6.3 Astra the loop finds hands ~2× better than ORCA on our tasks

  - We printed and built one of them (ea05, 1.58× ORCA) that we can still teleoperate
]

#slide[
  = Outlook

  // Keep it short (2026-12-13 dry run): the pipeline is the product; any model, any robot, any task. Then wrap up.
  #speaker-notes(
    "Keep this short. Joke if it fits: this works for any embodiment, even the famous SRL fish (maybe it is already perfect). "
      + "We proved the pipeline works end-to-end and it is still running right now on Brev. Because the Evolver is model-agnostic—you can plug in OpenAI, Claude, or Gemini—and the loop only needs a text-specified design and a simulator score, the same pipeline transfers directly from ORCA to other robots like SURF-eDNA or ORBIT, and unlocks harder tasks as models improve.",
  )

  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/outlook/index.html"),
    name: "outlook.html",
    assets: (
      path("../figures/outlook/Inter-Regular.ttf"),
      path("../figures/outlook/Inter-SemiBold.ttf"),
      path("../figures/outlook/orca.png"),
      path("../figures/outlook/surf_edna.jpg"),
      path("../figures/outlook/orbit.jpg"),
    ),
    placeholder: image("../figures/outlook/poster.png", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    duration: 9,
    loop: true,
    width: size.width,
    height: size.height,
  )))
]
