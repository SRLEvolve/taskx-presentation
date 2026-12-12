// LLM as teacher: behaviour cloning. Included from slides.typ, after the demo, as section 04 "What's next".
// OWNER: Patrik. Can move to the backup slides if the talk runs long (decided in the call: keep it for now).
// Three slides: (1) the pinch task with PPO and with a controller Astra wrote; its first line also states the
// limitation, so 04b_limitations.typ holds no slide; (2) how such a controller becomes a score for the hand
// (drawing: figures/behavior_cloning/pipeline.typ); (3) the evolution tree run with it: 16 to 12 motors, "when
// scores tie, keep the simpler hand". An animation of that path exists but is NOT in the deck:
// content/02d_bc_lineage_NOT_IN_DECK.typ.
// Numbers: the behaviour-cloning trees of 12 Dec (20261212-0152-tree_e54d, 20261212-0151-tree_replica; taskkit and
// taskkit_evolve in SRLEvolve/pomdar_gpu, branch patrik/taskkit-evolve), figures/videos/*.json and
// figures/speedup/data.json (PPO training time). Figure sources: scripts/README.md, "Behaviour-cloning slides".
#import "../template/template.typ": *
#import "../figures/behavior_cloning/pipeline.typ": pipeline

// Opens its own section after the results and the demo: what we tried beyond PPO.
#section-slide[04][What's next]

#let blue = rgb("#3d9bff")
#let green = rgb("#2fd14a")
#let red = rgb("#ff5555")

// PPO against a controller written by the LLM, on the same hand and task. Both clips are one file
// (figures/behavior_cloning/pinch_ppo_vs_astra.mp4: the POMDAR slide's h5_pinch_rollout.mp4 left,
// h5_pinch_teacher.mp4 right, the shorter one held on its last frame), so they start together; the gap between
// them in the file equals the column gutter below, and the empty top of both clips is cropped. Poster: 0.4 s
// before the end, so a plain PDF viewer shows the outcome.
#let gutter = 1.5em
// Column heading in one run of text: "PPO: 45 min of training on a GPU". The time is the number to remember.
#let head(name, time, what) = [
  #text(size: 1.15em, weight: "bold")[#name:] #h(0.2em)
  #text(size: 1.3em, weight: "bold", time) #h(0.15em)
  #text(size: 0.8em, fill: muted, what)
]
#let outcome(colour, body) = text(fill: colour, weight: "semibold", body)

#slide[
  = Adapting the evolve pipeline for future use

  #text(fill: red, size: 0.6em)[WIP: remove some text in these sections still]

  #speaker-notes(
    "Same hand (stock ORCA), same task (H5 Pinch: pull the rod through between thumb and index). Left: PPO, best of 8 learners after 2.4 million steps each, peak progress 0.33; training such a job takes about 45 minutes on one GPU (median train phase of the pinch jobs, 41 to 52 minutes, figures/speedup/data.json). Right: a scripted controller that GPT-6.3 Astra wrote in under 5 minutes; the rod travels the full 0.2 m in about 17 s. So instead of training a policy for every hand we can ask the model to write one.",
  )

  // This line also stands in for a limitations slide (04b_limitations.typ holds no slide).
  #text(size: 1em)[
    The bottlenecks are the training method and the variety of tasks. \
    One can be removed #text(fill: muted)[→] an LLM can also write the controller.
  ]
  #v(0.5em)
  #grid(
    columns: (1fr, 1fr),
    column-gutter: gutter,
    row-gutter: 0.5em,
    head([PPO], [45 min], [of training on a GPU]),
    head([Astra], [5 min], [to write the controller]),
    grid.cell(colspan: 2, media(
      path("../figures/behavior_cloning/pinch_ppo_vs_astra.mp4"),
      placeholder: image("../figures/behavior_cloning/pinch_ppo_vs_astra_poster.png"),
      controls: false,
      loop: false,
      width: 100%,
      aspect-ratio: 1988 / 480,
    )),
    outcome(red)[stalls], outcome(green)[finishes],
  )

  #v(1fr)
  #align(center, text(size: 0.8em, fill: muted)[Same hand (ORCA), same task (H5 Pinch)])
]

// How a controller becomes a score: figures/behavior_cloning/pipeline.typ (drawn by GPT-6.3 Astra).
#slide[
  = Behaviour cloning like in Task 2

  #speaker-notes(
    "For each hand and task, Astra gets a fresh session, a toolkit and up to 20 minutes. It cannot see earlier controllers. If the controller solves the task on the starting poses, it becomes our teacher; nobody designs a reward. We record its runs in the stock CPU simulator and train three small neural policies to imitate it: 1 to 2 minutes for sphere, cylinder and pinch, about 14 for scissors, on CPU only. We test them on ordinary starts and with disturbances: a finger joint is knocked away, or a finger is switched off for the rest of the run. The hand's score for the task is the median of the three. For Pinch we score the teacher directly, because the students struggled to copy its recovery. Fitness: each task score divided by its ORCA reference, averaged over the four tasks."
      + " Sources: campaign/taskkit/README.md and campaign/taskkit_evolve/README.md in pomdar_gpu; training times are the median students phase over the 22 runs per task of 12 Dec.",
  )

  #block(width: 100%, height: 1fr, pipeline)
]

// The tree run with this pipeline, drawn in Typst: fitness of the accepted line on top (ORCA = 1), below it the
// motors each hand still has. Data: the accepted line of the tree (motors, fitness, the change that led there).
#let line-steps = (
  (16, 1.017, [start]),
  (15, 1.039, [removed: \ ring curl motor]),
  (14, 1.053, [removed: \ little curl motor]),
  (13, 1.055, [removed: \ ring side motor]),
  (12, 1.065, [removed: \ middle knuckle motor]),
)

// 16 squares, the first `n` filled: the motors a hand still has.
#let motors(n) = grid(
  columns: (0.55cm,) * 4,
  rows: (0.55cm,) * 4,
  gutter: 0.14cm,
  ..range(16).map(i => rect(
    width: 100%,
    height: 100%,
    radius: 1.5pt,
    fill: if i < n { white } else { none },
    stroke: if i < n { none } else { 0.7pt + luma(90) },
  )),
)

#slide[
  = Evolution: similar scores, four motors fewer

  #speaker-notes(
    "One tree run with this pipeline, started from a 16-motor ORCA variant. Five rounds, ten children. The accepted line couples or fixes one joint per step: 16, 15, 14, 13, 12 motors, all five fingers kept, while fitness stays level (1.02 to 1.07, ORCA = 1). The rule behind it: a child replaces its parent if it is better by 0.02, or if it is not worse and simpler. Each removed motor's joint is then driven together with a neighbouring joint or fixed. Taking a whole finger away was tried twice (once the little finger, once the ring finger). Against their parents these hands scored 8% and 12% lower on the mean of the two grasping tasks (sphere and cylinder); the loss is on the cylinder (minus 23% and minus 20%), the sphere changed by plus 7% and minus 6%. Neither continued the line. Caveat if asked: scoring the same hand again with newly written controllers moves its fitness by 0.1 to 0.3, more than these steps, so read this as not worse, not as better.",
  )

  #block(width: 100%, height: 1fr, layout(size => {
    let n = line-steps.len()
    let col = size.width / n
    let x(i) = col * (i + 0.5)
    // Fitness band: 0.8 at the bottom, 1.2 at the top.
    let band = 3.0cm
    let y(f) = band * (1.2 - f) / 0.4
    // ORCA = 1 reference
    place(top + left, dy: y(1.0), line(
      length: size.width,
      stroke: (paint: luma(90), dash: "dashed", thickness: 0.7pt),
    ))
    place(top + left, dy: y(1.0) + 0.15cm, text(size: 0.65em, fill: muted)[ORCA = 1.0])
    for i in range(n - 1) {
      place(top + left, line(
        start: (x(i), y(line-steps.at(i).at(1))),
        end: (x(i + 1), y(line-steps.at(i + 1).at(1))),
        stroke: 1.5pt + blue,
      ))
    }
    for (i, (m, f, what)) in line-steps.enumerate() {
      place(top + left, dx: x(i) - 0.14cm, dy: y(f) - 0.14cm, circle(radius: 0.14cm, fill: blue))
      place(top + left, dx: x(i) - 1.5cm, dy: y(f) - 0.95cm, box(width: 3cm, align(center, text(
        size: 0.85em,
        fill: blue,
        weight: "semibold",
        str(calc.round(f, digits: 2)),
      ))))
      // motors
      let top-m = band + 0.5cm
      place(top + left, dx: x(i) - 1.31cm, dy: top-m, motors(m))
      place(top + left, dx: x(i) - 2.5cm, dy: top-m + 3.0cm, box(width: 5cm, align(center, stack(
        spacing: 0.55em,
        text(size: 1.2em, weight: "bold")[#m #text(size: 0.6em, weight: "regular")[motors]],
        text(size: 0.75em, fill: luma(190), what),
      ))))
      if i > 0 {
        place(top + left, dx: x(i) - col / 2 - 0.3cm, dy: top-m + 1.0cm, text(fill: muted)[→])
      }
    }
    place(top + left, dy: -0.25cm, text(size: 0.65em, fill: muted)[fitness])
  }))

  #align(center)[
    #text(fill: green, weight: "semibold")[Extra rule: When scores tie, keep the simpler hand.] \
    #v(-0.3em)
    #text(size: 0.85em, fill: luma(190))[Four-finger hands scored about 10% lower on grasping tasks → dropped.]
  ]
  #v(0.2em)
]
