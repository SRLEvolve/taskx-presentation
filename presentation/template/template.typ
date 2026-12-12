// Task X slide template (polylux), same stack as the Robotics Seminar decks.
// Black slides, white text, Inter (bundled in fonts/: build with --font-path template/fonts).
// Usage:
//   #import "template/template.typ": *      (from slides.typ)
//   #show: presentation
//   #title-slide[...]
//   #show: content-slides
//   #slide[ = Title ... ]
#import "@preview/polylux:0.4.0": *
#import "@preview/lovelace:0.3.1": *
#import "@preview/presio:0.3.0": *

// --- Look ---------------------------------------------------------------

#let team-name = [EVOLVE]
#let background = black
#let foreground = white
#let muted = luma(150)
#let body-font = "Inter"
#let heading-font = "Inter Display"

#let page-footer = context {
  set text(size: 0.6em, fill: muted)
  grid(
    columns: (1fr, auto, 1fr),
    align: (left + horizon, center + horizon, right + horizon),
    image("assets/srl_logo_white.svg", height: 1.1cm),
    text(weight: "semibold", tracking: 0.08em, upper(team-name)),
    [#text(fill: foreground, weight: "semibold", toolbox.slide-number) / #toolbox.last-slide-number],
  )
}

// Page and text setup. Apply once, at the top of slides.typ.
#let presentation(body) = {
  set page(paper: "presentation-16-9", fill: background, footer: none, margin: (x: 2cm, top: 1.6cm, bottom: 2.4cm), footer-descent: 0.9cm)
  set text(font: body-font, size: 1.5em, fill: foreground)
  show heading: set text(font: heading-font, weight: "bold")
  show heading.where(level: 1): set block(below: 1.2em)
  show raw: set text(font: "Fira Code")
  show figure.caption: set text(size: 0.8em)
  show footnote.entry: set text(size: 0.8em)
  set bibliography(title: none, style: "apa")
  show bibliography: set text(size: 0.8em)
  body
}

// Cover: title, subtitle, authors. Placeholder layout until the design is done.
#let title-slide(body) = slide[
  #set align(left + horizon)
  #body
  #place(bottom + left, image("assets/srl_logo_white.svg", height: 1.6cm))
]

// Styling for everything after the cover: smaller text, slide numbers in the footer.
#let content-slides(body) = {
  set text(size: 1em)
  show heading.where(level: 1): set text(size: 0.9em)
  show raw.where(block: true): set block(fill: luma(30), width: 100%, inset: 1em, radius: 0.2em)
  set page(footer: page-footer)
  body
}

// --- Overlays -------------------------------------------------------------

// Show `content` in bold `color` on subslide `slide`, plain on all others.
#let highlight(slide, color, content, next_slide: true) = {
  only(str(slide))[#text(fill: color, weight: "bold", content)]
  if next_slide {
    only("1-" + str(slide - 1) + "," + str(slide + 1) + "-")[#content]
  }
}

// Show `content` plain from subslide `from`, then bold `color` from subslide `switch` on.
#let reveal(content, switch, color, from: "1") = {
  only(str(from) + "-" + str(switch - 1))[#content]
  only(str(switch) + "-")[#text(fill: color, weight: "bold", content)]
}

// --- Basic slides ---------------------------------------------------------

// Slide with its content centred on the page.
#let centered-slide(body) = slide[
  #set align(center + horizon)
  #body
]

// Start of a subchapter: its number and title.
#let section-slide(number, title) = centered-slide[
  #text(font: heading-font, size: 2.2em, weight: "bold", fill: muted)[#number] \
  #text(font: heading-font, size: 1.6em, weight: "bold")[#title]
]

// --- Helpers --------------------------------------------------------------

// Stand-in for a missing figure.
#let placeholder(body, height: 5cm) = rect(
  width: 100%,
  height: height,
  radius: 0.2em,
  stroke: (paint: muted, dash: "dashed"),
  align(center + horizon, text(fill: muted, body)),
)
