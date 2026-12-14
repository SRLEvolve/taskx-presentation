// Introduction: included from slides.typ, which applies the show rules.
// OWNER: Ben.
// Follows the hand sketch: task intro collage, our task (ORCA), POMDAR scenes.
#import "../template/template.typ": *

// A screenshot (a post, a paper page) as a card with a thin frame, placed on the slide.
#let card(file, width) = block(width: width, clip: true, radius: 0.25em, stroke: 0.6pt + luma(70), image(
  "../figures/intro/" + file,
  width: 100%,
))

// BenchCAD Vision2Code: CAD code from rendered views of a part, scored by voxel IoU, by release date.
// Two kinds of number on the same lines (decided 2026-12-13: we trust the benchmark authors' runs):
// - open circles: the BenchCAD paper's own runs, no tools (arXiv 2605.10865v1, 11 May 2026, Table 10, IoU column;
//   per model the better of its thinking / no-thinking rows). o3 left out: only 5.6% of its programs ran.
// - filled circles: vendor-reported, with a Python tool. OpenAI from its GPT-5.6 table (GPT-5.5, GPT-5.6 Sol) and
//   its GPT-6 Astra page; Anthropic from the Claude Opus 5.5 system card (fig 8.13.2.A), which re-measures the
//   older Claude models. OpenAI's own Astra table gives other Claude numbers (Opus 5 82.1, Fable 5.1 84.3: "3
//   modifications to the eval"); if asked, the gap between the two kinds is partly the tool, not only the model.
// Release dates: vendor launch posts (GPT-4o 13 May 2024, Sonnet 4.6 17 Feb, Gemini 3.1 Pro 19 Feb preview,
// GPT-5.3 Instant 3 Mar, Opus 4.7 16 Apr 2026); the rest as before (dates: system cards / launch posts).
// GPT-6.3 Astra (11 Dec 2026, openai.com/index/introducing-gpt-6-3-astra) has no BenchCAD score yet.
// Each point: (label, date, score in %, label side, tools?).
#let cad-models = (
  (
    name: [OpenAI],
    color: white,
    points: (
      ([GPT-4o], datetime(year: 2024, month: 5, day: 13), 18.8, top, false),
      ([GPT-5.3], datetime(year: 2026, month: 3, day: 3), 20.7, bottom, false),
      ([GPT-5.5], datetime(year: 2026, month: 4, day: 23), 55.8, right, true),
      ([GPT-5.6 Sol], datetime(year: 2026, month: 7, day: 9), 83.4, left, true),
      ([*GPT-6 Astra*], datetime(year: 2026, month: 9, day: 3), 95.9, top, true),
    ),
  ),
  (
    name: [Anthropic],
    color: rgb("#e8956b"),
    points: (
      ([Sonnet 4.6], datetime(year: 2026, month: 2, day: 17), 24.2, left, false),
      ([Opus 4.7], datetime(year: 2026, month: 4, day: 16), 27.4, bottom + right, false),
      ([Sonnet 5], datetime(year: 2026, month: 6, day: 30), 51.9, right, true),
      ([Opus 5], datetime(year: 2026, month: 7, day: 24), 89.9, top + left, true),
      ([Fable 5.1], datetime(year: 2026, month: 9, day: 1), 92.6, right + bottom, true),
      ([Opus 5.5], datetime(year: 2026, month: 9, day: 22), 96.2, right, true),
    ),
  ),
  (
    name: [Google],
    color: rgb("#5aa9e6"),
    points: (
      (
        [Gemini 3.1 Pro],
        datetime(year: 2026, month: 2, day: 19),
        27.9,
        top + left,
        false,
      ),
    ),
  ),
)

// x axis with a break: 2026 is to scale (days since 1 Jan 2026); GPT-4o (2024) sits left of the break.
#let cad-x(d) = if d.year() < 2026 { -70 } else { (d - datetime(year: 2026, month: 1, day: 1)).days() }

#let cad-scaling() = {
  import "@preview/lilaq:0.5.0" as lq
  show: lq.theme.moon
  set text(size: 0.5em)
  let months = ((2, [Feb]), (4, [Apr]), (6, [Jun]), (8, [Aug]), (10, [Oct]))
  lq.diagram(
    width: 100%,
    height: 100%,
    xlim: (-95, cad-x(datetime(year: 2026, month: 10, day: 31))),
    ylim: (0, 108),
    // Explicit tick labels: lilaq's own are set as math, in a serif font.
    xaxis: (
      subticks: none,
      mirror: false,
      ticks: ((-70, [2024]),) + months.map(((m, l)) => (cad-x(datetime(year: 2026, month: m, day: 1)), l)),
    ),
    yaxis: (subticks: none, mirror: false, ticks: range(0, 6).map(i => (i * 20, [#(i * 20)%]))),
    ylabel: [BenchCAD score @benchcad],
    legend: (position: top + left, fill: none, stroke: none),
    grid: none,
    // The axis break between 2024 and 2026.
    lq.place(-45, 0, align: center + horizon, text(size: 1.3em, fill: muted, "//")),
    ..cad-models
      .map(m => {
        let xs = m.points.map(p => cad-x(p.at(1)))
        let ys = m.points.map(p => p.at(2))
        (
          lq.plot(xs, ys, color: m.color, mark: none, stroke: 1.2pt + m.color, label: m.name),
          // Filled: with a Python tool (vendor-reported); open: no tools (the BenchCAD paper's runs).
          ..m.points.map(((label, d, y, side, tools)) => lq.place(cad-x(d), y, align: center + horizon, circle(
            radius: 2.6pt,
            fill: if tools { m.color } else { black },
            stroke: 1.2pt + m.color,
          ))),
          ..m.points.map(((label, d, y, side, tools)) => lq.place(cad-x(d), y, align: side.inv(), pad(0.65em, text(
            fill: m.color,
            label,
          )))),
        )
      })
      .flatten(),
  )
}

// LLMs got good at 3D/CAD work in 2026; Astra is the model behind our evolution loop.
// Five steps, as little text as possible (the professor's request): the hype (three posts pop in, oldest first),
// the trend (CAD scores rise with every release), then our question in one line under the chart. Posts captured from x.com on 2026-12-13.
// The SAGE Hand paper (Task2Hand) moved to "A better hand?" as related work.
#slide[
  #speaker-notes(
    "Over the last months, LLMs got very good at 3D. People build steam trains, turbofans, a pianist, all from a prompt. And it is not just hype: on BenchCAD, rebuild a part from pictures as CAD code, the scores went from about 20% to 96% this year. Open circles are the benchmark authors' own runs without tools, filled ones are vendor-reported with a Python tool. And two days ago GPT-6.3 Astra came out. But a CAD score only checks that a part looks right, not that it works.",
  )

  #block(height: 1fr, width: 100%, {
    // A feed of posts popping in one per click, oldest/least relevant at the back; each one's header and text
    // stay readable.
    place(top + left, dy: 0cm, card("tweet_openaidevs.png", 8.4cm))
    place(top + left, dy: 1.45cm, uncover("2-", card("tweet_krcha.png", 8.4cm)))
    place(top + left, dy: 4.2cm, uncover("3-", card("tweet_adam.png", 8.4cm)))

    // The trend: CAD scores by release date.
    place(right + horizon, dx: 0cm, dy: 0cm, block(width: 13.6cm, height: 9.4cm, {
      uncover("4-", cad-scaling())
    }))

    // // The question, on the last click, under the chart.
    // place(top + right, dx: 0cm, dy: 10.6cm, uncover("5-", block(width: 13.6cm, align(left, text(
    //   size: 0.82em,
    //   weight: "bold",
    // )[Can LLMs design better hands for dexterous control?]))))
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
      path("../figures/videos/orca_turntable_poster.jpg"),
      path("../figures/videos/b1f7_turntable.mp4"), // the blurred hand behind the "?", same turntable animation as ORCA
      path("../figures/videos/b1f7_turntable_poster.jpg"),
    ),
    placeholder: image("../figures/task_intro/poster.jpg", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    autoplay: true, // starts with the slide
    duration: 60, // ORCA turns once (12 s), moves left, arrow and "?" by ~14 s; then both keep turning
    loop: false,
    poster-at: 14.5, // the end layout: ORCA on the left, arrow, blurred hand
    width: size.width,
    height: size.height,
  )))

  // // Related work, moved here from the intro (2026-12-13): an LLM has designed a hand before.
  // #align(right, text(
  //   size: 0.45em,
  //   fill: muted,
  // )[An LLM agent has designed a hand before: its SAGE Hand beats LEAP Hand on
  //   a hexagonal prism, 45.6% vs 37.3% success @task2hand])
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
  placeholder: image("../figures/videos/" + name + "_poster.jpg"),
  controls: false,
  width: 100%,
  aspect-ratio: 16 / 9,
)

// A task label with a dot in its family's colour (the colours of task-signal above).
#let family-label(name, col) = [#box(baseline: -0.15em, circle(radius: 0.28em, fill: col)) #h(0.25em) #text(
    fill: col,
    weight: "bold",
    name,
  )]

// presio autoplays only one plain video per slide, so each slide's two clips are one side-by-side video
// (scripts/README.md, "Side-by-side video pairs"); the shorter clip holds its last frame.
#let pair(name) = grid.cell(colspan: 2, media(
  path("../figures/videos/" + name + ".mp4"),
  placeholder: image("../figures/videos/" + name + "_poster.jpg"),
  controls: false,
  width: 100%,
  aspect-ratio: 1988 / 540,
))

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
    family-label("H5 Pinch", rgb("#5aa9e6")), family-label("G2 Sphere", rgb("#f5b700")),
    pair("pomdar_pair"), // H5 Pinch | G2 Sphere, one video so both start together
  )
  #v(1fr)
]
