// Engineering: "it is not as simple as plugging in an LLM". Included from slides.typ.
// OWNER: Klaus (raised in the 2026-12-12 call: GPU acceleration, start poses, training methods);
//        speedup numbers and animation: Ben (from the dashboard).
// Keep this short in the talk (one or two slides); put the rest in backup slides after the references.
#import "../template/template.typ": *

#slide[
  = It's not just "add an LLM"

  // TODO(Klaus): what we changed in the pipeline and what each change bought us.
  // - CPU MuJoCo -> GPU twin (MJWarp), rewritten training setup
  // - start poses per task (needed for the hands to learn at all)
  // - faster training (behaviour cloning initial pose, shorter budgets, ...)
  // A graph or a one-line number per item is better than text.
  #placeholder(height: 1fr)[What we changed in the pipeline (GPU sim, start poses, training) and the gain of each]
]

#slide[
  = From hours to minutes per generation

  #speaker-notes("One hand design on one task (GPU twin, 8 learners, 4 on the filter task): median per phase over finished designs, mean over each campaign's tasks; queue wait not shown. CPU sim: ORCA trained on the CPU benchmark (1 learner, 1M samples), training time only, so per unit of training the speedup is even larger than 4.3x.")

  // Wall-clock of one design's evaluation job per task (dashboard phases), mean over tasks, per milestone.
  // Numbers and sources: figures/speedup/data.json, made by scripts/speedup_bars.py.
  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/speedup/index.html"),
    name: "speedup.html", // the HTML figures are all index.html; presio needs distinct attachment names
    assets: (path("../figures/speedup/Inter-Regular.ttf"), path("../figures/speedup/Inter-SemiBold.ttf")),
    placeholder: image("../figures/speedup/poster.png", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    duration: 4, // all bars grow together (ease-out), then the callout fades in; done by about 3.8 s
    loop: false, // hold the final frame
    width: size.width,
    height: size.height,
  )))
]
