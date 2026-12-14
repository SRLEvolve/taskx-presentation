// Which LLM drives the evolution. Included from slides.typ.
// OWNER: Oliver. Material: ../research/astra-hand-exploration/; the map's latents come from the Astra analysis on Brev
// (taskx-astra-analysis/idea2/campaign_map), laid out by scripts/explore_map.py.
#import "../template/template.typ": *

// Two slides, one beat each: best hand per model and its fitness; on the next click the bars fall away and each
// model's proposals appear under its hand, the broken ones turn into red X marks. failures.html starts on index.html's last frame.
#let staircase(page, name, poster, duration) = block(height: 1fr, width: 100%, layout(size => media(
  path("../figures/model_staircase/" + page),
  name: name, // the HTML figures are all index.html; presio needs distinct attachment names
  assets: (
    path("../figures/model_staircase/staircase.css"),
    path("../figures/model_staircase/staircase.js"),
    path("../figures/model_staircase/Inter-Regular.ttf"),
    path("../figures/model_staircase/Inter-SemiBold.ttf"),
    path("../figures/model_staircase/hand_sol.webp"),
    path("../figures/model_staircase/hand_astra6.webp"),
    path("../figures/model_staircase/hand_astra63.webp"),
  ),
  placeholder: image("../figures/model_staircase/" + poster, width: 100%, height: 100%, fit: "contain"),
  controls: false,
  duration: duration,
  loop: false,
  width: size.width,
  height: size.height,
)))

#slide[
  = Better models, better hands

  // TODO: Astra 6.3 shows 2.22x (3af4) for now; update it (figures/model_staircase/staircase.js) once all runs are in.
  #speaker-notes("Same loop, same tasks, only the model changes. GLM 5.3 never finished a hand. Sol barely moved: its best is ORCA with one joint tilted 2 degrees, 1.25x ORCA (its ORCA copy alone scores 1.13x). Astra 6 reached 1.89x, Astra 6.3 2.22x, and the pipeline is ready for the next model. Bars: best fitness vs ORCA, the dashboard number (Sol a1e2 in 20261113-2027, Astra 6 2214 in 20261208-0926, Astra 6.3 3af4 in 20261211-2228).")

  #staircase("index.html", "model_staircase.html", "poster.jpg", 4) // bars grow until 3.4 s
]

#slide[
  = Better models, better hands

  #speaker-notes("Better models also break fewer hands. Physically valid share of proposals from an offline sample with the standard prompt (Sol 6.2 there): 80, 81, 96 percent.")

  #staircase("failures.html", "model_staircase_failures.html", "poster_failures.jpg", 5) // bars fall, grids, percentages until 4.4 s
]

// The VAE map, two slides on one map (figures/explore_map/map.js). embed.html: ORCA becomes its embedding and a dot, the
// random corpus fades in, ORCA and three corpus hands appear with their embeddings; the last frame holds.
// index.html starts on that frame: each model draws its best line of descent, then the camera tilts, the map becomes
// the ORCA level, and every scored design rises to its fitness.
#let explore-map(page, name, poster, duration) = block(height: 1fr, width: 100%, layout(size => media(
  path("../figures/explore_map/" + page),
  name: name, // the HTML figures are all index.html; presio needs distinct attachment names
  assets: (
    path("../figures/explore_map/map.js"),
    path("../figures/explore_map/data.js"),
    path("../figures/explore_map/Inter-Regular.ttf"),
    path("../figures/explore_map/Inter-SemiBold.ttf"),
    path("../figures/explore_map/hand_orca.webp"),
    path("../figures/explore_map/hand_252893.webp"),
    path("../figures/explore_map/hand_37147.webp"),
    path("../figures/explore_map/hand_299394.webp"),
  ),
  placeholder: image("../figures/explore_map/" + poster, width: 100%, height: 100%, fit: "contain"),
  controls: false,
  duration: duration,
  loop: false,
  width: size.width,
  height: size.height,
)))

#slide[
  = Hands as embeddings

  #speaker-notes("Better models make better hands. But where do they look? To see that, we represent every hand as an embedding. An encoder turns the hand into a vector of 64 numbers. It is the encoder half of an autoencoder over the hand's joint tree, adapted from GLSO. Similar hands get similar vectors, so they land close together. Each grey dot is a hand the encoder was trained on: ORCA changed at random, 20 thousand of the 2 million, with the dense middle thinned so the outskirts show. The three hands we show were held out. Little finger splayed: right next to ORCA, and its numbers barely change. No thumb: further out. Three fingers: far away, very different numbers. If asked: distance to ORCA is exact, the direction is a projection.")

  #cite(<hu2022glso>, form: none) // the figure's footnote names GLSO; this puts it in the references
  // Starts on the next click: step 1 is empty (the animation's first frame is black too), step 2 brings in the
  // animation, which plays at once.
  #only(1, block(height: 1fr, width: 100%))
  #only("2-", explore-map("embed.html", "explore_map_embed.html", "poster_embed.jpg", 13)) // hands in by 12.8 s, then hold
]

#slide[
  = Better models explore further

  #speaker-notes("Now the models, on the same map. Each line is a model's best lineage, one step per edit. Sol stays at ORCA. Astra 6 stays inside the cloud. Astra 6.3 jumps to the edge in its first edit and keeps going. Tilt: height is performance. The further out, the better the hand. Caveat: the 6.3 run also asked for bold changes. If asked: distance vs performance, Spearman 0.66 over 51 designs.")

  #explore-map("index.html", "explore_map.html", "poster.jpg", 14) // walks until 7 s, tilt, pins until about 13.6 s
]
