// What else we tried: the evolution loop with its Train step swapped. Included from slides.typ after the demo; the
// full behaviour-cloning slides (02c_behavior_cloning.typ) are in the appendix.
// OWNER: Oliver. About 1 minute. Nine clicks, one HTML page each (figures/train_swap/step<k>.html, logic in swap.js):
// PPO, MPPI planner, world model, LLM controller (Evolver lights up too: one agent), then the PPO vs Astra Pinch
// video large with the catch (score depends on which controller Astra writes); clicks 6-9
// blur the video, bring in Patrik's evolved hand and turn its links blue one motor at a time, with a label each (16 -> 12 motors at level fitness, 02c_behavior_cloning.typ).
// Each page starts where the previous one ended.
// Sources:
// - PPO 45 min vs Astra 5 min (9x): 02c_behavior_cloning.typ, H5 Pinch.
// - MPPI: outputs/evolve-mppi-fitness-pilot/report/index.html (5.6x less GPU time than PPO); lower task scores and
//   rho <= 0.4 vs PPO on four commercial hands: outputs/mppi-100x/W4.md "Gate results" and FABLE_LEAD.md section 1.
// - World model: pomdar_gpu origin/lorenzo/supermimic twin/supermimic/README.md (2.9x on the C4 spinner; a free
//   sphere in the grasp 64% off after one step); origin/wmrl-ft twin/results/WMRL.md (H5 fails in the shared model).
// - LLM controller ranking: pomdar_gpu origin/patrik/taskkit-evolve campaign/taskkit_evolve/README.md (one hand's
//   fitness moves 0.07 to 0.34 between independently written controller sets: ranks hands, but not perfectly).
// - Video: figures/behavior_cloning/pinch_ppo_vs_astra.mp4 (copied to figures/train_swap/pinch.mp4).
#import "../template/template.typ": *

#slide[
  = #only("1-4")[What else we tried]#only("5-")[LLM as controller]

  #speaker-notes(
    "Click 1: PPO is what we use: 8 PPO policies per task, about 45 minutes per task on the GPU. So we tried to swap the training step. "
    + "Click 2: First a sampling planner, MPPI: no training, 5.6 times less GPU time. But it ranks the hands differently from PPO. "
    + "Click 3: Then a learned world model: the policy learns inside a model of the simulator, 2.9 times faster on the spinner. But contacts break it: with a sphere in the grasp the model is 64% off after one step. "
    + "Click 4: Then we let the LLM write the controller itself: 5 minutes per task, and it solves tasks PPO can't. Now the same agent designs the hand and writes its controller. "
    + "Click 5: Here on Pinch: PPO after 45 minutes stalls, Astra's controller finishes. The catch: the score depends on which controller Astra writes; rewriting the controllers for the same hand moves its fitness by 0.07 to 0.34, more than the 0.02 steps. The fix in progress: several controllers per task, keep the best. "
    + "Clicks 6 to 9: the video blurs and Patrik's hand comes in. Evolution already runs with this scorer: his tree went from 16 to 12 motors at the same score (1.02 to 1.07, ORCA = 1), one motor coupled or fixed per step, all five fingers kept. One motor per click, its links in blue. 6: ring finger, one motor bends both joints. 7: little finger, the outer joint follows the knuckle. 8: ring side joint, now a fixed mount. 9: middle knuckle, bends with the ring knuckle. Ends on 12 motors, same score. "
  )

  #let fonts = (path("../figures/train_swap/Inter-Regular.ttf"), path("../figures/train_swap/Inter-SemiBold.ttf"))
  #let shared = (path("../figures/train_swap/swap.js"), path("../figures/train_swap/style.css"), ..fonts)
  #block(height: 1fr, width: 100%, layout(size => {
    for k in range(9) {
      only(k + 1, media(
        path("../figures/train_swap/step" + str(k) + ".html"),
        name: "train_swap_" + str(k) + ".html",
        assets: if k < 4 { shared } else {
          (..shared, path(if k == 4 { "../figures/train_swap/pinch.mp4" } else { "../figures/train_swap/pinch_poster.jpg" }),
           ..range(16 - calc.max(0, k - 4), 17).filter(n => k >= 5).map(n => path("../figures/train_swap/hand" + str(n) + ".webp")))
        },
        placeholder: image("../figures/train_swap/poster" + str(k) + ".jpg", width: 100%, height: 100%, fit: "contain"),
        controls: false,
        autoplay: true,
        duration: if k == 4 { 21 } else { 1.5 },  // 4: the Pinch video; 5-8: one blue link per click
        loop: false,
        width: size.width,
        height: size.height,
      ))
    }
  }))
]
