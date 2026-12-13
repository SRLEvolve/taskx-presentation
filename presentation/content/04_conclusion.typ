// Conclusion: included from slides.typ, which applies the show rules.
// OWNER: Ben (conclusion), Klaus (outlook: the reusable pipeline), Patrik (limitations, own file).
#import "../template/template.typ": *

#section-slide[04][Conclusion]

#include "04b_limitations.typ"

#slide[
  = Conclusion

  #speaker-notes(
    "When we started, LLMs could not design valid hands at all. With GPT-6.3 Astra and our automated pipeline, we evolved hands ~2× better than ORCA—and printed and built one (ea05, 1.58× ORCA) that we can teleoperate. Most importantly, we proved the pipeline itself works end-to-end.",
  )

  // Exact first frame (t=0: ORCA + OpenAI) of the Outlook animation, so clicking to the next slide
  // seamlessly starts the animation in place.
  #block(height: 1fr, width: 100%, image("../figures/outlook/first_frame.png", width: 100%, height: 100%, fit: "contain"))
]

#slide[
  = Outlook

  // Keep it short (2026-12-13 dry run): the pipeline is the product; any model, any robot, any task. Then wrap up.
  #speaker-notes(
    "Keep this short. Joke if it fits: this works for any embodiment, even the famous SRL fish (maybe it is already perfect). "
      + "Because the Evolver is model-agnostic—you can plug in OpenAI, Claude, or Gemini—and the loop only needs a text-specified design and a simulator score, the same pipeline transfers directly from ORCA to other robots like SURF-eDNA or ORBIT, and unlocks harder tasks as models improve.",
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
    autoplay: true,
    duration: 9,
    loop: true,
    width: size.width,
    height: size.height,
  )))
]
