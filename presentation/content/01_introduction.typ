// Introduction: included from slides.typ, which applies the show rules.
// Follows the hand sketch: task intro collage, our task (ORCA), POMDAR scenes.
#import "../template/template.typ": *

// Loose collage: items placed and tilted on the slide.
#let tilted(body, dx, dy, width, angle) = place(
  top + left,
  dx: dx,
  dy: dy,
  rotate(angle, reflow: false, block(width: width, body)),
)

// A paper or news clipping: source line, headline, one key number.
#let clipping(source, headline, body) = block(
  width: 100%,
  inset: 0.7em,
  radius: 0.2em,
  fill: luma(28),
  stroke: 0.5pt + luma(70),
  {
    text(size: 0.45em, fill: muted, source)
    v(0.2em)
    text(size: 0.62em, weight: "bold", headline)
    v(0.25em)
    text(size: 0.52em, body)
  },
)

// LLMs got good at 3D/CAD work in 2026; Astra is the model behind our evolution loop.
#slide[
  =

  #block(height: 1fr, width: 100%, {
    tilted(
      clipping(
        [arXiv 2611.27967 · Nov 2026],
        [Task2Hand: an LLM agent designs a dexterous hand],
        [The agent writes the robot description, validators and training setup; its SAGE Hand beats
          LEAP Hand on a hexagonal-prism task (45.6% vs 37.3% success) @task2hand.],
      ),
      0%,
      0.2cm,
      40%,
      -3deg,
    )
    tilted(
      box(clip: true, radius: 0.2em, stroke: 0.5pt + luma(70), image(
        "../figures/intro/astra_screenshot.png",
        width: 100%,
      )),
      50%,
      0cm,
      46%,
      2deg,
    )
    tilted(
      clipping(
        [VoxelMatters · Sep 2026],
        [GPT-6 Astra turns photos into 3D models],
        [BenchCAD, CAD code from rendered views (voxel IoU) @benchcad: \
          *Astra 95.9%* · Claude Fable 5.1 84.3% · GPT-5.6 Sol 83.3%],
      ),
      18%,
      6.8cm,
      42%,
      -1.5deg,
    )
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
