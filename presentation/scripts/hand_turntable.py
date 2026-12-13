"""Seamless turntable video of a hand MJCF: the camera turns once around the hand while the hand plays
a fixed, scripted movement. Every motion is periodic in the loop, so the video loops perfectly.

    python -I hand_turntable.py <out.mp4> <hand.xml | design dir> [--meshdir DIR] [--seconds 12] [--fps 30]

The movement is defined from joint names and ranges only, so the same script runs on the ORCA and on
evolved designs (a design dir means <dir>/2_design/model.xml):
  - flexion joints curl toward the far end of their range; lateral joints (symmetric range, or a name
    with abd/spread/yaw/twist) spread the digits apart;
  - digits are found by name (thumb, index, middle, ring, little/pinky; other prefixes are kept as
    their own digit, ordered by position across the palm).
Choreography over one loop (phase 0..1): rest, a finger wave from the little finger to the thumb, a
fist, a spread, rest. The pose is set kinematically (no physics), joint couplings
(<equality><joint>) are applied, and dark materials are lightened so the hand reads on black.

Needs mujoco, numpy and ffmpeg on PATH. A hand file that is only an <include> fragment (pomdar_sim's
hand/orca_v1.xml) needs --meshdir pointing at the folder its mesh paths are relative to.
"""
from __future__ import annotations

import argparse
import math
import re
import subprocess
import tempfile
from pathlib import Path

import mujoco
import numpy as np

DIGIT_NAMES = ("thumb", "index", "middle", "ring", "little")
ALIASES = {"pinky": "little", "small": "little"}
LATERAL_KEYS = ("abd", "spread", "yaw", "twist", "lateral")

# --- Choreography: periodic windows over the loop phase ------------------------------------------

def bump(phase: float, centre: float, width: float) -> float:
    """Smooth 0..1..0 bump of total `width` around `centre`, wrapped so it is periodic in phase."""
    d = (phase - centre + 0.5) % 1.0 - 0.5
    if abs(d) >= width / 2:
        return 0.0
    return 0.5 * (1 + math.cos(2 * math.pi * d / width))


def plateau(phase: float, start: float, end: float, ramp: float) -> float:
    """0 -> 1 over `ramp` from `start`, hold, 1 -> 0 over `ramp` ending at `end` (periodic)."""
    def up(x):  # smoothstep 0..1
        x = min(max(x, 0.0), 1.0)
        return x * x * (3 - 2 * x)
    p = (phase - start) % 1.0
    span = (end - start) % 1.0
    if p > span:
        return 0.0
    return min(up(p / ramp), up((span - p) / ramp))


def choreography(phase: float, digits: list[str]) -> tuple[dict[str, float], float]:
    """Curl per digit (0 open, 1 closed) and spread (0..1) at `phase`."""
    curl = {d: 0.0 for d in digits}
    wave = [d for d in digits if d != "thumb"][::-1] + (["thumb"] if "thumb" in digits else [])
    for i, d in enumerate(wave):                       # finger wave, little -> thumb, 0.08..0.50
        curl[d] = max(curl[d], 0.85 * bump(phase, 0.14 + 0.065 * i, 0.16))
    fist = plateau(phase, 0.54, 0.74, 0.06)            # fist
    for d in digits:
        curl[d] = max(curl[d], (0.8 if d == "thumb" else 1.0) * fist)
    spread = plateau(phase, 0.78, 0.96, 0.05)          # spread, then back to rest at 1.0 == 0.0
    return curl, spread


# --- Hand model ------------------------------------------------------------------------------------

def load_spec(path: Path, meshdir: Path | None) -> mujoco.MjSpec:
    if path.is_dir():
        path = path / "2_design" / "model.xml"
    if meshdir is None:
        return mujoco.MjSpec.from_file(str(path))
    wrapper = (f'<mujoco><compiler angle="radian" meshdir="{meshdir.resolve()}" autolimits="true"/>'
               f'<include file="{path.resolve()}"/></mujoco>')
    with tempfile.NamedTemporaryFile("w", suffix=".xml", dir=path.parent, delete=False) as f:
        f.write(wrapper)
    try:
        return mujoco.MjSpec.from_file(f.name)
    finally:
        Path(f.name).unlink()


def digit_of(name: str) -> str | None:
    low = name.lower()
    for k, v in ALIASES.items():
        low = low.replace(k, v)
    for d in DIGIT_NAMES:
        if d in low:
            return d
    m = re.match(r"(?:root2)?([a-z]+\d*)_", low)
    return m.group(1) if m else None


class Hand:
    def __init__(self, model: mujoco.MjModel):
        self.m, self.d = model, mujoco.MjData(model)
        m = model
        self.joints = []          # (qpos adr, digit, kind, curled value, rest value)
        for j in range(m.njnt):
            if m.jnt_type[j] != mujoco.mjtJoint.mjJNT_HINGE:
                continue
            name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) or f"j{j}"
            digit = digit_of(name)
            if digit is None:
                continue
            lo, hi = m.jnt_range[j] if m.jnt_limited[j] else (-1.0, 1.0)
            rest = float(np.clip(0.0, lo, hi))
            symmetric = abs(lo + hi) < 0.3 * (hi - lo)
            lateral = any(k in name.lower() for k in LATERAL_KEYS) or symmetric
            far = hi if abs(hi) >= abs(lo) else lo
            self.joints.append([m.jnt_qposadr[j], digit, "lateral" if lateral else "flex", far, rest, lo, hi])
        self.digits = sorted({j[1] for j in self.joints},
                             key=lambda d: DIGIT_NAMES.index(d) if d in DIGIT_NAMES else 99)
        self.couplings = [(m.jnt_qposadr[m.eq_obj1id[e]], m.jnt_qposadr[m.eq_obj2id[e]], m.eq_data[e, :5].copy())
                          for e in range(m.neq) if m.eq_type[e] == mujoco.mjtEq.mjEQ_JOINT and m.eq_obj2id[e] >= 0]
        self.visible = [g for g in range(m.ngeom) if m.geom_rgba[g, 3] > 0 and m.geom_group[g] < 3]
        self.spread_amp: dict[int, float] = {}
        self._orient()
        self._spread_signs()

    def pose(self, curl: dict[str, float], spread: float) -> None:
        q = self.qrest.copy()
        for adr, digit, kind, far, rest, lo, hi in self.joints:
            if kind == "flex":
                q[adr] = rest + curl.get(digit, 0.0) * (far - rest)
            elif digit != "thumb":
                q[adr] = rest + spread * self.spread_amp.get(adr, 0.0)
        for a1, a2, c in self.couplings:
            x = q[a2]
            q[a1] = c[0] + c[1] * x + c[2] * x**2 + c[3] * x**3 + c[4] * x**4
        self.d.qpos[:] = q
        mujoco.mj_forward(self.m, self.d)

    def points(self) -> np.ndarray:
        """Corners of every visible geom's bounding box, in world coordinates."""
        signs = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], dtype=float)
        out = []
        for g in self.visible:
            centre, half = self.m.geom_aabb[g, :3], self.m.geom_aabb[g, 3:]
            local = centre + signs * half
            out.append(self.d.geom_xpos[g] + local @ self.d.geom_xmat[g].reshape(3, 3).T)
        return np.concatenate(out)

    def tips(self) -> dict[str, np.ndarray]:
        """Farthest geom of each digit from the hand's root."""
        root = self.d.xpos[1]
        out = {}
        for digit in self.digits:
            bodies = {self.m.jnt_bodyid[j] for j in range(self.m.njnt)
                      if self.m.jnt_type[j] == mujoco.mjtJoint.mjJNT_HINGE
                      and digit_of(mujoco.mj_id2name(self.m, mujoco.mjtObj.mjOBJ_JOINT, j) or "") == digit}
            sub = [g for g in self.visible if self._under(self.m.geom_bodyid[g], bodies)]
            if sub:
                pts = self.d.geom_xpos[sub]
                out[digit] = pts[np.argmax(np.linalg.norm(pts - root, axis=1))]
        return out

    def _under(self, body: int, roots: set[int]) -> bool:
        while body > 0:
            if body in roots:
                return True
            body = self.m.body_parentid[body]
        return False

    def _orient(self) -> None:
        """Turn the hand so its fingers point up (+z) and its palm faces -y (the camera at azimuth 90)."""
        m = self.m
        self.qrest = m.qpos0.copy()
        free = [j for j in range(m.njnt) if m.jnt_type[j] == mujoco.mjtJoint.mjJNT_FREE]
        self.d.qpos[:] = self.qrest
        mujoco.mj_forward(m, self.d)
        root = self.d.xpos[m.jnt_bodyid[free[0]]].copy() if free else self.d.xpos[1].copy()
        tips = self.tips()
        fingers = [p for d, p in tips.items() if d != "thumb"] or list(tips.values())
        up = np.mean(fingers, axis=0) - root
        up /= np.linalg.norm(up)
        self.pose({d: 1.0 for d in self.digits if d != "thumb"}, 0.0)   # curled fingers move toward the palm
        curled = [p for d, p in self.tips().items() if d != "thumb"] or list(self.tips().values())
        palm = np.mean(curled, axis=0) - np.mean(fingers, axis=0)
        palm -= palm.dot(up) * up
        palm = palm / np.linalg.norm(palm) if np.linalg.norm(palm) > 1e-6 else np.cross(up, [1, 0, 0])
        # rotation taking (palm, up) to (-y, +z)
        src = np.stack([palm, up, np.cross(palm, up)], axis=1)
        dst = np.stack([[0, -1, 0], [0, 0, 1], np.cross([0, -1, 0], [0, 0, 1])], axis=1)
        rot = dst @ src.T
        if free:
            adr = m.jnt_qposadr[free[0]]
            qcur = self.qrest[adr + 3:adr + 7].copy()
            qrot = np.zeros(4)
            mujoco.mju_mat2Quat(qrot, rot.flatten())
            qnew = np.zeros(4)
            mujoco.mju_mulQuat(qnew, qrot, qcur)
            self.qrest[adr + 3:adr + 7] = qnew
            self.qrest[adr:adr + 3] = rot @ self.qrest[adr:adr + 3]
        self.d.qpos[:] = self.qrest
        mujoco.mj_forward(m, self.d)

    def _spread_signs(self) -> None:
        """Lateral joints move each non-thumb digit away from the middle of the fingers."""
        self.spread_amp = {}
        base = self.qrest.copy()
        self.pose({}, 0.0)
        tips0 = self.tips()
        fingers = [d for d in tips0 if d != "thumb"]
        if not fingers:
            return
        centre = np.mean([tips0[d] for d in fingers], axis=0)
        for adr, digit, kind, far, rest, lo, hi in self.joints:
            if kind != "lateral" or digit == "thumb" or digit not in tips0:
                continue
            q = base.copy()
            q[adr] = rest + 0.05
            self.d.qpos[:] = q
            mujoco.mj_forward(self.m, self.d)
            moved = self.tips()[digit]
            away = np.linalg.norm((moved - centre)[:2]) - np.linalg.norm((tips0[digit] - centre)[:2])
            if abs(away) < 1e-5:      # the central finger stays put
                continue
            limit = hi if away > 0 else lo
            self.spread_amp[adr] = 0.7 * (limit - rest)
        self.d.qpos[:] = base
        mujoco.mj_forward(self.m, self.d)


# --- Rendering -------------------------------------------------------------------------------------

def build_model(spec: mujoco.MjSpec, width: int, height: int) -> mujoco.MjModel:
    spec.visual.global_.offwidth, spec.visual.global_.offheight = width, height
    spec.visual.quality.offsamples = 8
    spec.visual.headlight.ambient = [0.25, 0.25, 0.25]
    spec.visual.headlight.diffuse = [0.35, 0.35, 0.35]
    spec.visual.headlight.specular = [0.1, 0.1, 0.1]
    for name, pos, direction, diffuse in (("key", [1.0, -1.2, 1.4], [-1.0, 1.2, -1.4], 0.55),
                                          ("fill", [-1.2, -0.6, 0.4], [1.2, 0.6, -0.4], 0.25),
                                          ("rim", [0.0, 1.5, 1.0], [0.0, -1.5, -1.0], 0.45)):
        light = spec.worldbody.add_light(name=f"turntable_{name}", pos=pos, dir=direction)
        light.diffuse = [diffuse] * 3
        light.specular = [0.25] * 3
        light.castshadow = False
        light.type = mujoco.mjtLightType.mjLIGHT_DIRECTIONAL
    model = spec.compile()
    model.opt.gravity[:] = 0
    for arr in (model.geom_rgba, model.mat_rgba):       # very dark parts (ORCA is black) -> light grey
        dark = arr[:, :3].max(1) < 0.3
        arr[dark, :3] = 0.72
    model.mat_specular[:] = np.maximum(model.mat_specular, 0.3)
    model.mat_shininess[:] = np.maximum(model.mat_shininess, 0.4)
    return model


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("hand", type=Path)
    ap.add_argument("--meshdir", type=Path, help="mesh folder for an <include> fragment such as orca_v1.xml")
    ap.add_argument("--seconds", type=float, default=12.0, help="length of one loop (one camera turn)")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--elevation", type=float, default=-12.0)
    ap.add_argument("--zoom", type=float, default=1.3, help=">1 moves the camera closer")
    ap.add_argument("--still", action="store_true", help="hand does not move, camera only")
    a = ap.parse_args()

    model = build_model(load_spec(a.hand, a.meshdir), a.width, a.height)
    hand = Hand(model)
    print(f"digits {hand.digits}; joints: " + ", ".join(
        f"{mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, j)}" for j in range(model.njnt)
        if model.jnt_type[j] == mujoco.mjtJoint.mjJNT_HINGE and model.jnt_qposadr[j] in
        {x[0] for x in hand.joints if x[2] == 'lateral'}) + " lateral")

    # Frame the camera on every pose of the loop, so nothing leaves the picture.
    n = int(round(a.seconds * a.fps))
    pts = []
    for k in range(0, n, max(1, n // 60)):
        curl, spread = choreography(k / n, hand.digits)
        hand.pose({} if a.still else curl, 0.0 if a.still else spread)
        pts.append(hand.points())
    pts = np.concatenate(pts)
    centre = 0.5 * (pts.min(0) + pts.max(0))
    radius = np.linalg.norm(pts - centre, axis=1).max()
    fovy = model.vis.global_.fovy
    distance = 1.08 * radius / math.sin(math.radians(fovy / 2)) / a.zoom

    renderer = mujoco.Renderer(model, height=a.height, width=a.width)
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    cam.lookat[:] = centre
    cam.distance = distance
    opt = mujoco.MjvOption()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{a.width}x{a.height}", "-r", str(a.fps), "-i", "-",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "24", "-preset", "slow",
         "-movflags", "+faststart", str(a.out)], stdin=subprocess.PIPE)
    for k in range(n):                                   # frame n would equal frame 0: the loop is seamless
        phase = k / n
        curl, spread = choreography(phase, hand.digits)
        hand.pose({} if a.still else curl, 0.0 if a.still else spread)
        cam.azimuth = 90.0 + 360.0 * phase
        cam.elevation = a.elevation + 4.0 * math.sin(2 * math.pi * phase)
        renderer.update_scene(hand.d, camera=cam, scene_option=opt)
        ff.stdin.write(renderer.render().tobytes())
    ff.stdin.close()
    ff.wait()
    renderer.close()
    print(f"{a.out}: {n} frames, {a.seconds:g} s loop")


if __name__ == "__main__":
    main()
