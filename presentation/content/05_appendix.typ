// Appendix: backup slides after the references. Included from slides.typ.
#import "../template/template.typ": *

#section-slide[A][Appendix]

// // OWNER: Nelson (+ Andreas). Shown only if the live demo (03d_demo.typ) fails.
// // TODO(Nelson): a video of the real hand doing the task.
// #slide[
//   = Demo (backup)

//   #placeholder(height: 1fr)[Video: physical hand on the task (To be recorded)]
// ]

// // OWNER: Ben. Moved here from the results (2026-12-13).
// #slide[
//   = How good can it get?

//   // TODO(Ben): fitness relative to ORCA (= 1.0) of the best hands per task (G2, G4, C4, H5),
//   // e.g. the 6.3 Astra campaign at ~2.2. Chart rather than table if it reads better.
//   #placeholder(height: 1fr)[
//     Best fitness per task vs ORCA \
//     Show of the specialist here if there is time
//   ]
// ]

// OWNER: Oliver. The agents started naming their hands, unprompted. Origin (8 Dec, campaign 20261208-0926, agent
// evolver-20261208-1828-g4s1c1-6f45, events lines 27-30): a pose-only proposal was refused ("patch must be a non-empty
// RFC 6902 operation list"), so the agent replaced the spec's name instead (orca_index_first_transfer). Coined names
// start with Astra 6.3 (campaign 20261211-2228-orca_replica_astra_6_3_n, agent evolver-20261211-2252-g1s1c3-0792,
// reasoning line 82 "Positioning the Sidewinder linkage", proposal line 86 name -> sidewinder). Hand pictures: cropped
// from that design's 3_eval/t0_static/renders/hand_sheet.png. Write-up: outputs/evolve-naming/ in the rwr workspace.
// TODO(Oliver): add more of the reasoning (the reasoning-summary lines around the naming). Pick them by hand: the raw
// reasoning is sometimes gibberish, so do not paste it unedited.
#slide[
  = The agents started naming their hands

  #speaker-notes(
    "Nobody asked for names. It started as a workaround: an agent wanted to submit a change that touched no part of the hand, the pipeline refused an empty change, so it replaced the hand's name instead. Names stayed boring, orca_xhand_ulnar_pair, until Astra 6.3. Its first creative agent wrote 'Positioning the Sidewinder linkage' and renamed its hand sidewinder. Every hand after that got a name like this.",
  )

  #grid(
    columns: (auto, 1fr),
    column-gutter: 1.2cm,
    align: horizon,
    grid(
      columns: 3,
      column-gutter: 0.3cm,
      align: center + horizon,
      image("../figures/naming/sidewinder_parent.png", height: 5cm),
      text(size: 1.4em, fill: muted)[→],
      image("../figures/naming/sidewinder.png", height: 5cm),

      text(size: 0.7em, fill: muted)[ORCA], [], text(size: 0.7em, weight: "bold")[Sidewinder],
    ),
    {
      text(size: 1.25em, weight: "bold")[Sidewinder · Keelshoe · Davit · Hayfork · Swingpocket]
      v(0.9em)
      text(size: 0.7em, fill: muted)[How it started]
      linebreak()
      [An empty change was refused, so the agent replaced the hand's name instead]
      v(0.6em)
      text(size: 0.7em, fill: muted)[Then Astra 6.3]
      linebreak()
      ["Positioning the Sidewinder linkage" → every hand got a name]
      v(0.6em)
      // Sources: reasoning header in campaign 20261212-1650-simplify_foldhelm_84b1, agent evolver-20261212-1929-g1.2s1-7992,
      // events line 97 (2026-12-12 19:41 UTC). Judge in 20261211-2228-orca_replica_astra_6_3_n, events.jsonl seq 449
      // (judge_finished, gen 3, 2026-12-12 12:23 UTC).
      text(size: 0.7em, fill: muted)[Then the names became words]
      linebreak()
      text(size: 0.85em)["Planning sidewinder elbow stiffening"]
      linebreak()
      text(size: 0.85em)["Scoopwing qualified only as a stick specialist"]
    },
  )
]
