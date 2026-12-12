// LLM as teacher: behaviour cloning. Included from slides.typ.
// OWNER: Patrik. Can move to the backup slides if the talk runs long (decided in the call: keep it for now).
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
