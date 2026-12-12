// Introduction: included from slides.typ, which applies the show rules.
// OWNER: Ben.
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

// ORCA turns once filling the slide, then moves to the side and we ask what it turns into: one HTML
// animation (figures/task_intro/index.html) around the turntable video from scripts/hand_turntable.py.
#slide[
  = A better hand?

  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/task_intro/index.html"),
    name: "task_intro.html", // the HTML figures are all index.html; presio needs distinct attachment names
    assets: (
      path("../figures/task_intro/Inter-Regular.ttf"),
      path("../figures/task_intro/Inter-SemiBold.ttf"),
      path("../figures/videos/orca_turntable.mp4"),
      path("../figures/videos/orca_turntable_poster.png"),
      path("../figures/design/b1f7_render.png"), // the blurred hand behind the "?"
    ),
    placeholder: image("../figures/task_intro/poster.png", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    poster-at: 14.5, // the end layout: ORCA on the left, arrow, blurred hand
    width: size.width,
    height: size.height,
  )))
]

// Some of the example scenes: the ORCA baseline policies (scripts/policy_rollout.py).
// TODO(Ben): credit Dennis and POMDAR (his benchmark of tasks for comparing hands; we score on it).
// Ask him how to cite it (RA-L submission, under review) and add it to main.bib.
// TODO(Ben/Patrik): camera that pans around the hand during the rollout; the story: PPO with ORCA fails here.
#let rollout(name) = media(
  path("../figures/videos/" + name + ".mp4"),
  placeholder: image("../figures/videos/" + name + "_poster.png"),
  controls: false,
  width: 100%,
  aspect-ratio: 16 / 9,
)

#slide[
  = POMDAR

  #text(size: 0.6em, fill: muted)[Benchmark of manipulation tasks for comparing hands, by Dennis (TODO: citation)]

  #grid(
    columns: (1fr, 1fr),
    column-gutter: 1.5em,
    row-gutter: 0.6em,
    [*H5 Pinch*], [*G2 Sphere*],
    rollout("h5_pinch_rollout"), rollout("g2_sphere_rollout"),
  )
]
