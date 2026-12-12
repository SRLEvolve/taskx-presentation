// Method: included from slides.typ, which applies the show rules.
#import "../template/template.typ": *

#section-slide[02][Evolution]

// Every hand design we tried, as a radial tree that grows out from ORCA (scripts/design_tree_radial.py).
// An HTML animation: presio plays it (hover a node for its details); other PDF viewers show the poster.
#slide[
  = Evolution

  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/design_tree/index.html"),
    assets: (path("../figures/design_tree/Inter-Regular.ttf"), path("../figures/design_tree/Inter-SemiBold.ttf")),
    placeholder: image("../figures/design_tree/poster.png", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    duration: 5, // the tree finishes growing at about 4.5 s
    loop: false, // stop on the grown tree
    width: size.width,
    height: size.height,
  )))
]

#slide[
  = What is a "Design"?

  // Show two columns. 1. snippet of json structure defining a hand design
  // 2. the corresponding CAD render of that hand (scripts/design_tree_radial.py).
  //
  // Add a line saying this allows us to track the entire evolution in git (with all the advantages of vc)
]

#slide[
  = Evolution loop

  // One generation of the trainlab loop on Brev, as an HTML animation (figures/evolve_loop/index.html).
  // TODO: maybe replace the dots with small renders of the hands, to make it more visually interesting.
  #block(height: 1fr, width: 100%, layout(size => media(
    path("../figures/evolve_loop/index.html"),
    name: "evolve_loop.html", // both HTML figures are index.html; presio needs distinct attachment names
    assets: (path("../figures/evolve_loop/Inter-Regular.ttf"), path("../figures/evolve_loop/Inter-SemiBold.ttf")),
    placeholder: image("../figures/evolve_loop/poster.png", width: 100%, height: 100%, fit: "contain"),
    controls: false,
    duration: 31.2, // three scripted generations of 10.4 s each, then it repeats
    loop: true,
    width: size.width,
    height: size.height,
  )))
]

#slide[
  =
]
