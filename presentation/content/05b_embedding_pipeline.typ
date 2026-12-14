// Backup slides for "Hands as embeddings" (03b): how a hand becomes its 64 numbers, and how the encoder is trained.
// OWNER: Oliver. Real outputs of the v2 Tree VAE (run final_abde_v2_l64_g20/s0, 2.03 M training hands) for ORCA, z = mu:
// figures/embedding_pipeline/orca.json from taskx-astra-analysis/idea2/vae_v2/slide_pipeline_export.py (Brev). Tree and
// latent pictures from scripts/embedding_pipeline.py; the three training pictures are Blender renders of ORCA's CAD
// (scripts/embedding_blender.py, cover style). Loss weights are the run's: w_topo 10, w_type 10, w_cont 5, w_palm 2.5,
// beta 0.1, gamma 20 (train.py: recon + beta KL + gamma prop). Included from slides.typ after the appendix.
#import "../template/template.typ": *

#let c-tree = rgb("#5aa9e6")
#let c-palm = rgb("#8bc34a")
#let c-prop = rgb("#e8956b")
#let fig(name, h) = image("../figures/embedding_pipeline/" + name, height: h)
#let caption(body) = text(size: 0.55em, fill: muted, body)
#let arrow = text(size: 1.3em, fill: muted)[→]
#let dot(c, label) = box[#text(fill: c)[●] #label]

#slide[
  = From hand to embedding

  #speaker-notes("Backup: how a hand becomes 64 numbers.\n- Hand = kinematic tree (like URDF/MuJoCo): palm = root, each finger = chain of links.\n- Node = a link + the joint to its parent. Joint type: motor, fixed, coupled, spring.\n- Each node: 9 numbers (length, radius, mass, bend, joint axis, joint range). Finger base node: where it sits on the palm, which way it points. Palm: its shape (103 numbers).\n- Linear layer: each node -> vector of 256 numbers (not 64 yet).\n- Encoder = JT-VAE encoder (tree-GRU), as used in GLSO.\n- GRU = learned notepad update: new memory = mix of old memory and what it reads at this node; gates decide how much to keep. Not attention: it only sees its neighbour in the chain.\n- Pass 1, up: start at the fingertip with empty memory (zeros), walk to the base. Base memory = summary of the finger.\n- Palm: adds the summaries of all fingers + its own shape = summary of the whole hand.\n- Pass 2, down: start from the palm summary, walk back out to every fingertip. Now each link knows the rest of the hand.\n- Combine per node: [own vector, up memory, down memory] (3 x 256) -> linear layer + ReLU -> 256.\n- Whole hand: sum over all nodes, joined with the palm summary -> small layer with LayerNorm -> 64 numbers (mean; a spread is only used in training).\n- Sum = works for any number of fingers and links; empty slots are zero and add nothing.")

  #v(1fr)
  #align(center, grid(
    columns: 7,
    column-gutter: 0.6cm,
    row-gutter: 0.5cm,
    align: center + horizon,
    image("../figures/explore_map/hand_orca.webp", height: 5cm), arrow,
    fig("tree.png", 5cm), arrow,
    rect(width: 4.2cm, height: 3.2cm, radius: 0.25cm, stroke: 0.8pt + muted, align(center + horizon, {
      text(size: 0.8em, weight: "semibold")[JT-VAE encoder]
      linebreak()
      text(size: 0.55em, fill: muted)[(tree-GRU)]
      v(0.3em)
      caption[messages \ tips → palm → tips]
    })),
    arrow,
    fig("latent.png", 5cm),

    caption[the design], [], caption[as a tree], [], [], [], caption[64 numbers],
  ))
  #v(0.5fr)
  #align(center, caption[
    joint: #h(0.3em) #dot(rgb("#5aa9e6"))[motor] #h(0.6em) #dot(rgb("#5c5c5c"))[fixed] #h(0.6em)
    #dot(rgb("#b39ddb"))[coupled] #h(0.6em) #dot(rgb("#f48fb1"))[spring] #h(0.6em) #text(fill: muted)[■] digit base
    #v(0.2em)
    each link: length, radius, mass, bend, joint axis and range · each digit: where it sits on the palm · the palm: its shape
  ])
  #v(1fr)

  #place(bottom + right, dy: 0.2cm, caption[
    Encoder adapted from JT-VAE (Jin et al., ICML 2018) #cite(<jin2018jtvae>) via GLSO (Hu et al., CoRL 2022) #cite(<hu2022glso>)
  ])
]

#slide[
  = How the encoder is trained

  #speaker-notes("From the 64 numbers, a decoder has to rebuild the hand, and a small extra network has to predict its physical properties. One: the tree. How many links each finger has, how each joint is driven, and every link's numbers, such as its length. Two: the palm shape, as the distance to the palm surface at 100 points of a grid; the green points are inside the palm. Three: 36 properties we measure for every hand in simulation, for example where the fingertips are, the size of the palm, the mass, how far the thumb opens and how much space the fingers can reach. These are not needed to rebuild the hand. They are there to shape the 64 numbers: hands that behave alike physically end up close together, even if they are built differently. White is the input, yellow what comes back from the 64 numbers; for ORCA it comes back almost exactly. Trained on 2 million generated hands: each one is ORCA changed by a random sequence of edits, some like the edits Astra makes, some bolder, such as booms out of the palm, big bends, sideways hinges and different numbers of fingers and links. A hand is kept only if it passes the same design check as the evolver's proposals.\n\nIf asked which physical properties and why:\n- 36 numbers, computed in MuJoCo from the design alone (no task training), sampling the joints 1000 times to see where the fingertips can go.\n- Structure: number of fingers, links, motors; share of fixed joints.\n- Fingertips: where the thumb tip and the other tips are, how far they spread and reach.\n- Opposition: how well the thumb meets the other fingers, thumb-index distance, how wide the hand opens.\n- Mass and motion: mass of hand, palm, fingers; total joint range; reach volume of the hand and of the thumb.\n- Palm: width, height, thickness, volume.\n- Why: the decoder alone only teaches what the hand is built from. Two hands built differently can behave alike (same reach, same opposition). Predicting these properties pulls such hands together, so distance on the map means physically different, not just written differently. That is why distance from ORCA can relate to performance.\n- Short: 36 physical properties from simulation, like reach, thumb opposition, mass and palm size, predicted so that hands that behave alike end up close on the map.")

  #v(0.4em)
  #let panel(color, title, name, note) = align(center, {
    text(size: 0.75em, weight: "semibold", fill: color, title)
    v(0.1em)
    box(height: 5.6cm, align(horizon, fig(name, 5.6cm)))
    v(0.1em)
    caption(note)
  })
  #grid(
    columns: (1fr, 1fr, 1fr),
    column-gutter: 0.8cm,
    panel(c-tree, [Rebuild the tree], "tree_render.webp",
      [links per digit (×10) · joint type (×10) \ link numbers, e.g. length (×5)]),
    panel(c-palm, [Rebuild the palm shape], "sdf_render.webp",
      [distance to the palm at 5 × 5 × 4 points \ plus palm mass and volume (×2.5)]),
    panel(c-prop, [Predict physical properties], "props_render.webp",
      [36 measured, e.g. fingertip box, palm size, \ thumb tip, mass, reach (×20)]),
  )
  #v(1fr)
  #align(center, text(size: 0.85em)[
    loss #h(0.3em) = #h(0.3em)
    #text(fill: c-tree, weight: "semibold")[tree] #h(0.2em) + #h(0.2em)
    #text(fill: c-palm, weight: "semibold")[palm] #h(0.2em) + #h(0.2em)
    #text(fill: c-prop, weight: "semibold")[properties] #h(0.2em) + #h(0.2em)
    #text(fill: muted)[0.1 · KL]
  ])
  #v(0.2em)
  #align(center, text(size: 0.6em)[
    #text(fill: c-prop)[properties] → physically similar hands end up close in the 64 numbers
  ])
  #v(1fr)

  // Corpus: idea2/code_v2/gen.py, parts A (Astra-like walks), B (bolder walks), D (Astra-style structure), E (out-of-ORCA
  // moves); 2,258,337 accepted hands, 2,032,318 in the training split (vae_data/data_abde_v2/meta.json).
  #place(bottom + right, dy: 0.2cm, caption[
    trained on 2 M generated hands: #h(0.3em)
    hand = edit#sub[k] #text(size: 1.5em, baseline: -0.05em)[∘] … #text(size: 1.5em, baseline: -0.05em)[∘] edit#sub[1] (ORCA), #h(0.2em) random edits, kept only if the design check passes
  ])
]
