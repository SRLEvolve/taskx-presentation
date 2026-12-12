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

  // TODO(Ben): animated bar/line of wall-clock time per generation across the campaigns
  // (first evolution run: several hours; now ~22-30 min). Numbers from the dashboard.
  // As an HTML animation in figures/speedup/index.html, like figures/evolve_loop.
  #placeholder(height: 1fr)[Time per generation, first campaign → now (animation)]
]
