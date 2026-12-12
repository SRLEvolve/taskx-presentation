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

// ORCA rotating (scripts/hand_turntable.py), then it moves to the side and we ask what it turns into.
#let orca-video(..args) = media(
  path("../figures/videos/orca_turntable.mp4"),
  placeholder: image("../figures/videos/orca_turntable_poster.png"),
  controls: false,
  ..args,
)

#slide[
  = The task

  #only(1)[
    // Full height of the space under the title; presio needs a fixed 16:9 box.
    #block(height: 1fr, width: 100%, layout(size => align(
      center + horizon,
      orca-video(width: size.height * 16 / 9, height: size.height),
    )))
  ]
  #only(2)[
    #grid(
      columns: (1fr, auto, 1fr),
      column-gutter: 1.5em,
      align: center + horizon,
      orca-video(width: 100%, aspect-ratio: 16 / 9),
      text(size: 2em, fill: muted)[→],
      placeholder(text(size: 3em)[?], height: 7cm),
    )
  ]
]

// Some of the example scenes: the ORCA baseline policies (scripts/policy_rollout.py).
#let rollout(name) = media(
  path("../figures/videos/" + name + ".mp4"),
  placeholder: image("../figures/videos/" + name + "_poster.png"),
  controls: false,
  width: 100%,
  aspect-ratio: 16 / 9,
)

#slide[
  = POMDAR

  #grid(
    columns: (1fr, 1fr),
    column-gutter: 1.5em,
    row-gutter: 0.6em,
    [*H5 Pinch*], [*G2 Sphere*],
    rollout("h5_pinch_rollout"), rollout("g2_sphere_rollout"),
  )
]
