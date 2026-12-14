// Live demo of the physical hand. Included from slides.typ.
// OWNER: Nelson (+ Andreas). The live demo runs after all the presentations (decided in the 2026-12-13 dry run), so
// in the talk this slide only shows the video and we move on: "you will see it live after the talks".
// Videos: phone recordings of the built hand (sphere_good.MOV, pinch_good.MOV), tonemapped from HDR to SDR, sped up
// 1.5x, 1280x720 H.264 without audio (figures/demo/; ffmpeg command in scripts/README.md, "Demo videos").
#import "../template/template.typ": *

#let demo(name) = media(
  path("../figures/demo/" + name + "_demo.mp4"),
  placeholder: image("../figures/demo/" + name + "_demo_poster.jpg"),
  controls: false,
  width: 100%,
  aspect-ratio: 16 / 9,
)
#let family-label(name, col) = [#box(baseline: -0.15em, circle(radius: 0.28em, fill: col)) #h(0.25em) #text(fill: col, weight: "bold", name)]

#slide[
  = Demo

  #speaker-notes("Skip quickly: the live demo comes after all the presentations. Both clips run at 1.5x speed.")

  #v(1fr)
  #grid(
    columns: (1fr, 1fr),
    column-gutter: 1.5em,
    row-gutter: 0.6em,
    family-label("H5 Pinch", rgb("#5aa9e6")), family-label("G2 Sphere", rgb("#f5b700")),
    demo("pinch"), demo("sphere"),
  )
  #v(0.6em)
  #align(center, text(size: 0.8em, fill: muted)[The built hand (ea05) · 1.5× speed · live demo after the talks])
  #v(1fr)
]
