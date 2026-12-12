// The scoring pipeline of the behaviour-cloning slides as one drawing: Astra's controller, three neural
// policies, their median. Imported by content/02c_behavior_cloning.typ. OWNER: Patrik (drawn by GPT-6.3 Astra).
// An illustrative neural net per policy (node count is schematic). sphere.png: g2_sphere_teacher.mp4 at 2.55 s.
#import "../../template/template.typ": muted, heading-font
#let blue = rgb("#3d9bff")

#let pipeline = layout(size => block(width: size.width, height: size.height, {
  let w = size.width
  let y = size.height * 0.405
  let x = w * 0.50
  let gap = 0.064 * w
  let at(cx, cy, item) = place(center + horizon, dx: cx - 0.5*w, dy: cy - 0.5*size.height, item)
  let link(a, b, ink, thickness) = place(top + left, line(
    start: a,
    end: b,
    stroke: (paint: ink, thickness: thickness, cap: "round"),
  ))
  let net(cy) = {
    let layer(i, n) = range(n).map(j => (x + i*0.04*w, cy + (j - (n - 1)/2)*0.014*w))
    let layers = (layer(-1, 3), layer(0, 4), layer(1, 2))
    for (l, r) in layers.windows(2) {
      for a in l {
        for b in r { link(a, b, blue.darken(45%), 0.9pt) }
      }
    }
    for row in layers {
      for (cx, cy) in row { at(cx, cy, circle(radius: 3.3pt, fill: blue)) }
    }
  }
  let arrow(x1, x2, cy) = {
    link((x1, cy), (x2, cy), muted, 1.6pt)
    place(top + left, polygon((x2, cy - 4pt), (x2 + 8pt, cy), (x2, cy + 4pt), fill: muted))
  }

  at(0.15*w, y, box(width: 0.22*w, height: gap*3.12, clip: true,
    move(dx: -0.004*w, dy: -0.034*w, image("sphere.png", width: 100%, height: gap*3.92, fit: "cover"))))
  for k in (-1, 0, 1) {
    let cy = y + k*gap
    link((0.32*w, y), (0.38*w, cy), muted, 1.6pt)
    arrow(0.38*w, 0.437*w, cy)
    net(cy)
    link((0.56*w, cy), (0.62*w, cy), muted, 1.6pt)
    link((0.62*w, cy), (0.68*w, y), muted, 1.6pt)
  }
  link((0.265*w, y), (0.32*w, y), muted, 1.6pt)
  arrow(0.68*w, 0.72*w, y)
  at(0.85*w, y, align(center)[
    #text(size: 2em, weight: "bold", font: heading-font, fill: blue)[Median] \
    #text(size: 1em)[of three scores]
  ])
  // Captions: a name and up to three grey lines under each of the three parts; times stand out in white.
  let time(body) = text(fill: white, weight: "bold", body)
  for (cx, title, details) in (
    (
      0.15,
      [Astra’s controller],
      ([demonstrates the task], [no reward design needed], [can finish in #time[5 minutes]]),
    ),
    (0.50, [Three neural policies], ([imitate the controller], [trained in #time[2–14 minutes] on CPU])),
    (0.85, [To make the task harder], ([fingers are perturbed \ or disabled mid-run],)),
  ) {
    place(top + center, dx: cx*w - 0.5*w, dy: y + gap*1.72, block(width: 0.37*w, align(center, stack(
      spacing: 0.65em,
      text(size: 1.05em, weight: "semibold", title),
      ..details.map(d => text(size: 0.95em, fill: luma(190), d)),
    ))))
  }
}))
