// How the best hand came about: its lineage replayed as a rebuild. Included from 03_results.typ, right after the
// case-opening reel that reveals the hand (moved there from 03c on 14 Dec).
// OWNER: Patrik.
#import "../template/template.typ": *

#slide[
  = How our best hand evolved

  #speaker-notes(
    "This is how that hand came about: six steps from the ORCA replica, each rebuilds one finger. The old parts come off in red, the new ones dock. Little finger: an arm that sweeps under the object, 1.50 times ORCA. Middle finger: folded back over an arch, 1.88. Little finger again, a tighter arm: 1.85, kept because it was much better on one task. Then the ring finger three times: overhead hinges and a long jaw, 2.06; a pitch link with a steered trough, 2.32; and last, the tip unfolds with the steering, 2.42 times ORCA. That last step is the highest score of the campaign, but not a significant gain over the step before.",
  )

  // The best hand's lineage (campaign 20261211-2228-orca_replica_astra_6_3_n: seed 76e4 -> 0792 -> 915a -> 49b5 ->
  // 51bd -> 917d -> 92d9), replayed as a rebuild on one fixed mount: per step the old finger's parts turn red and come
  // off, the new ones dock, and the score vs ORCA appears below. A 15 s Blender movie of the seven CAD builds with an
  // HTML caption layer (figures/best_lineage/index.html, scripts/best_lineage_replay.py; see scripts/README.md).
  // 92d9 has the campaign's highest score but was not accepted over 917d (+0.08, p = 0.22).
  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/best_lineage/index.html"),
    name: "best_lineage.html", // the HTML figures are all index.html; presio needs distinct attachment names
    assets: (
      path("../figures/best_lineage/Inter-Regular.ttf"),
      path("../figures/best_lineage/Inter-SemiBold.ttf"),
      path("../figures/best_lineage/our_best_hand.mp4"),
    ),
    placeholder: image("../figures/best_lineage/poster.jpg", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    autoplay: true, // starts with the slide
    duration: 15, // six rebuilds (little, middle, little, ring, ring, ring tip), then the hand turns; holds the last frame
    loop: false,
    width: size.width,
    height: size.height,
  )))
]
