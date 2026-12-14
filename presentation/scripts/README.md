# Scripts

**File sizes (keep the PDF small).** The PDF carries every video, animation and still, so their size is what the
audience downloads.
- Posters (the PDF placeholder stills) are JPEG. After making a new `*poster*.png` as described below, run
  `python3 scripts/posters_to_jpg.py <file>.png`, which writes the `.jpg` next to it and removes the PNG.
- Videos use `-crf 24 -an -movflags +faststart`, at most the size they are shown (about 1600 px wide full-slide).
- Images inside animation pages are WebP (or JPEG without transparency), scaled to their size on the slide.
- The `Inter-*.ttf` next to the animations are Latin subsets (about 70 KB). Using a character outside them
  (e.g. Greek) needs a new subset from `template/fonts` with `pyftsubset`.

## `hand_turntable.py`: looping turntable video of a hand

The camera turns once around the hand while the hand plays a fixed, scripted movement: a finger wave from the little finger to the thumb, then a fist, then a spread, then back to rest. Every motion is periodic over one loop, so the last frame runs straight into the first. The background is black (not transparent), and dark parts are drawn light grey so the hand is visible on the slides.

The movement is defined only from joint names and ranges, so the same script makes the matching video for any evolved design. Run it from the folder that holds the `taskx-presentation`, `pomdar_sim` and `evolve` checkouts, with any Python that has `mujoco` and `numpy` (for example `evolve/.venv`), plus `ffmpeg`:

```sh
# ORCA (pomdar_sim's mesh model, an <include> fragment, so it needs --meshdir); the slide's
# orca_turntable.mp4 is the Blender render of the same loop (blender_hand_video.py below)
python -I taskx-presentation/presentation/scripts/hand_turntable.py \
  /tmp/orca_turntable_mujoco.mp4 \
  pomdar_sim/hand/orca_v1.xml --meshdir pomdar_sim/assets

# an evolved design: its folder (uses <dir>/2_design/model.xml) or any model.xml
python -I taskx-presentation/presentation/scripts/hand_turntable.py \
  taskx-presentation/presentation/figures/videos/<name>_turntable.mp4 evolve/designs/<design>
```

Options: `--still` keeps the hand still (camera only), `--seconds 12` sets the loop length, `--fps 30`, `--width 1920 --height 1080`, `--zoom 1.3`, `--elevation -12`. The script prints which joints it treats as lateral (spread) joints. Check them on a new hand.

Poster frame for the slide preview: `ffmpeg -i <video>.mp4 -frames:v 1 <video>_poster.png`.

The blurred hand on the "A better hand?" slide (`figures/videos/b1f7_turntable.mp4`) is the same animation on b1f7, from its CAD
model (`figures/lineage/cad/b1f7/model_cad.xml`, made by `lineage_cover.py` step 1). That model has a light skybox, coloured
fingertip sites and near-black graphite parts, so render a copy without the skybox and sites and with the graphite at ORCA's grey:

```sh
M=taskx-presentation/presentation/figures/lineage/cad/b1f7/model_cad.xml
sed -e '/cad_sky/d' -e '/<site /s/rgba="[^"]*"/rgba="0 0 0 0"/' \
    -e '/<material name="cad_Graphite_PETG"/s/rgba="[^"]*"/rgba="0.40 0.41 0.43 1"/' \
    -e '/<material name="cad_TPU"/s/rgba="[^"]*"/rgba="0.40 0.41 0.43 1"/' $M > /tmp/b1f7_slide.xml
python -I taskx-presentation/presentation/scripts/hand_turntable.py \
  taskx-presentation/presentation/figures/videos/b1f7_turntable.mp4 /tmp/b1f7_slide.xml
```

## `lineage_cover.py`: cover image, one lineage of evolved hands in Blender

The cover shows four hands from one lineage of the fastiter campaign (`20261116-2028-fastiter_v1_train_fitnes`):
the ORCA seed `cdf3` (gen 0, fitness 1.11), `101e` little finger turned 25° inward (gen 2, 1.25), `4cf3` little
distal link 40% longer (gen 3, 1.32) and `b1f7` middle finger removed (gen 6, 1.53). Each spec goes through evolve's CAD
build (JSON spec to SolidCraft parts), is posed in MuJoCo, then rendered in Blender (Cycles, transparent
background). Run from the folder that holds the checkouts. The specs come from `evolve/tools/design_tree.py`.

```sh
L=taskx-presentation/presentation/figures/lineage
S=taskx-presentation/presentation/scripts/lineage_cover.py
# 1. CAD for each design (evolve's JSON -> CAD pipeline; needs bun, see evolve/cad/README.md)
for id in 20261116-orca_replica-seed-cdf3 20261117-0523-g2s1c1-101e 20261118-0106-g3s1c2-4cf3 20261119-0902-g6s2c0-b1f7; do
  (cd evolve && uv run python -m evolve.design.build.cad results/design_tree/specs/$id.json -o ../$L/cad/${id: -4})
done
# 2. pose and export (light curl, palm view), 3. render
evolve/.venv/bin/python -I $S export $L/obj $L/cad/{cdf3,101e,4cf3,b1f7}
blender -b -P $S -- render $L/lineage_cover.png $L/obj/{cdf3,101e,4cf3,b1f7}.obj --width 3840 --samples 128
```

Each hand gets a "finish" from pencil sketch to full render, evenly from left to right (`--finish 0 0.33 0.67 1` to
set it per hand): rough, overshooting white Freestyle strokes with no surface, then thinner lines over a
see-through clay wash, then solid clay with ink outlines, then the CAD materials with no lines. Each hand is
rendered on its own and the tiles are stitched into one PNG.

Options: export `--curl 0.15 --azimuth -58 --elevation -8`; render `--gap 0.08` (metres between the widest hands, room for the arrows), `--height`
(default fits the tallest hand), `--line-scale 2` (sketch line width; raise it if the image is shown smaller).
Every hand sits in a slot of the same width, so the four equal caption columns on the slide line up with them.
`cad/` and `obj/` are ignored by git (~400 MB). The render takes about 3.5 min on an
M-series GPU.

## `fog_cover.py`: the cover's last hand in fog

Cuts the fourth slot (the full render) out of `lineage_cover.png` and shrouds it, as a looping video on black,
`figures/lineage/lineage_cover_fog.mp4` (plus `_poster.jpg`, its first frame, for PDF viewers): fog spread over the slot that churns
in place (no wind) around the sharp hand (`--blur 1.5` or more blurs it, more where the fog is thick), and small sparkles that twinkle around it. The
slide lays it over that slot. The fog is noise that is periodic in time and each sparkle twinkles a whole number of
times per loop, so the loop has no seam. Run `uv run scripts/fog_cover.py figures/lineage/lineage_cover_fog.mp4` from
`presentation/` (about 30 s); the options are `--density`, `--blur`, `--sparkles`, `--sparkle`, `--frames`, `--fps`,
`--width` and `--seed`. A `.gif` output name still writes a GIF, but it is about 30 times larger.

## `policy_rollout.py`: video of a trained policy

Renders a PoMDAR policy in the slide style: black background, no floor, the hand mid grey and the table near black, 1920×1080 at 30 fps in real time. It scores `--seeds 8` held-out seeds (200000 onwards) with the deterministic policy and renders the best one; `--seed N` renders one seed directly. Next to the video it writes `<out>.json` with the episode and the seed scores.

It needs the PoMDAR environment, so run it on Brev through gpuq (EGL needs a GPU), with the sim checkout the policy was trained on:

```sh
L=~/lschen_pomdar; R=$L/presentation_renders
$L/gpuq/bin/gpuq submit --gpu 0.25 --cpus 2 --name pres_g2 --log $R/g2.log -- bash -c \
  "MUJOCO_GL=egl $L/venv313/bin/python -I $R/policy_rollout.py $L/deploy/pomdar_gpu/b716dd7ee02f \
   $L/references/jobs/ref_Orca__G2Sphere__s21__b716dd7e/runs/train/l7/step_2406400.cleanrl_model $R/g2_sphere_rollout.mp4"
```

Videos on the slides (ORCA baselines, best of 8 learners, best of 8 seeds; neither task succeeds):

| Video | Checkpoint | Sim | Seed | Peak progress |
|---|---|---|---|---|
| `h5_pinch_rollout.mp4` | `twin_ports/jobs/Orca__H5Pinch__s1__port`, learner l2, 2.4M steps | `pomdar_gpu` | 200006 | 0.33 |
| `g2_sphere_rollout.mp4` | `references/jobs/ref_Orca__G2Sphere__s21__b716dd7e`, learner l7, 2.4M steps | `deploy/pomdar_gpu/b716dd7ee02f` | 200004 | 0.86 |

The same two tasks for the best hand (3af4, campaign `20261211-2228-orca_replica_astra_6_3_n`) and the hand we built (ea05,
`20261210-1954-orca_minus_middle_little`): each hand's best learner on the task by its evolution CPU score, final
checkpoint, best of 8 seeds. Runs are under `~/lschen_pomdar/trainlab/runs/`, sim = the run's `simDir` (its evo workspace),
`--poses-file` = the run's `poses.json`. The pinch episodes end on success.

| Video | Run, learner | Seed | Peak progress |
|---|---|---|---|
| `3af4_g2_sphere_rollout.mp4` | `20261212-0904-G2Sphere-EvoKeelshoe-84d2`, l5 | 200003 | 0.85 |
| `3af4_h5_pinch_rollout.mp4` | `20261212-0905-H5Pinch-EvoKeelshoe-b145`, l0 | 200000 | 1.0, success in 4.6 s |
| `ea05_g2_sphere_rollout.mp4` | `20261210-2005-G2Sphere-EvoOrcaNomidLongproxUlnarBrace-442a`, l5 | 200000 | 0.81 |
| `ea05_h5_pinch_rollout.mp4` | `20261210-2007-H5Pinch-EvoOrcaNomidLongproxUlnarBrace-c036`, l0 | 200000 | 1.0, success in 6.2 s |

Since 2026-12-14 "Our best hand on the tasks" shows 92d9 (2.42× ORCA, same campaign as 3af4) instead, with a successful
episode on each task, picked from its CPU-scoring episodes (`cpu_scores/l<k>.s<j>.json`) and re-run with
`policy_rollout.py --seed` on the scored checkpoint (`step_2406400`); the replays match the scores exactly.

| Video | Run, learner | Seed | Result |
|---|---|---|---|
| `92d9_g2_sphere_rollout.mp4` | `20261213-2101-G2Sphere-EvoPeelback-9034`, l6 | 200014 | success in 9.68 s (2 of 160 scoring episodes succeed) |
| `92d9_h5_pinch_rollout.mp4` | `20261213-2341-H5Pinch-EvoPeelback-a9f9`, l5 | 200013 | success in 3.68 s (160 of 160 succeed; the fastest) |

3af4 also has a G2 success (`20261212-0904-G2Sphere-EvoKeelshoe-84d2`, l2, seed 200003, 5.92 s; 2 of 320 episodes over
its two G2 runs), rendered on Brev as `presentation_renders/rollouts/3af4_g2_success_cad_rollout.mp4` but not on the
slides. ea05 has none: 0 of 160 scoring episodes and 0 of 320 more seeds (200020-200059, all 8 learners).

An evolved hand's sim model is capsules and boxes, so after the export, `blender_hand_video.py cadswap` puts the hand's
CAD parts (its CAD build, e.g. `figures/best_hands/cad/3af4`) on the sim bodies of the same name. The export's
`bodies.npz` has every body's pose per frame. Then render with the camera of the ORCA clip of that task (from its
`.json`): G2 `--azimuth -45 --orbit -45 --elevation 15 --zoom 1.1`, H5 `--azimuth 160 --orbit -48 --elevation 0 --zoom 0.95`,
1920×1080, 48 samples.

```sh
evolve/.venv/bin/python -I $P/scripts/blender_hand_video.py cadswap <export dir> $P/figures/best_hands/cad/3af4 <export dir>_cad
```

## `design_tree_radial.py`: the Evolution slide's radial tree of every design

Every hand design we tried (all campaigns, including failed and unfinished ones) as a radial tree: ORCA in the
centre, the campaigns on the first ring, each design under its parent, coloured by status. It is an HTML
animation for presio: the tree grows outward one generation at a time, and hovering a node shows its id,
campaign, status, fitness and mutation. The data is evolve's `results/design_tree/tree.json` (refresh it with
`python tools/design_tree.py --fetch` in evolve). Any d3 v7 `d3.min.js` works for `--d3`; it is inlined so the
page runs offline.

```sh
D=taskx-presentation/presentation/figures/design_tree
python -I taskx-presentation/presentation/scripts/design_tree_radial.py evolve/results/design_tree/tree.json $D --d3 d3.min.js
# poster frame for the PDF (the finished tree, no animation)
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --hide-scrollbars --window-size=2200,1000 \
  --virtual-time-budget=8000 --screenshot=$PWD/$D/poster.png "file://$PWD/$D/index.html?static"
```

## The hand we built (`figures/built_hand/`)

ORCA (the replica seed `cdf3`), the step in between (`d774`, the campaign's seed) and the built hand `ea05` for the "The hand we built" slide: the same still as the best
hands, larger, then trimmed:

```sh
P=taskx-presentation/presentation; D=$P/figures/built_hand; S=$P/scripts/blender_hand_video.py
(cd evolve && uv run python -m evolve.design.build.cad results/design_tree/specs/20261116-orca_replica-seed-cdf3.json -o ../$D/cad/orca)
# d774: results/design_tree/specs/20261210-orca_replica-seed-d774.json, ea05: ...-1957-g1s1c0-ea05.json, same way
for h in orca d774 ea05; do
  evolve/.venv/bin/python -I $S turntable $D/cad/$h $D/obj/tt_$h --still --seconds 24 --fps 24
  blender -b -P $S -- render $D/obj/tt_$h $PWD/$D/obj/still_$h.mp4 --width 1200 --height 1200 --samples 64 --frames 0:1
  magick $D/obj/still_$h.frames/f00000.png -trim +repage -bordercolor none -border 20 $D/${h}_trim.png
done
```

## `evolve_loop_hands.py`: the hands in the evolution-loop animation

The children and the base on the "Evolution loop" slide are small hand renders (the best-hands stills and
`figures/built_hand/orca_trim.png`), inlined into `figures/evolve_loop/index.html`. Which hand goes where is at the
top of the script. Rerun it after changing them, then make a new poster:

```sh
P=taskx-presentation/presentation; D=$P/figures/evolve_loop
python -I $P/scripts/evolve_loop_hands.py $D/index.html
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --hide-scrollbars --window-size=1600,900 \
  --virtual-time-budget=3000 --screenshot=$PWD/$D/poster.png "file://$PWD/$D/index.html?static"
```

## `blender_hand_video.py`: the hand videos in the cover's style

The ORCA turntable and the rollout videos on the slides are rendered in Blender (Cycles) with the cover's
materials and lights (`lineage_cover.py`: pale ASA covers and palm, graphite PETG joints, aluminium flange, the
manipulated object in the blue PETG, area key/fill and two rims). Two steps:

1. **Export** (MuJoCo, no rendering): a folder with `parts.obj` (each visible part once, `usemtl` = material),
   `anim.npz` (each part's pose and the camera, per frame) and `meta.json`.
   - Turntables: the same scripted loop as `hand_turntable.py`; the hand turns and the camera and lights stay put,
     so it loops seamlessly. `figures/videos/orca_turntable.mp4` (the "A better hand?" slide) is the real ORCA,
     pomdar_sim's mesh model, whose meshes get the cover's materials by name as in the rollouts below (run from the
     folder with the `pomdar_sim` and `evolve` checkouts, then render with the defaults: 1920×1080, 30 fps, 12 s,
     24 samples; rendered on Brev's CPU worker on 2026-12-13):
     `evolve/.venv/bin/python -I $S/blender_hand_video.py turntable pomdar_sim/hand/orca_v1.xml <dir> --meshdir pomdar_sim/assets`.
     A CAD build takes its folder instead (e.g. the ORCA replica `cdf3`, built as in `lineage_cover.py` above):
     `evolve/.venv/bin/python -I $S/blender_hand_video.py turntable $L/cad/cdf3 <dir> [--still]`
   - Rollouts, on Brev's CPU worker (the environment lives there): `policy_rollout.py ... --seed N --export <dir>`.
     ORCA meshes get the cover's materials by name (palm and finger shells pale, the rest graphite), moving task
     bodies the blue PETG, fixtures pale, plates dark, the table near black.
2. **Render** (Blender 5.3): `blender -b -P blender_hand_video.py -- render <dir> <out.mp4> [--device cpu]`, frames
   on a transparent background, then ffmpeg puts them on black (`FFMPEG=<path>` if ffmpeg is not on PATH).
   On Brev, Blender is in `~/lschen_pomdar/tools/blender-5.3.1-linux-x64/`; run it through gpuq on the CPU worker
   with `--device cpu` and `CUDA_VISIBLE_DEVICES=` (otherwise Cycles grabs the GPUs outside gpuq). 48 cores take
   about 2.3 s per 1080p frame; an M1 takes about 13 s.

```sh
L=~/lschen_pomdar; B=$L/presentation_renders/blender
$L/gpuq/bin/gpuq submit --gpu 0 --cpus 48 --name pres_h5_pinch --log $B/h5_pinch.log -- \
  env CUDA_VISIBLE_DEVICES= FFMPEG=<imageio-ffmpeg binary> $L/tools/blender-5.3.1-linux-x64/blender -b -t 48 \
  -P $B/scripts/blender_hand_video.py -- render $B/h5_pinch $B/h5_pinch.mp4 --device cpu
```

### Re-render the task videos on your own machine (e.g. with a different camera)

The Blender exports of the two rollouts on the POMDAR slide are in the repo, so no Brev access is needed:
`figures/videos/blender_export/{g2_sphere,h5_pinch}` (`parts.obj`, `anim.npz`, `meta.json`; ORCA, G2 seed 200004,
H5 seed 200006). Render options for the camera, on top of the exported one: `--orbit 60` pans 60° around the hand
over the clip (eased in and out), `--azimuth`, `--elevation` add fixed offsets in degrees, `--zoom 1.2` moves closer.
Check a single frame first with `--frames 400:401 --samples 8 --width 640 --height 360` (writes `<out>.frames/`, no mp4).

```sh
# from the folder that holds the taskx-presentation checkout; Blender 5.x, ffmpeg on PATH (or FFMPEG=...)
P=taskx-presentation/presentation
blender -b -P $P/scripts/blender_hand_video.py -- render $P/figures/videos/blender_export/g2_sphere \
  $P/figures/videos/g2_sphere_rollout.mp4 --orbit 60 --samples 48
```

A GPU (CUDA/OptiX, or Metal on a Mac) is used automatically; on a CPU it is a few seconds per 1080p frame and
the clips have about 500 frames. Make a new poster frame after re-rendering
(`ffmpeg -ss 10 -i <video>.mp4 -frames:v 1 <video>_poster.png`).

## `speedup_bars.py`: the "From hours to minutes per generation" slide

`figures/speedup/index.html` grows one stacked bar per milestone: the wall-clock of one evaluation job (one hand
design trained and scored on one task), split into the phases of the dashboard's job timeline (export, preflight,
train, screen, CPU score wait, other; same colours), then a "N× faster" callout from the first bar to the last.
Per campaign and task it takes the median of each phase over the finished jobs of finished designs (generation ≥ 1;
failed and still-running nodes are left out), and the bar is the mean of those medians over the campaign's fitness
and filter tasks (aux tasks left out). Queue wait is not in the bars; it is in `data.json` (`queue_s`). The first bar
is not a campaign: no evolution ever trained on the CPU sim, so it is the ORCA CPU baselines
(`~/lschen_pomdar/references/cpu/baselines.json`, 1 learner × 1M samples), training time only, as one unsplit segment.
The milestones are the `MILESTONES` list in the script (8 Dec and 10 Dec are computed but not shown).

The script reads everything read-only over `ssh srl-nvidia` (trainlab `evolution/` and `runs/`, the CPU baselines),
writes `figures/speedup/data.json` (every number with its source, per task and per campaign, plus generation
wall-clocks) and puts the numbers the page draws into `index.html` (between `/*DATA*/` and `/*END*/`), so the page
opens offline.

```sh
P=taskx-presentation/presentation; D=$P/figures/speedup
python -I $P/scripts/speedup_bars.py $D                      # add --save-raw raw.json to keep the collection,
                                                             # --raw raw.json to rebuild from it without ssh
# poster frame for the PDF (the final frame)
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --hide-scrollbars --window-size=1920,1080 \
  --virtual-time-budget=8000 --screenshot=$PWD/$D/poster.png "file://$PWD/$D/index.html?static"
```

`?t=3` shows the animation at 3 s. The animation takes about 6.9 s and then holds the final frame.

## `explore_map.py`: the hand map ("Similar hands, close dots" and "Better models explore further")

Two slides on one map of the hand VAE's 64-D latent space (`figures/explore_map/`). `embed.html` (about 12.8 s, then holds):
ORCA turns into its 64 numbers and a dot, the generated corpus fades in, and ORCA and three corpus hands appear in the
margins, each with a line to its dot. The intro shows ORCA's embedding as a column vector (first values, ⋮, last). `index.html` (about 13.8 s) starts on exactly that frame: the pictures fade, Sol,
Astra 6 and Astra 6.3 draw their best line of descent, the camera tilts and every scored design rises to its fitness.
Both pages draw with `map.js` and read `data.js`. `?static` shows the last frame (the posters `poster_embed.png`
and `poster.png` are that frame at 1600×820), `?t=<s>` a chosen moment, and `?failed` marks failed proposals.

What the map shows: latents are z-scored against the corpus. Every campaign design keeps its exact distance to ORCA and to
its parent, so each edit is drawn at its true size. Corpus hands keep their exact distance to ORCA. Directions come from
G1, the top two directions in which Astra 6 and 6.3 moved. The first version plotted G1 itself, which shrank Astra 6.3's
later edits to 8-27% of their size and kept distance from ORCA for the corpus only at Spearman 0.60. The script's docstring
has the details. It runs on Brev with any Python that has numpy, then the outputs are copied here:

```sh
I=/data/oliver/rwr/outputs/taskx-astra-analysis/idea2
python -I explore_map.py $I out    # out/data.js, out/data.json, out/specs/<idx>.json
scp 'srl-nvidia:<dir>/out/{data.js,data.json}' taskx-presentation/presentation/figures/explore_map/
```

The grey dots are training-split hands (since 2026-12-13; before, test-split): `idea2/vae_v2/encode_map.py` encodes
40k training hands, the campaign designs and the three slide-A hands (held-out test hands, found by part and seed), and
stores the per-part training counts that `map.js` prints as the caption in the bottom right. The slides use the v2 VAE
(`vae_runs/final_abde_v2_l64_g20/s0`, trained on 2.03M hands: generators A, B, D and E). The dots are 20,000 of a uniform
400k sample of its training set (`map_latents_train_400k.npz`), drawn with the dense middle thinned: the map is cut into
0.5-unit cells and each hand is drawn with weight 1/sqrt(hands in its cell), so the density shown is about the square
root of the real one (`--even 0.5 --flatten 0.5`; `--flatten 1` spreads them evenly, which lets a few far outliers fill
the slide). Distances stay exact; only which hands are drawn changes. map.js makes the dots fainter and smaller as their
number grows; the caption, like the citation, is drawn only in the `?static` poster (the PDF).
`--pics` moves the slide-A pictures to where the v2 dots are, so no leader line crosses the map:

```sh
python -I explore_map.py $I out --latents $I/campaign_map_v2/train_dots/map_latents_train_400k.npz \
  --table $I/campaign_map_v2/camps_table.json --data $I/vae_data/data_abde_v2 --parts 0,1,4,5 \
  --n-corpus 20000 --even 0.5 --flatten 0.5 \
  --pics '{"orca": [300, 230], "252893": [300, 600], "37147": [1300, 190], "299394": [1300, 580]}'
```

Since 2026-12-14 the campaign designs come from `idea2/campaign_map_v3/` (`map_v3.sh`). It holds the finished Astra 6.3 campaign
(41 nodes, best 92d9). The designs are re-prepped and re-encoded with the same v2 run by `vae_v2/encode_camps.py`, and the 400k
corpus latents are reused. `--table $I/campaign_map_v3/camps_table.json --g1-table $I/campaign_map_v2/camps_table.json`
keeps G1 from the older design set, so the corpus, slide A and the old designs stay exactly where they were.
`--score vsorca` sets the pin heights and labels to the dashboard's `fitness.vsOrca` (the staircase's numbers: Sol 1.25,
Astra 6 1.89, Astra 6.3 2.42) instead of fitness over the campaign's own ORCA seed, so the seeds sit at 1.07-1.32x.
The slide's data is `campaign_map_v3/out_vsorca` (`map_v3_vsorca.sh`).

The v1 VAE (567k hands, A, B, C, D) with training dots: `--latents $I/campaign_map_train/map_latents_train.npz`. With no
options the script rebuilds the original v1 test-split map.

The slide-A hands are `HANDS` in the script (indices into `vae_data/data_abcd`), picked from a contact sheet of near,
middle and far candidates. `hand_orca.png` is a CAD render. `hand_252893.png`, `hand_37147.png` and `hand_299394.png`
are CAD renders in the cover's style (rendered on Brev on 2026-12-13, cropped to their outline with a 20 px margin).
The specs in `figures/explore_map/specs/` have the stale `adapter` block removed.

The CAD build (evolve `main`, `cad/`) installs SolidCraft from the private `PotentialHedge/pe-solidcraft-ts`. Team
accounts can read the copy `SRLEvolve/pe-solidcraft-ts` (same pinned commit). On Brev, where checkouts must stay
unedited, point git at the copy for the process only, then run the build from the folder that holds the checkouts.
Run it through `gpuq submit --gpu 0` there (Blender falls back to the CPU on Linux):

```sh
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0="url.git@github.com:SRLEvolve/pe-solidcraft-ts.git.insteadOf" \
       GIT_CONFIG_VALUE_0="git@github.com:PotentialHedge/pe-solidcraft-ts.git"
(cd evolve/cad && bun install)      # bun: curl -fsSL https://bun.sh/install | bash
```

```sh
F=taskx-presentation/presentation/figures/explore_map
S=taskx-presentation/presentation/scripts/lineage_cover.py
for id in 252893 37147 299394; do
  (cd evolve && uv run python -m evolve.design.build.cad ../$F/specs/$id.json -o ../$F/cad/$id)
done
evolve/.venv/bin/python -I $S export $F/obj $F/cad/{252893,37147,299394}
for id in 252893 37147 299394; do
  blender -b -P $S -- render $F/hand_$id.png $F/obj/$id.obj --finish 1 --width 1200 --samples 128
done
```

The pages scale each picture to 170 px tall, so any size and aspect ratio works. Leave out `cad/` and `obj/`
when committing.

## `best_hands.py`: the "The best hands" slide

`figures/best_hands/index.html` shows the 16 best evolved hands as a 4×4 grid (rank and fitness × ORCA on each
tile), holds it for 5 s, then the other tiles fade and the top three move out large, turning slowly (their
turntable videos start just after the move starts). Under each: fitness relative to ORCA, the evolver model,
generation and id, and the dashboard's per-learner dots (task progress 0 to 1, the hand in blue, its campaign's ORCA
replica seed in red) for every fitness task. The hands then keep turning (one turn in 24 s, looping). The ranking
covers every finished evolved design (generation ≥ 1) of every campaign except the simplify ones (their seeds are
copies of astra 6.3 hands); `--max-from "GPT-6.3 Astra=1"` keeps only its best hand, since its top hands are near
copies of each other. Each campaign scores its own task set, so × ORCA is the only number compared across campaigns.

The pictures are the CAD models in the cover's style (`blender_hand_video.py`): each spec is built with evolve's CAD
build and exported as a 24 s still-hand turntable; the grid still is its frame 0, and the top three get the whole
turn as `<short id>_turntable.mp4`, whose first frame is that still, so a tile just starts to rotate. The script
reads evolve's campaign mirror (refresh it with `python tools/design_tree.py --fetch` in evolve), writes `data.json`
and puts the numbers and the stills (as data URIs) into `index.html` between `/*DATA*/` and `/*END*/`, linking each
turntable it finds. The slide lists the videos as media assets. `cad/`, `obj/` and `*.frames/` are ignored by git.

```sh
P=taskx-presentation/presentation; D=$P/figures/best_hands; M=evolve/results/design_tree/mirror
S=$P/scripts/blender_hand_video.py; R="--width 640 --height 640 --samples 16"
python -I $P/scripts/best_hands.py $M $D --max-from "GPT-6.3 Astra=1" --list > /tmp/hands.txt   # short id, spec
while read s spec; do   # CAD build (needs bun, see evolve/cad/README.md), turntable export, frame 0 as the still
  (cd evolve && uv run python -m evolve.design.build.cad $spec -o ../$D/cad/$s)
  evolve/.venv/bin/python -I $S turntable $D/cad/$s $D/obj/tt_$s --still --seconds 24 --fps 24
  blender -b -P $S -- render $D/obj/tt_$s $PWD/$D/obj/still_$s.mp4 $R --frames 0:1
  magick $D/obj/still_$s.frames/f00000.png -resize 600x600 $D/renders/$s.png
done < /tmp/hands.txt
for s in 3af4 ce76 ea05; do   # the three shown large: the whole turn (576 frames, ~15-20 min each on an M-series GPU)
  blender -b -P $S -- render $D/obj/tt_$s $PWD/$D/${s}_turntable.mp4 $R
  magick $D/${s}_turntable.frames/f00000.png -resize 600x600 $D/renders/$s.png
done
python -I $P/scripts/best_hands.py $M $D --max-from "GPT-6.3 Astra=1"
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --hide-scrollbars --window-size=2400,1080 \
  --virtual-time-budget=3000 --screenshot=$PWD/$D/poster.png "file://$PWD/$D/index.html?static"
```

Hands 4 and on are embedded from `renders_small/` (256 px copies the script makes with `magick`), so the page stays a
few MB with ~90 hands. Hands without a render are left out (the script names them). `BUILT` at the top of
`best_hands.py` names the built hand, shown large as the third.

`extra_tasks.json` fills in tasks the large hands' own campaigns did not score, so all three show the same rows
(3af4 C1; ce76 G4, C4; ea05 C1, V2). They were trained afterwards on Brev as trainlab runs without an agent, with the
recipe of a campaign that scores the task (8 learners, seed 1, CPU-scored) and the design's build pose; the red dots
are that campaign's ORCA seed. Every row is the CPU score with the same ORCA replica dots on all three hands: ea05's
campaign ranked G2, G4 and C4 on training progress and started from a 4-finger ORCA knockout, so the file's `rescore`
section gives those rows ea05's own CPU scores (trained 1.8M samples) and the ORCA replica's dots. Hands without a render are left out before `--max-from`, so a newer unrendered Astra hand does not replace 3af4.

The turntables in the repo are still the earlier 8 s turns (`--seconds 8`, 30 fps, 720 px, 24 samples; same
camera, so their first frame matches the stills); the page plays them at half speed (`RATE`). With the 24 s renders
above, set `RATE = 1`. The moves end by about 7.6 s; the slide's media duration is 60 s so the hands keep turning. `?t=2` shows the grid;
`?t` and `?static` show the stills, not the videos.

## `case_opening.py`: the "Our best hand" slide

`figures/case_opening/case_opening.mp4` (26.6 s, 1920×1080, 30 fps, with sound): a case-opening reel. Cards of the
evolved hands (`figures/best_hands/renders/`) slow under a thin yellow marker in a circular window over a procedural
equipment case. Each card's bar is coloured by its fitness × ORCA (< 1.2 blue, < 1.5 purple, < 1.75 pink, else red), and
the two cards beside the winner are runners-up (`--near`, now 3af4 and ce76). The strip stops on a gold card (a 3D laurel and coin
with a "?"), which comes forward spinning and opens in a flash on the best hand, 92d9 (`--best`; until 2026-12-14 3af4). It then turns for 20 s above a
gold-trimmed nameplate, in the cover's materials (its export `figures/best_hands/obj/tt_3af4`, see `best_hands.py`).
Everything is built and rendered in Blender (Cycles).

Sound: a case-opening clip off YouTube (`https://www.youtube.com/watch?v=0YQPHTrHbvA`, 12.8 s), cut to start at its
first click (`REF_START`). The script needs it at `figures/case_opening/ref_clip.wav` (not in git; without it the
script falls back to its own synthesised clicks):

```sh
uvx yt-dlp -x --audio-format wav -o "$P/figures/case_opening/ref_clip.%(ext)s" "https://www.youtube.com/watch?v=0YQPHTrHbvA"
```

The video follows the clip: it plays one burst of clicks per card, and the strip passes a card edge at the start of
each of the last six bursts (`REF_CROSS`, measured from the clip; a cubic through those times, then a crawl to a stop).
The gold card comes forward on the clip's swell and the flash peaks on its reveal hit (`OPEN1`). The other timeline
constants are at the top of the script.

Rendered on Brev's CPU worker in two chunks, then muxed (`--encode-only`). 92d9 is newer than the hands slide, so it is not in
`figures/best_hands/data.json`; the render copy of that file gets its entry appended (short `92d9`, model "GPT-6.3 Astra",
`vs_orca` 2.424) and its turntable export `obj/tt_92d9` (CAD build of `results/design_tree/specs/20261213-2019-g9s2c0-92d9.json`). Inputs: `scripts/{case_opening,lineage_cover}.py`,
`template/fonts/`, `figures/best_hands/{data.json,renders/,obj/tt_3af4/}` and the clip, copied into the same layout
under `~/lschen_pomdar/presentation_renders/case_opening/presentation/`:

```sh
L=~/lschen_pomdar; C=$L/presentation_renders/case_opening; B=$L/tools/blender-5.3.1-linux-x64/blender
F=$L/venv313/lib/python3.13/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2
for r in 0:400 400:799; do
  $L/gpuq/bin/gpuq submit --gpu 0 --cpus 48 --name pres_case --log $C/render_${r/:/_}.log -- env CUDA_VISIBLE_DEVICES= \
    $B -b -t 48 -P $C/presentation/scripts/case_opening.py -- $C/presentation/figures/case_opening/case_opening.mp4 \
    --samples 48 --device cpu --frames $r --best 92d9 --near 3af4,ce76
done
# when both are done
FFMPEG=$F $B -b -P $C/presentation/scripts/case_opening.py -- $C/presentation/figures/case_opening/case_opening.mp4 --encode-only
```

Local preview frames: `blender -b -P $P/scripts/case_opening.py -- $P/figures/case_opening/test.mp4 --frames 195:196
--samples 8 --width 960 --height 540` (writes `test.frames/`, no mp4); a whole low-quality preview with `--samples 4
--width 640 --height 360` takes about 10 min on an M1. Poster: `ffmpeg -ss 12 -i case_opening.mp4 -frames:v 1 poster.png`.
`*.frames/`, the `.wav` files and the clip are not committed.

## `best_lineage_replay.py`: the lineage replay "How our best hand evolved" (`figures/best_lineage/`, Patrik)

`figures/best_lineage/our_best_hand.mp4` (15.0 s, 1920×1080, 48 fps, 720 frames, no text): the best hand's lineage as
a rebuild on one fixed mount. Slide: `content/03a_best_lineage_replay.typ`, right after the case-opening reel. Campaign
`20261211-2228-orca_replica_astra_6_3_n`, fitness vs ORCA from the dashboard (CPU scoring, 8 learners per task):

| Step | Design | × ORCA | What changes |
|---|---|---|---|
| start | `76e4` (seed, evolve's ORCA replica) | 1.07 | |
| 1 | `0792` Sidewinder | 1.50 | little finger: a two-link arm off the palm that sweeps under the object, with a contact shoe |
| 2 | `915a` Bowbridge | 1.88 | middle finger: folded back 30° over a vaulted first link |
| 3 | `49b5` Scoopwing | 1.85 | little finger again: arm moved in, 3 → 4 links, angled elbow (accepted as V2 Stick specialist) |
| 4 | `51bd` Gantry ring | 2.06 | ring finger: 3 → 4 links, two steering hinges on top, a 60 mm drop and a 63 mm jaw |
| 5 | `917d` Swingpocket | 2.32 | ring finger again: a 46 mm pitch link and a steered 28 + 23 mm trough |
| 6 | `92d9` Peelback | 2.42 | ring finger tip: no longer fixed, coupled to the steering joint, unfolds from hook to straight |

`92d9` has the campaign's highest score but was not accepted over `917d` (+0.08, p = 0.22). The first version of this
figure (14 Dec morning, in git history) showed the then-best hand `3af4`: `76e4` → `0792` → `915a` → `3af4` (2.22×).

Per step the old finger's parts turn red, come off tip first and shrink away; the new parts fly in and dock base first;
the red fades. Parts that only move or change shape (finger bases, first links, the palm support of steps 1 and 3) morph
in place with a weaker tint. The view turns before steps 2, 3 and 4; the three ring-finger steps share one view, and
step 6 shows the new joint unfolding once. The finished hand turns at the end. The script finds the changed parts
itself: it compares the CAD builds part by part (volume, CAD parameters, mesh extent, posed anchor) and keeps identical
parts as one fixed mesh.

`figures/best_lineage/index.html` plays the movie and adds the captions (step names, scores, one line per edit) from
the frame cues at its top; `?static` holds the last frame and `?t=<seconds>` any moment. `poster.jpg` is a screenshot
of `?static` at 2400×1056.

Written by GPT-6.3 Astra (script and caption page, time-boxed) and rendered on a laptop GPU (RTX 5080, OptiX, 64
samples, 0.65 s per frame, 8 min). Inputs, in a work folder outside git: `cad/<id>/` for the seven designs, built on
Brev from each design's `spec.json` with evolve (`uv run --frozen --no-sync python -m evolve.design.build.cad
<spec.json> -o cad/<id>`; rewrite the absolute mesh paths in `model_cad.xml` after copying), the same specs as
`specs/<id>.json`, and `steps.json` (the table above as `{"hands": [{"id", "x_orca", "digit", "change"}, ...]}`).

```sh
cd <work folder>                                   # or REPLAY_DIR=<work folder>
python $P/scripts/best_lineage_replay.py export    # build/, timeline.json (needs mujoco)
blender --factory-startup -b --python-exit-code 1 -P $P/scripts/best_lineage_replay.py -- \
  render our_best_hand.mp4 --width 1920 --height 1080 --samples 64 --device gpu
```

`--frames a:b` renders a range (frames land in `our_best_hand.frames/`), `--encode-only` joins them. On Brev one lane
on an H100 takes 1.7 s per frame (CPU-bound), so it only pays with several lanes.

## Behaviour-cloning slides (`content/02c_behavior_cloning.typ`, Patrik)

**`figures/behavior_cloning/pinch_ppo_vs_astra.mp4`**: the two H5 Pinch clips of `figures/videos/` side by side in
one file, so both start at the same moment (presio has no setting for that). The PPO clip is left, the clip of the
controller written by GPT-6.3 Astra right; the shorter one holds its last frame; the black gap between them (68 px
of 1988) equals the slide's column gutter; the empty top 60 px of both clips are cropped, so the text can be larger. The poster is 0.4 s before the end, where the outcome is visible.

```sh
V=taskx-presentation/presentation/figures/videos; B=taskx-presentation/presentation/figures/behavior_cloning
ffmpeg -i $V/h5_pinch_rollout.mp4 -i $V/h5_pinch_teacher.mp4 -filter_complex \
  "[0:v]scale=960:540,crop=960:480:0:60,pad=1028:480:0:0:black[a];[1:v]scale=960:540,crop=960:480:0:60,tpad=stop_mode=clone:stop_duration=1.52[b];[a][b]hstack=inputs=2,fps=25[v]" \
  -map "[v]" -an -c:v libx264 -crf 24 -preset slow -pix_fmt yuv420p -movflags +faststart $B/pinch_ppo_vs_astra.mp4
ffmpeg -ss 19.6 -i $B/pinch_ppo_vs_astra.mp4 -frames:v 1 $B/pinch_ppo_vs_astra_poster.png
```

`figures/behavior_cloning/pipeline.typ` (the pipeline drawing) and the motor chart on the third slide are drawn in
Typst, with no script. `sphere.png` is the frame at 2.55 s of `figures/videos/g2_sphere_teacher.mp4`.

**`bc_lineage_render.py`** renders the assets of `figures/bc_lineage/`, an animation of the 16-to-12-motor path.
**That animation is not in the deck** (Patrik would not include it; see `figures/bc_lineage/README.md` for why and
for the commands).

### More task videos, not on a slide (`figures/videos/`, Patrik)

Five more PoMDAR tasks, each as a PPO clip (`<task>_rollout.mp4`) and a clip of a scripted taskkit teacher
(`<task>_teacher.mp4`), all on the stock ORCA, 1920×1080, with a poster and a `.json` (run, result, camera) each.
They are there to pick from; no slide uses them yet.

| Task | `*_rollout.mp4` (PPO baseline, best of 8 learners and 8 seeds) | `*_teacher.mp4` |
|---|---|---|
| `g4_cylinder` | carries the stick over the socket, never inserts (0.78) | seated in 12 s; replica teacher of report v7 |
| `h1_scissors` | finishes in 1.1 s; **shown 4× slower** | six rail waves in 15 s; replica teacher of report v7 |
| `c4_fidget` | 0.8 knob revolutions in 20 s (0.27) | 1.8 revolutions (0.60; success would be 3); by GPT-6.3 Astra |
| `c1_thread` | bolt out in 16.7 s | bolt out in 18.7 s, one finger; by GPT-6.3 Astra |
| `v2_stick` | stops after two of seven platforms (0.39) | all seven platforms in 11 s; by GPT-6.3 Astra |

PPO checkpoints (Brev, `~/lschen_pomdar`): `twin_ports/jobs/Orca__{G4CylinderSmall,H1Scissors}__s1__port` (l7, l0),
`references/jobs/ref_Orca__C4Fidget__s11__b716dd7e` (l1), `ref_Orca__C1Thread__s1__e813630a` (l4),
`ref_Orca__V2Stick__s1__db429e6d__opt4mm` (l5, with its poses file); exported with `policy_rollout.py --export`.
The teachers ran in the stock `pomdar_sim` a15f9d3f through the taskkit (`pomdar_gpu`, `campaign/taskkit`); the three
Astra teachers were written for the stock hand in 12 to 20 minutes each, because the replica's teachers do not
finish on it. Cameras are fixed per task and chosen so the part that needs precision stays visible (socket, rings on
the rails, spinner lobes, bolt head, peg in the notches); the look-at point is set per task, which
`blender_hand_video.py` has no option for, so the camera values are in each clip's `.json` (`camera`).

## "What else we tried" (`figures/train_swap/`)

The slide swaps the evolution loop's Train step, one click per page: `step0.html` (PPO) … `step3.html` (LLM
controller), `step4.html` (the PPO vs Astra Pinch video, large), `step5.html` … `step8.html` (the video's last
frame, blurred; the evolved hand large with one more blue link and label per click). Each page starts on the previous page's end state and
animates to its own; the shared logic and the numbers are in `swap.js`, the look in `style.css`. `poster<k>.jpg` (the
PDF placeholders) are the pages opened with `?end`, screenshotted at 3200 × 1380 with a headless Chrome;
`pinch.mp4` / `pinch_poster.jpg` are copies of `figures/behavior_cloning/pinch_ppo_vs_astra*`.
`hand16.webp` … `hand12.webp` (clicks 5–9; RGBA, alpha from brightness, so they sit on the blurred video) are built by `scripts/train_swap_hands.py`
from Patrik's Blender renders in `figures/bc_lineage/still.webp`: the 16-motor hand `tree_93f4` plus the blue links of
the single-change renders `ring0`, `little0`, `fixed` and `pair0`. The last two come from the 13-motor geometry, so
their links are tinted on the 16-motor hand instead (colour map fitted on the first two). Run it from
`figures/bc_lineage/` with scipy, numpy and pillow: `python ../../scripts/train_swap_hands.py /tmp ../train_swap`.
The callout lines (pin, elbow, label height in `swap.js` `CALLS`) come from `scripts/train_swap_routes.py`, run the
same way: every line crosses only its own blue link, no other finger and no other line.

## `crazy_hands.py`: the "The craziest hands" slide

`figures/crazy_hands/index.html` shows every hand as a wall of tiles (the hands of the "best hands" slide plus the
renders in `figures/crazy_hands/renders/`), then nine unusual ones move out into a 3×3 grid with a name, what the hand
is and its fitness relative to ORCA. The nine and their captions are `PICKS` at the top of the script.

Four picks (`0ffd`, `52bb`, `320e`, `b820`) are creative-angle children of campaign
`20261209-1338-open_ideas_v1_fix_copy_c`, which ran on a separate supervisor and is not in the design tree. That
campaign's ORCA replica seed scores 1.50× ORCA, so none of its children on the slide beats its seed. There is no CAD
build of these hands or of Triad (`evolve` branch `lorenzo/triad`, `designs/triad-r6-e1c2/hand.xml`): their pictures
are the simulation model (capsules) in the cover's lights and materials, through the `--primitives` option of
`blender_hand_video.py turntable`:

```sh
S=taskx-presentation/presentation/scripts/blender_hand_video.py; D=taskx-presentation/presentation/figures/crazy_hands
python -I $S turntable <design>/2_design/model.xml /tmp/tt_0ffd --still --seconds 24 --fps 24 --primitives
blender -b -P $S -- render /tmp/tt_0ffd /tmp/still_0ffd.mp4 --width 640 --height 640 --samples 16 --frames 0:1
magick /tmp/still_0ffd.frames/f00000.png -resize 600x600 $D/renders/0ffd.png
# Triad: no --primitives (it has meshes), render with --elevation -55
uv run --with pillow python -I $P/scripts/crazy_hands.py $P/figures/best_hands $D     # from presentation/: paths without $P
```

Poster: the same Chrome call as for the best hands, on `figures/crazy_hands/index.html?static`, then `posters_to_jpg.py`.

## `embedding_pipeline.py` and `embedding_blender.py`: the two embedding backup slides

`content/05b_embedding_pipeline.typ` ("From hand to embedding", "How the encoder is trained") shows ORCA going through
the v2 Tree VAE (run `final_abde_v2_l64_g20/s0`). `figures/embedding_pipeline/orca.json` holds the real model outputs
(encoding, decoding, property prediction, z = mean), made on Brev by `taskx-astra-analysis/idea2/vae_v2/slide_pipeline_export.py`
(`enc` stage with torch, `geo` stage with mujoco + evolve).

- `embedding_pipeline.py` draws `tree.png` (joint types coloured as in the slide legend) and `latent.png` (the 64
  numbers): `uv run --no-project --with matplotlib python scripts/embedding_pipeline.py`.
- `embedding_blender.py` renders the three training pictures from ORCA's CAD build in the cover's materials. `export`
  writes the CAD at the zero pose in the design's frame (rigid fit of the CAD's digit bases and tips onto the spec's;
  residual 0.0 mm for ORCA); `render --mode tree|sdf|props` draws the tree rods, the palm's 5 × 5 × 4 SDF grid or the
  property boxes. Rendered on Brev's CPU worker (2026-12-14), then scaled to 900 px tall WebP:

```sh
W=/data/oliver/cad-render/emb; BL=~/lschen_pomdar/tools/blender-5.3.1-linux-x64/blender
/data/oliver/cad-render/evolve/.venv/bin/python -I embedding_blender.py export /data/oliver/cad-render/out/orca $W/obj --json orca.json
for m in tree sdf props; do
  env CUDA_VISIBLE_DEVICES= $BL -b -t 32 -P embedding_blender.py -- render $W/obj/hand.obj orca.json $W/$m.png --mode $m --samples 64 --device cpu
done
```

## Demo videos (`figures/demo/`, Andreas)

`content/03d_demo.typ` shows two phone recordings of the built hand (`sphere_good.MOV`, `pinch_good.MOV`, not in the
repo: 45 MB of HDR HEVC). They are tonemapped from HLG to SDR, scaled to 1280 × 720 and sped up 1.5×, without audio;
the poster is one frame from each clip:

```sh
VF="zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,scale=1280:720:flags=lanczos,setpts=PTS/1.5,fps=30"
ffmpeg -i sphere_good.MOV -map 0:v:0 -an -vf "$VF" -c:v libx264 -crf 26 -preset slow -movflags +faststart \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 figures/demo/sphere_demo.mp4   # same for pinch
ffmpeg -ss 5 -i figures/demo/sphere_demo.mp4 -frames:v 1 -q:v 3 figures/demo/sphere_demo_poster.jpg  # pinch: -ss 4
```
