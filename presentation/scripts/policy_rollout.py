"""Presentation video of a trained PoMDAR policy: black background, no floor, the hand drawn light grey.

    MUJOCO_GL=egl python policy_rollout.py <sim_dir> <checkpoint> <out.mp4> [--seeds 8] [--azimuth 135]

Runs the policy deterministically (actor mean) on held-out seeds 200000.. without rendering, keeps the seed
with the highest peak task progress, then replays that seed and renders it in real time (30 fps, 1920x1080).
Writes <out>.json with the per-seed scores and the chosen episode. <sim_dir> is the pomdar_sim/pomdar_gpu
checkout that knows the hand (as for trainlab's record_rollout.py, which this follows); run with `python -I`
from anywhere. Camera: a free camera framed on the hand and object at reset that follows the hand slowly.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sim_dir", type=Path)
    ap.add_argument("checkpoint", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--seeds", type=int, default=8, help="seeds to score; the best one is rendered")
    ap.add_argument("--seed", type=int, default=None, help="render this seed instead of scoring")
    ap.add_argument("--seed0", type=int, default=200000)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--azimuth", type=float, default=135.0)
    ap.add_argument("--elevation", type=float, default=-25.0)
    ap.add_argument("--distance", type=float, default=2.2, help="camera distance in hand sizes")
    ap.add_argument("--poses-file", type=Path, default=None)
    ap.add_argument("--export", type=Path, default=None,
                    help="instead of rendering: write a Blender export dir (blender_hand_video.py render)")
    a = ap.parse_args()

    ckpt_path, out = a.checkpoint.resolve(), a.out.resolve()
    if a.poses_file:
        os.environ["POMDAR_POSES_FILE"] = str(a.poses_file.resolve())
    sim = a.sim_dir.resolve()
    os.chdir(sim)
    sys.path.insert(0, str(sim))

    import mujoco
    import numpy as np
    import torch
    from ppo_continuous_action import Agent
    from visualize_agent import _Spec, build_env

    torch.set_num_threads(2)
    ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    env = build_env(ck["env_id"], ck.get("obs_rms_mean"), ck.get("obs_rms_var"), False, None,
                    ck.get("hand_observation", "baseline"), ck.get("environment_spec"))
    base = env.unwrapped
    net = Agent(_Spec(env))
    net.load_state_dict(ck["agent"])
    net.eval()
    m, d = base.model, base.data
    dt = float(base.dt)

    def act(obs):
        with torch.no_grad():
            return net.actor_mean(torch.tensor(obs, dtype=torch.float32).unsqueeze(0)).squeeze(0).numpy()

    def episode(seed, on_step=None):
        obs, info = env.reset(seed=seed)
        mujoco.mj_forward(m, d)
        if on_step:
            on_step(0, False)
        steps, peak, ret, succ, done = 0, 0.0, 0.0, None, False
        while not done:
            obs, rew, term, trunc, info = env.step(act(obs))
            steps += 1
            ret += float(rew)
            peak = max(peak, float(info.get("task_progress", 0.0)))
            if info.get("is_success") and succ is None:
                succ = steps
            done = bool(term or trunc)
            if on_step:
                on_step(steps, done)
        return {"seed": seed, "steps": steps, "seconds": round(steps * dt, 2), "return": round(ret, 3),
                "peak_task_progress": round(peak, 4),
                "final_task_progress": round(float(info.get("task_progress", 0.0)), 4),
                "success": succ is not None, "time_to_success_s": None if succ is None else round(succ * dt, 2),
                "terminated": bool(term)}

    # 1. Score the seeds, keep the best.
    scores = []
    if a.seed is None:
        for k in range(a.seeds):
            scores.append(episode(a.seed0 + k))
            print(f"seed {scores[-1]['seed']}: peak {scores[-1]['peak_task_progress']:.3f}", file=sys.stderr)
        seed = max(scores, key=lambda s: (s["success"], s["peak_task_progress"]))["seed"]
    else:
        seed = a.seed

    if a.export:
        export(a, m, d, base, episode, seed, scores, dt, ck, ckpt_path)
        env.close()
        return

    # 2. Look: hand mid grey (task fixtures are often white), table near black, floor and skybox off.
    hand = [int(g) for g in getattr(base, "_hand_geoms", ())]
    for g in hand:
        m.geom_matid[g] = -1
        m.geom_rgba[g] = [0.45, 0.47, 0.5, 1.0]
    for g in range(m.ngeom):
        body = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(m.geom_bodyid[g])) or ""
        if "table" in body.lower() and g not in hand:
            m.geom_matid[g] = -1
            m.geom_rgba[g, :3] = 0.08
    for g in range(m.ngeom):
        if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_PLANE:
            m.geom_rgba[g, 3] = 0.0
            m.geom_matid[g] = -1
    m.vis.global_.offwidth = max(int(m.vis.global_.offwidth), a.width)
    m.vis.global_.offheight = max(int(m.vis.global_.offheight), a.height)
    m.vis.quality.offsamples = 8
    m.vis.headlight.ambient[:] = 0.25
    m.vis.headlight.diffuse[:] = 0.5
    m.vis.rgba.haze[:] = [0, 0, 0, 1]
    m.vis.rgba.fog[:] = [0, 0, 0, 1]

    stride = max(1, round(1.0 / (dt * a.fps)))
    fps = max(1, round(1.0 / (dt * stride)))
    renderer = mujoco.Renderer(m, a.height, a.width)
    cam = mujoco.MjvCamera()
    cam.azimuth, cam.elevation = a.azimuth, a.elevation
    look = np.zeros(3)
    out.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:                                   # e.g. Brev: the binary that ships with imageio-ffmpeg
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    ff = subprocess.Popen(
        [ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{a.width}x{a.height}",
         "-r", str(fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "slow",
         "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)

    def frame(step, done):
        if step == 0:
            pts = np.asarray(d.geom_xpos[hand] if hand else d.xpos[1:])
            look[:] = pts.mean(0)
            cam.distance = max(0.3, a.distance * float(np.ptp(pts, 0).max()))
        elif hand:
            look[:] = 0.9 * look + 0.1 * d.geom_xpos[hand].mean(0)
        if step % stride and not done:
            return
        cam.lookat[:] = look
        renderer.update_scene(d, cam)
        renderer.scene.flags[mujoco.mjtRndFlag.mjRND_SKYBOX] = False
        renderer.scene.flags[mujoco.mjtRndFlag.mjRND_REFLECTION] = False
        renderer.scene.flags[mujoco.mjtRndFlag.mjRND_FOG] = False
        ff.stdin.write(renderer.render().tobytes())

    # 3. Replay the chosen seed and render it.
    shown = episode(seed, frame)
    ff.stdin.close()
    ff.wait()
    renderer.close()
    env.close()
    doc = {"checkpoint": str(ckpt_path), "env_id": ck["env_id"], "fps": fps, "dt": dt, "episode": shown,
           "scored_seeds": scores}
    out.with_suffix(".json").write_text(json.dumps(doc, indent=1))
    print(json.dumps(shown))


# ORCA meshes -> the cover's CAD materials: palm and finger shells pale, the rest graphite.
PALE = ("Carpals", "FingerTip", "ThumbTip", "IndexFinger", "MiddleFinger", "RingFinger", "PinkyFinger")


def export(a, m, d, base, episode, seed, scores, dt, ck, ckpt_path) -> None:
    """Replay `seed` and write parts.obj / anim.npz / meta.json for blender_hand_video.py render."""
    import mujoco
    import numpy as np

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from blender_hand_video import save_anim, write_parts

    hand = set(int(g) for g in getattr(base, "_hand_geoms", ()))
    geoms = [g for g in range(m.ngeom) if m.geom_rgba[g, 3] > 0 and m.geom_group[g] < 3
             and m.geom_type[g] not in (mujoco.mjtGeom.mjGEOM_PLANE, mujoco.mjtGeom.mjGEOM_HFIELD)
             and m.geom_bodyid[g] > 0]
    hand_bodies = {int(m.geom_bodyid[g]) for g in hand}

    def material_of(g):
        body = int(m.geom_bodyid[g])
        if g in hand or body in hand_bodies:
            mesh = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_MESH, m.geom_dataid[g]) or "" \
                if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH else ""
            return "cad_ASA" if any(k in mesh for k in PALE) else "cad_Graphite_PETG"
        name = (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, body) or "").lower()
        if "table" in name:
            return "scene_table"
        root = body
        moving = False
        while root > 0:  # any joint between the world and this body: the manipulated object
            moving |= m.body_jntnum[root] > 0
            root = m.body_parentid[root]
        if moving:
            return "cad_PETG"
        rgba = m.mat_rgba[m.geom_matid[g]] if m.geom_matid[g] >= 0 else m.geom_rgba[g]
        return "scene_fixture" if rgba[:3].mean() > 0.5 else "scene_dark"

    out = a.export.resolve()
    out.mkdir(parents=True, exist_ok=True)
    names = write_parts(out, m, geoms, material_of)
    hand_list = sorted(hand)
    pos, quat, cams = [], [], []
    bpos, bquat = [], []   # every body's pose, so blender_hand_video.py cadswap can put CAD parts on the hand
    look = np.zeros(3)
    state = {}
    fovy = float(m.vis.global_.fovy)

    def grab(step, done):
        if step == 0:
            pts = np.asarray(d.geom_xpos[hand_list] if hand_list else d.xpos[1:])
            look[:] = pts.mean(0)
            state["distance"] = max(0.3, a.distance * float(np.ptp(pts, 0).max()))
        elif hand_list:
            look[:] = 0.9 * look + 0.1 * d.geom_xpos[hand_list].mean(0)
        q = np.zeros((len(geoms), 4))
        for i, g in enumerate(geoms):
            mujoco.mju_mat2Quat(q[i], d.geom_xmat[g])
        pos.append(d.geom_xpos[geoms].copy())
        quat.append(q)
        bpos.append(d.xpos.copy())
        bquat.append(d.xquat.copy())
        cams.append([*look, state["distance"], a.azimuth, a.elevation, fovy])

    shown = episode(seed, grab)
    save_anim(out, pos, quat, cams, round(1.0 / dt, 3), names, env_id=ck["env_id"], checkpoint=str(ckpt_path),
              episode=shown, scored_seeds=scores, loop=False)
    hand_parts = [n for n, g in zip(names, geoms) if g in hand or int(m.geom_bodyid[g]) in hand_bodies]
    np.savez_compressed(out / "bodies.npz", pos=np.asarray(bpos, np.float32), quat=np.asarray(bquat, np.float32),
                        names=np.array([mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, b) or "" for b in range(m.nbody)]),
                        hand_parts=np.array(hand_parts), part_body=np.array(
                            [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(m.geom_bodyid[g])) or "" for g in geoms]))
    print(json.dumps(shown))


if __name__ == "__main__":
    main()
