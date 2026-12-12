// Which LLM drives the evolution. Included from slides.typ.
// OWNER: Oliver. Material: ../research/astra-hand-exploration/; the map's latents come from the Astra analysis on Brev
// (taskx-astra-analysis/idea2/campaign_map), projected by scripts/explore_map.py.
#import "../template/template.typ": *

// One HTML figure with two beats: best hand per model and its fitness, then the bars fall away and each model's
// proposals appear under its hand, the broken ones in red.
#slide[
  = Better models, better hands

  #speaker-notes("Same loop, same tasks, only the model changes. GLM 5.3 never finished a hand. Sol barely moved: its best is ORCA with one joint tilted 2 degrees, 1.11x. Astra 6 reached 1.43x, Astra 6.3 2.11x, and the pipeline is ready for the next model. Bars: best fitness divided by the campaign's own ORCA seed (campaigns 20261113-2027 Sol 6.1, 20261208-0926 Astra 6, 20261211-2228 Astra 6.3). Then: better models also break fewer hands. Physically valid share of proposals from an offline sample with the standard prompt (Sol 6.2 there): 80, 81, 96 percent.")

  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/model_staircase/index.html"),
    name: "model_staircase.html", // the HTML figures are all index.html; presio needs distinct attachment names
    assets: (
      path("../figures/model_staircase/Inter-Regular.ttf"),
      path("../figures/model_staircase/Inter-SemiBold.ttf"),
      path("../figures/model_staircase/hand_sol.png"),
      path("../figures/model_staircase/hand_astra6.png"),
      path("../figures/model_staircase/hand_astra63.png"),
    ),
    placeholder: image("../figures/model_staircase/poster.png", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    duration: 11, // beat 1 ends at 3.4 s, a 2 s pause, beat 2 ends at about 10.4 s
    loop: false,
    width: size.width,
    height: size.height,
  )))
]

// The VAE map: hands become dots, the random corpus fades in, each model draws its best line of descent; then the
// camera tilts, the map becomes the ORCA level, and every scored design rises to its fitness.
#slide[
  = Better models explore further

  #speaker-notes("A network describes every hand with 64 numbers (a tree VAE as in GLSO, Hu et al. 2022); we flatten those to a dot on the map. Similar hands land close, different hands far. Grey: random hands we generated. Sol stays on ORCA, Astra 6 walks inside the known region, Astra 6.3 leaves it in its first step. Tilt: height is fitness relative to ORCA. The further out, the better: over all scored designs, distance from ORCA and fitness correlate (Spearman 0.57). Caveat: the 6.3 campaign also asked for bold changes. The view: ORCA at the origin, axes = the two main directions the Astra campaigns moved in; 2-D distance from ORCA tracks the 64-D distance (Spearman 0.96).")

  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/explore_map/index.html"),
    name: "explore_map.html",
    assets: (
      path("../figures/explore_map/Inter-Regular.ttf"),
      path("../figures/explore_map/Inter-SemiBold.ttf"),
      path("../figures/explore_map/hand_orca.png"),
      path("../figures/explore_map/hand_astra6.png"),
      path("../figures/explore_map/hand_astra63.png"),
    ),
    placeholder: image("../figures/explore_map/poster.png", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    duration: 21, // 2-D build until 14 s, tilt and pins until about 20.4 s
    loop: false,
    width: size.width,
    height: size.height,
  )))
]
