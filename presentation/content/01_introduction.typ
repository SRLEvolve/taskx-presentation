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

// A paper: a screenshot of its first page (title and authors, cropped from the arXiv PDF) with a
// dark tag below it carrying the one number we quote.
#let paper(file, note) = stack(
  block(
    width: 100%,
    clip: true,
    radius: (top: 0.2em),
    fill: white,
    stroke: 0.5pt + luma(70),
    image("../figures/intro/" + file, width: 100%),
  ),
  block(
    width: 100%,
    inset: (x: 0.6em, y: 0.45em),
    radius: (bottom: 0.2em),
    fill: luma(28),
    text(size: 0.5em, note),
  ),
)

// LLMs got good at 3D/CAD work in 2026; Astra is the model behind our evolution loop.
#slide[
  =

  #block(height: 1fr, width: 100%, {
    tilted(
      paper(
        "paper_task2hand.png",
        [An LLM agent designs a hand: its SAGE Hand beats LEAP Hand on a hexagonal prism
          (45.6% vs 37.3% success) @task2hand],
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
      paper(
        "paper_benchcad.png",
        [CAD code from rendered views (voxel IoU) @benchcad: \
          *GPT-6 Astra 95.9%* · Claude Fable 5.1 84.3% · GPT-5.6 Sol 83.3%],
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
  //TODO: replace the first hand with an a real ORCA hand not the replica.

  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/task_intro/index.html"),
    name: "task_intro.html", // the HTML figures are all index.html; presio needs distinct attachment names
    assets: (
      path("../figures/task_intro/Inter-Regular.ttf"),
      path("../figures/task_intro/Inter-SemiBold.ttf"),
      path("../figures/videos/orca_turntable.mp4"),
      path("../figures/videos/orca_turntable_poster.png"),
      path("../figures/videos/b1f7_turntable.mp4"), // the blurred hand behind the "?", same turntable animation as ORCA
      path("../figures/videos/b1f7_turntable_poster.png"),
    ),
    placeholder: image("../figures/task_intro/poster.png", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    autoplay: true, // starts with the slide
    duration: 60, // ORCA turns once (12 s), moves left, arrow and "?" by ~14 s; then both keep turning
    loop: false,
    poster-at: 14.5, // the end layout: ORCA on the left, arrow, blurred hand
    width: size.width,
    height: size.height,
  )))
]

#slide[
  #v(1fr)
  #align(center, text(size: 1.2em)[
    = Better at what?
  ])
  #v(1fr)
]

// Which POMDAR tasks can tell hands apart: per task, ORCA's score (x), the ranking signal (y: ICC over hands, i.e. how much
// of the score spread is the hand rather than the training seed), the family (colour, as in the paper's overview figure)
// and the twin GPU-h one design costs on it (dot area). Numbers and sources: figures/task_signal/data.json.
// Dot area in pt², proportional to the GPU-h (shared by the plot and its size key).
#let signal-area(gpu-h) = gpu-h * 420

// used: none colours every task by family; an array colours only those tasks and greys the rest.
// circled: tasks to ring (the two shown in the videos).
#let task-signal(used: none, circled: ()) = {
  import "@preview/lilaq:0.5.0" as lq
  let data = json("../figures/task_signal/data.json").tasks
  // The paper's family colours, lightened for the black slides.
  let families = (
    ("V", [Vertical], rgb("#8bc34a")),
    ("H", [Horizontal], rgb("#5aa9e6")),
    ("C", [Continuous], rgb("#ef5350")),
    ("G", [Grasping], rgb("#f5b700")),
  )
  // Label side per task (default: right of the dot); V1-V3 and H3 share one label at the origin.
  let left-of = ("G6", "G3", "G5", "C1", "H1")
  let below = ("H4",)
  let hidden = ("V1", "V2", "V3", "H3")
  let fitness = ("G2", "G4", "C4", "H5") // the tasks the evolution scores on
  let grey = white.transparentize(82%) // faded, see-through, so the coloured tasks stand out
  let shown(t) = used == none or t.task in used
  show: lq.theme.moon
  set text(size: 0.55em)
  // Explicit tick labels: lilaq's own are set as math, in a serif font.
  let axis = (subticks: none, mirror: false, ticks: range(6).map(i => (i * 0.2, [#calc.round(i * 0.2, digits: 1)])))
  lq.diagram(
    width: 100%,
    height: 100%,
    xlim: (-0.05, 1.08),
    ylim: (-0.1, 0.92),
    xaxis: axis,
    yaxis: axis,
    xlabel: [ORCA score (CPU task progress)],
    ylabel: [Ranking signal (ICC across hands)],
    legend: (position: top + right, fill: none, stroke: none),
    grid: none,
    // Greyed tasks first, so a coloured dot is never hidden under a grey one (V1-V3 sit on top of each other).
    ..if used != none {
      let rows = data.filter(t => not shown(t))
      (
        lq.scatter(
          rows.map(t => t.score),
          rows.map(t => t.icc),
          size: rows.map(t => signal-area(t.gpu_h)),
          color: grey,
          stroke: none,
        ),
      )
    },
    ..families
      .map(((fam, name, col)) => {
        let rows = data.filter(t => t.family == fam and shown(t))
        (
          lq.scatter(
            rows.map(t => t.score),
            rows.map(t => t.icc),
            size: rows.map(t => signal-area(t.gpu_h)),
            color: col.transparentize(15%),
            stroke: none,
          ),
          // Legend entry with a fixed dot size: one point outside the axes, clipped away.
          lq.scatter((-1,), (-1,), size: (90,), color: col, stroke: none, label: name),
        )
      })
      .flatten(),
    ..data
      .filter(t => t.task not in hidden)
      .map(t => {
        let fit = t.task in fitness
        let fill = if not shown(t) { grey } else if fit { white } else { muted }
        let label = text(fill: fill, weight: if fit { "bold" } else { "regular" }, t.task)
        let r = calc.sqrt(signal-area(t.gpu_h)) / 2 * 1pt + 0.35em // clear of the dot's edge
        if t.task in below {
          lq.place(t.score, t.icc, align: top, pad(top: r, label))
        } else if t.task in left-of {
          lq.place(t.score, t.icc, align: right, pad(right: r, label))
        } else {
          lq.place(t.score, t.icc, align: left, pad(left: r, label))
        }
      }),
    lq.place(0.0, 0.0, align: bottom + left, pad(bottom: 1.3em, text(fill: muted)[V1–V3, H3])),
    // A ring centred on the dot; dot and label stay where they are.
    ..data
      .filter(t => t.task in circled)
      .map(t => {
        let r = calc.sqrt(signal-area(t.gpu_h)) / 2 * 1pt + 0.18em
        lq.place(t.score, t.icc, align: center + horizon, circle(radius: r, fill: none, stroke: 1.2pt + white))
      }),
  )
}

// POMDAR part 1 of 3: what the benchmark is (then which tasks rank hands, then two task videos).
#slide[
  = POMDAR

  #text(size: 0.6em, fill: muted)[A benchmark of dexterity for anthropomorphic hands, Liconti et al. @liconti2026pomdar]

  // The paper's overview figure, recoloured for black slides by scripts/benchmark_overview_dark.py.
  #align(center + horizon, block(height: 1fr, image("../figures/pomdar/benchmark_overview_dark.svg", height: 100%)))
]

// POMDAR part 2 of 3.
#slide[
  = POMDAR

  #speaker-notes(
    "Each dot is one POMDAR task. Right: ORCA already scores well. Up: the score separates hands, not training seeds (ICC over 4-8 hands, CPU-scored). Dot area: twin GPU-h to evaluate one design (8 learners). Bold: the tasks the evolution scores on (G2, G4, C4, H5). Caveats: C1, H1 and H5 are carried by one outlying hand; H2's signal is sim-to-sim transfer, the twin cannot train it; V1-V3, H3 and H4 nobody learns.",
  )

  #grid(
    columns: (1fr, auto),
    column-gutter: 1.2em,
    // Reveal 2: only the tasks the evolution campaigns used (fitness or filter; evolve results/design_tree/tree.json).
    block(height: 1fr, width: 100%, {
      only(1, task-signal())
      let used = ("G2", "G4", "C4", "H5", "C1", "V2", "H1")
      only(2, task-signal(used: used))
      // Reveal 3: the two tasks of the videos on the next slide.
      only(3, task-signal(used: used, circled: ("H5", "G2")))
    }),
    align(bottom, pad(bottom: 2.2em, text(size: 0.5em, fill: muted, stack(
      spacing: 0.8em,
      [Training cost \ (GPU-h per design)],
      ..(1, 2, 3).map(h => grid(
        columns: (calc.sqrt(signal-area(3)) * 1pt, auto),
        column-gutter: 0.6em,
        align: (center + horizon, left + horizon),
        circle(radius: calc.sqrt(signal-area(h)) / 2 * 1pt, fill: muted.transparentize(40%)), [#h GPU-h],
      )),
    )))),
  )
]

// POMDAR part 3 of 3. Some of the example scenes: the ORCA baseline policies (scripts/policy_rollout.py).
// Credits POMDAR, the benchmark we score every hand on @liconti2026pomdar.
// TODO(Ben/Patrik): camera that pans around the hand during the rollout; the story: PPO with ORCA fails here.
#let rollout(name) = media(
  path("../figures/videos/" + name + ".mp4"),
  placeholder: image("../figures/videos/" + name + "_poster.png"),
  controls: false,
  width: 100%,
  aspect-ratio: 16 / 9,
)

// A task label with a dot in its family's colour (the colours of task-signal above).
#let family-label(name, col) = [#box(baseline: -0.15em, circle(radius: 0.28em, fill: col)) #h(0.25em) #text(fill: col, weight: "bold", name)]

#slide[
  = POMDAR

  #v(1fr)
  // TODO: emphasise here that what we optimise for is learnability: ORCA fails these tasks because a policy can't
  // learn them with this hand (why can't ORCA do it?), so the evolution maximises learnability.
  #grid(
    columns: (1fr, 1fr),
    column-gutter: 1.5em,
    row-gutter: 0.6em,
    // Task labels in their family's colour, as on the previous slide (H horizontal, G grasping).
    family-label("H5 Pinch", rgb("#5aa9e6")), [#uncover("2-")[#family-label("G2 Sphere", rgb("#f5b700"))]],
    rollout("h5_pinch_rollout"), only("2-")[#rollout("g2_sphere_rollout")],
  )
  #v(1fr)
]
