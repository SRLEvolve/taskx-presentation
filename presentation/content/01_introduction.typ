// Introduction: included from slides.typ, which applies the show rules.
// Follows the hand sketch: task intro collage, our task (ORCA), POMDAR scenes.
#import "../template/template.typ": *

// Loose collage card: a placeholder box placed and tilted on the slide.
#let card(body, dx, dy, width, height, angle) = place(
  top + left,
  dx: dx,
  dy: dy,
  rotate(angle, reflow: false, block(width: width, placeholder(body, height: height))),
)

// LLMs improve quickly; examples of Astra for robotics.
#slide[
  = Introduction to the task

  #block(height: 1fr, width: 100%, {
    card([paper 1], 0%, 0cm, 42%, 4.5cm, -3deg)
    card([news], 52%, 1.2cm, 40%, 4cm, 2deg)
    card([quote], 22%, 6cm, 36%, 2.5cm, -1.5deg)
  })
]

// ORCA rotating, then it moves to the side and we ask what it turns into.
#slide[
  = So what is our task?

  #only(1)[
    #placeholder([ORCA 3D model, rotating], height: 1fr)
  ]
  #only(2)[
    #grid(
      columns: (1fr, auto, 1fr),
      column-gutter: 1.5em,
      align: center + horizon,
      placeholder([ORCA 3D model], height: 7cm),
      text(size: 2em, fill: muted)[→],
      placeholder(text(size: 3em)[?], height: 7cm),
    )
  ]
]

// Some of the example scenes.
#slide[
  = POMDAR

  #grid(
    columns: (1fr, 1fr),
    column-gutter: 1.5em,
    [*H5 Pinch* #placeholder([scene], height: 7cm)],
    [*second scene* #placeholder([scene], height: 7cm)],
  )
]
