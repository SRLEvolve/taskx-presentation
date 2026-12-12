// LLM as teacher: behaviour cloning. Included from slides.typ.
// OWNER: Patrik. Can move to the backup slides if the talk runs long (decided in the call: keep it for now).
//
// HINT (Patrik), to get going:
// - Build: `typst watch --font-path template/fonts slides.typ` in presentation/ (Typst 0.15), or let your
//   Claude do it. Only edit this file and 04b_limitations.typ, then the merge stays trivial.
// - Figures: put images in figures/behavior_cloning/; an animation as figures/behavior_cloning/index.html,
//   embedded with media(...) like the Evolution loop slide in 02_evolve.typ (give it a unique `name:`).
// - Your BC trees: the radial-tree generator scripts/design_tree_radial.py takes evolve's tree.json, so it
//   can draw your BC campaigns in the same style as the Evolution slide.
// - The task videos on the POMDAR slide (G2 sphere, H5 pinch) need a camera that pans around the hand.
//   You offered to render them on your GPU: the exports are in figures/videos/blender_export/, and
//   `blender_hand_video.py render ... --orbit 60` does the pan (see scripts/README.md, "Re-render the
//   task videos"). Overwrite figures/videos/{g2_sphere,h5_pinch}_rollout.mp4 and their _poster.png.
#import "../template/template.typ": *

#slide[
  = The LLM as teacher

  // TODO(Patrik): how Astra writes the teacher / demonstrations and how we clone them into a policy.
  #placeholder(height: 1fr)[Behaviour cloning pipeline: LLM teacher → demonstrations → policy]
]

#slide[
  = Results with behaviour cloning

  // TODO(Patrik): the trees you ran with BC. Problem: an Astra teacher solves the tasks so well that
  // hands are hard to tell apart; fix: when scores tie, accept the simpler hand (fewer actuators).
  #placeholder(height: 1fr)[BC evolution trees · tie → prefer the simpler hand]
]
