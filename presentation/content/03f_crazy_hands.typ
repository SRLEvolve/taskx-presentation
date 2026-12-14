// The craziest hands: every design as a wall, then nine unusual ones as a 3x3 grid. Included from slides.typ
// (appendix, after the demo backup).
// OWNER: Lorenzo.
#import "../template/template.typ": *

// HTML animation (figures/crazy_hands/index.html, made by scripts/crazy_hands.py): the wall is the hands of "The
// hands" slide plus six more; after 3 s the rest fade and the nine move out, each with a name, what it is and its
// fitness relative to ORCA. Four of them (key chuck, feed drum, ball applicator, fruit-picker fork) come from the
// creative angle of campaign 20261209-1338-open_ideas_v1_fix_copy_c (GPT-6.2 Astra), whose ORCA replica seed scores
// 1.50x on this scale. Triad's concept was prompted by us and then evolved in its own campaign (evolve branch lorenzo/triad). Its
// 1.45x is from that campaign's runs (3 learners, ORCA from the benchmark start pose): sphere, small cylinder, spinner
// and pinch; it scores 0 on pinch and 0.75 on scissors (ORCA 1.00), below the evolution's 0.8 filter.
#slide[
  = The craziest hands

  #speaker-notes(
    "Not every idea is a small edit. When we ask an evolver for a bold idea first, we get mechanisms: a key chuck in the palm, a powered drum as a fingertip, a pusher that ejects the sphere, a fork around the sphere's post. Most are not kept: a child must beat its parent, and these four started from an ORCA copy that already scores 1.5 times ORCA in that campaign, so none of them is an improvement. The fork failed in training. Triad is the odd one out: we prompted the three-digit concept, then evolved it. On sphere, small cylinder, spinner and pinch together it scores 1.45 times ORCA, mostly from the spinner (3.4 times); it does not solve pinch and is behind ORCA on scissors. Its runs are from its own campaign with 3 learners, so the number is less certain than the others.",
  )
  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/crazy_hands/index.html"),
    name: "crazy_hands.html", // the HTML figures are all index.html; presio needs distinct attachment names
    assets: (path("../figures/crazy_hands/Inter-Regular.ttf"), path("../figures/crazy_hands/Inter-SemiBold.ttf")),
    placeholder: image("../figures/crazy_hands/poster.jpg", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    duration: 7, // wall by ~2 s, the nine move out from 3.5 s, captions by ~6 s
    loop: false, // hold the final frame
    width: size.width,
    height: size.height,
  )))
]
