"""Case-opening reel for the best hand: evolved hands slide past a centre line, clicking as each card
passes, slow down and stop on a gold "?" card, which opens on the best hand (3af4), turning slowly.

Everything is built and rendered in Blender (Cycles); the click track is synthesised here (no sampled
audio) and muxed in by ffmpeg. Inputs, all in the repo:
  figures/best_hands/data.json          the hands, their fitness × ORCA (sets each card's tier colour)
  figures/best_hands/renders/<id>.png   each hand's still (transparent PNG)
  figures/best_hands/obj/tt_<id>/       the best hand's Blender export (blender_hand_video.py turntable)

    blender -b -P taskx-presentation/presentation/scripts/case_opening.py -- \
      taskx-presentation/presentation/figures/case_opening/case_opening.mp4 [--samples 32] \
      [--width 1920 --height 1080] [--frames a:b]   # --frames: only those frames, no mp4
      [--audio-only]                                # only write the .wav

The timeline is the constants SPIN0 .. END below (seconds). Card tiers: < 1.2 × ORCA blue, < 1.5 purple, < 1.75 pink, else red.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRES = HERE.parent
HANDS = PRES / "figures/best_hands"
FONTS = PRES / "template/fonts"

BEST = "3af4"                # --best: the hand the gold card opens on (its data.json entry and obj/tt_<id>)
NEAR = ("ce76", "8662")      # --near: the runners-up either side of the gold card
FPS = 30
# timeline (s)
# The timeline follows the reference clip (REF_CLIP, from REF_START on, played from video time 0): its card
# clicks come in one cluster per card, and the strip passes a card edge at each cluster start (REF_CROSS), then
# crawls to a stop; the gold card opens on the clip's reveal hit.
REF_CLIP = HERE.parent / "figures/case_opening/ref_clip.wav"
REF_SHIFT = 1.25             # clip time - video time
REF_START = 1.52             # the clip's first click; the case sounds before it are cut
REF_CROSS = [4.668, 4.901, 5.204, 5.506, 5.948, 6.612]   # clip times of the last six card crossings
SPIN0, SPIN1 = 1.55 - REF_SHIFT, 7.02 - REF_SHIFT        # the strip slides, slows down, stops
HOLD1 = 7.47 - REF_SHIFT     # the gold card comes forward and spins (the clip's swell starts at 7.56)
OPEN1 = 7.87 - REF_SHIFT     # flash peaks here, on the clip's reveal hit
FLASH0, FLASH1 = 7.56 - REF_SHIFT, 8.30 - REF_SHIFT    # flash in, out
END = OPEN1 + 20.0           # the best hand turns for 20 s after the reveal

# card layout (metres; the hand export is in metres too)
W, H, GAP = 0.242, 0.181, 0.014
P = W + GAP
N_CARDS = 56
GOLD_I = 50                  # the gold card's index on the strip
START_I = 2                  # the card under the line at the start
LAND_DX = -0.2 * P           # the line stops this far right of the gold card's centre

TIERS = [  # (upper bound of × ORCA, bar colour (linear))
    (1.2, (0.014, 0.07, 1.00)),
    (1.5, (0.22, 0.015, 1.00)),
    (1.75, (0.80, 0.08, 0.80)),
    (9.9, (1.0, 0.018, 0.01)),
]
GOLD = (1.0, 0.62, 0.16)


def smooth(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def span(t: float, a: float, b: float) -> float:
    return min(max((t - a) / (b - a), 0.0), 1.0)


def strip_pos(t: float) -> float:
    """Strip coordinate under the centre line at time t: fast start, long slow ease-out."""
    # cubic Hermite through knots (time, cards from the start): fast start, the clip's last six card
    # crossings (edge j + 0.5 for the cards before the gold one), then a crawl to a stop on the gold card
    n = GOLD_I - START_I
    ts = [SPIN0] + [c - REF_SHIFT for c in REF_CROSS] + [SPIN1]
    ss = [0.0] + [n - 5.5 + k for k in range(6)] + [n + LAND_DX / P]
    sec = [(ss[i + 1] - ss[i]) / (ts[i + 1] - ts[i]) for i in range(len(ts) - 1)]
    m = [2 * sec[0] - sec[1]] + [2 / (1 / sec[i - 1] + 1 / sec[i]) for i in range(1, len(sec))] + [0.0]
    m[0] = min(m[0], 3 * sec[0])
    if t <= ts[0]:
        return START_I * P
    if t >= ts[-1]:
        return START_I * P + ss[-1] * P
    i = max(k for k in range(len(ts) - 1) if ts[k] <= t)
    h = ts[i + 1] - ts[i]
    u = (t - ts[i]) / h
    h00, h10, h01, h11 = 2*u**3 - 3*u**2 + 1, u**3 - 2*u**2 + u, -2*u**3 + 3*u**2, u**3 - u**2
    return START_I * P + P * (h00 * ss[i] + h10 * h * m[i] + h01 * ss[i + 1] + h11 * h * m[i + 1])


def tick_times() -> list[float]:
    """When a card edge crosses the centre line (one click each)."""
    out, prev = [], strip_pos(0)
    dt = 1 / 4000
    t = SPIN0
    while t <= SPIN1 + dt:
        s = strip_pos(t)
        if math.floor((s + P / 2) / P) > math.floor((prev + P / 2) / P):
            out.append(t)
        prev, t = s, t + dt
    return out


# --- audio (synthesised) ---------------------------------------------------------------------------

def write_audio(path: Path, rate: int = 48000) -> None:
    import wave

    if REF_CLIP.exists():   # the reference clip, from its first click, aligned to the video
        import numpy as np

        with wave.open(str(REF_CLIP)) as w:
            sr, ch = w.getframerate(), w.getnchannels()
            x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, ch)
        out = np.zeros((int(END * sr), 2), "<i2")
        clip = x[int(REF_START * sr):][:, :2] if ch >= 2 else np.repeat(x[int(REF_START * sr):], 2, 1)
        fade = int(0.004 * sr)
        clip = clip.astype(float)
        clip[:fade] *= np.linspace(0, 1, fade)[:, None]
        i0 = int((REF_START - REF_SHIFT) * sr)
        m = min(len(clip), len(out) - i0)
        out[i0:i0 + m] = clip[:m].astype("<i2")
        with wave.open(str(path), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(sr)
            w.writeframes(out.tobytes())
        print(f"{path}: reference clip from {REF_START} s")
        return

    import numpy as np

    n = int(END * rate)
    L, R = np.zeros(n), np.zeros(n)
    rng = np.random.default_rng(7)

    def add(sig, t, pan=0.0, gain=1.0):
        i = int(t * rate)
        m = min(len(sig), n - i)
        if m <= 0:
            return
        L[i:i + m] += sig[:m] * gain * (1 - pan) ** 0.5
        R[i:i + m] += sig[:m] * gain * (1 + pan) ** 0.5

    def env(dur, decay):
        tt = np.arange(int(dur * rate)) / rate
        return tt, np.exp(-tt / decay)

    # A sprung detent: dry attack, two short resonances and a quieter return.
    ticks = tick_times()
    for k, t in enumerate(ticks):
        tt, e = env(0.055, 0.006)
        f = 1260 * rng.uniform(0.98, 1.02)
        phase = 2*np.pi*f*tt
        noise = np.diff(rng.standard_normal(len(tt)), prepend=0)
        sig = (0.17 * noise * np.exp(-tt/0.0012)
               + 0.56 * np.sin(phase) * e
               + 0.33 * np.sin(2.42*phase) * np.exp(-tt/0.003)
               + 0.34 * np.sin(0.31*phase) * np.exp(-tt/0.009))
        add(sig, t, gain=0.65 + 0.18*k/len(ticks))
        add(sig, t + 0.009, gain=0.14)

    # Filtered air rush leading into a descending impact and a metallic chord.
    tt = np.arange(int((OPEN1-SPIN1)*rate))/rate
    hiss = np.convolve(rng.standard_normal(len(tt)), np.ones(14)/14, mode="same")
    add(hiss * (tt/(OPEN1-SPIN1))**2, SPIN1, gain=0.65)
    tt, e = env(3, 0.36)
    boom = np.sin(2*np.pi*(62*tt + 7*(1-np.exp(-tt/0.055)))) * e
    burst = rng.standard_normal(len(tt)) * np.exp(-tt/0.075)
    add(0.88*boom + 0.16*burst, OPEN1)
    for j, f in enumerate((329.63, 493.88, 659.26, 830.61, 1318.51)):
        tt, e = env(4.5, 0.85)
        bell = sum(a*np.sin(2*np.pi*f*m*tt)*e**m
                   for m, a in ((1, 1), (2.013, 0.38), (3.87, 0.14)))
        add(bell*np.minimum(tt/0.005, 1), OPEN1+0.026*j, pan=(-1)**j*0.42, gain=0.17)
    # a soft shimmer pad under the reveal
    tt = np.arange(int((END - OPEN1) * rate)) / rate
    pad = sum(np.sin(2 * np.pi * f * tt + 0.3 * np.sin(2 * np.pi * 5 * tt)) for f in (329.6, 415.3, 493.9, 659.3))
    shape = np.minimum(tt / 0.6, 1) * np.clip((END - OPEN1 - tt) / 1.5, 0, 1)
    add(pad * shape, OPEN1, gain=0.023)

    peak = max(np.abs(L).max(), np.abs(R).max())
    L, R = 0.78 * L / peak, 0.78 * R / peak
    data = (np.stack([L, R], 1) * 32767).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data.tobytes())
    print(f"{path}: {len(ticks)} clicks")


# --- scene ---------------------------------------------------------------------------------------

def emission_mat(bpy, name, colour, strength=1.0, alpha=False):
    """Flat emission; with alpha, a mix with transparent whose factor is node 'fade' (1 = visible)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "em"
    em.inputs["Color"].default_value = (*colour, 1)
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if alpha:
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.name = "fade"
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
    else:
        nt.links.new(em.outputs[0], out.inputs[0])
    return mat


def plane(bpy, name, w, h, loc, mat, parent=None):
    bpy.ops.mesh.primitive_plane_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = (w, h, 1)
    o.rotation_euler = (math.pi / 2, 0, 0)   # facing -y (the camera)
    o.location = loc
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def card_mat(bpy, name, img_path, tint):
    """Card face: grey-blue gradient tinted by the tier towards the bottom, the hand picture on top."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N, Lk = nt.nodes, nt.links
    uv = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    Lk.new(uv.outputs["UV"], sep.inputs[0])
    ramp = N.new("ShaderNodeValToRGB")
    Lk.new(sep.outputs["Y"], ramp.inputs[0])
    top = (0.145, 0.137, 0.175)
    low = tuple(0.017 + 0.28 * c for c in tint)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*low, 1)
    ramp.color_ramp.elements[1].position = 0.46
    ramp.color_ramp.elements[1].color = (*top, 1)
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    Lk.new(ramp.outputs["Color"], mix.inputs[6])
    if img_path:
        mapping = N.new("ShaderNodeMapping")
        # square picture centred a little above the card's middle, as tall as 0.98 of the card
        k = 1 / 0.98
        mapping.inputs["Scale"].default_value = (k * W / H, k, 1)
        mapping.inputs["Location"].default_value = (0.5 - 0.5 * k * W / H, 0.5 - 0.5 * k - 0.02 * k, 0)
        Lk.new(uv.outputs["UV"], mapping.inputs[0])
        tex = N.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(img_path), check_existing=True)
        tex.extension = "CLIP"
        Lk.new(mapping.outputs[0], tex.inputs[0])
        Lk.new(tex.outputs["Alpha"], mix.inputs[0])
        Lk.new(tex.outputs["Color"], mix.inputs[7])
    else:
        mix.inputs[0].default_value = 0
    em = N.new("ShaderNodeEmission")
    em.name = "em"
    Lk.new(mix.outputs[2], em.inputs["Color"])
    out = N.new("ShaderNodeOutputMaterial")
    Lk.new(em.outputs[0], out.inputs[0])
    return mat


def gold_mat(bpy, name, rgb=(1.0, 0.66, 0.22), rough=0.25):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = rough
    return mat


def build_emblem(bpy, parent, font_bold):
    """Laurel wreath around a gold coin with a '?', facing -y, centred on the parent."""
    from mathutils import Euler

    gold = gold_mat(bpy, "gold")
    pale = gold_mat(bpy, "gold_pale", (1.0, 0.86, 0.55), 0.3)
    pb = pale.node_tree.nodes["Principled BSDF"]
    pb.inputs["Metallic"].default_value = 0.3
    pb.inputs["Emission Color"].default_value = (1.0, 0.85, 0.5, 1)
    pb.inputs["Emission Strength"].default_value = 0.6
    objs = []
    bpy.ops.mesh.primitive_torus_add(major_radius=0.040, minor_radius=0.0055, major_segments=96, minor_segments=24)
    ring = bpy.context.active_object
    ring.rotation_euler = (math.pi / 2, 0, 0)
    ring.data.materials.append(gold)
    objs.append(ring)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.036, depth=0.004, vertices=96)
    disc = bpy.context.active_object
    disc.rotation_euler = (math.pi / 2, 0, 0)
    disc.data.materials.append(gold_mat(bpy, "gold_disc", (1.0, 0.72, 0.30), 0.35))
    objs.append(disc)
    # beads on the ring
    for k in range(28):
        a = 2 * math.pi * k / 28
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0032, segments=12, ring_count=8,
                                             location=(0.047 * math.cos(a), -0.001, 0.047 * math.sin(a)))
        b = bpy.context.active_object
        b.data.materials.append(gold)
        objs.append(b)
    txt = bpy.data.curves.new("q", "FONT")
    txt.body = "?"
    txt.font = font_bold
    txt.size = 0.058
    txt.extrude = 0.003
    txt.bevel_depth = 0.0008
    txt.align_x, txt.align_y = "CENTER", "CENTER"
    q = bpy.data.objects.new("q", txt)
    bpy.context.scene.collection.objects.link(q)
    q.rotation_euler = (math.pi / 2, 0, 0)
    q.location = (0, -0.006, -0.001)
    q.data.materials.append(pale)
    objs.append(q)
    # laurel: leaves along an arc on each side, tips pointing up
    for side in (-1, 1):
        for k in range(9):
            a = math.radians(-115 + 15.5 * k)           # from below to the top, on the right side
            r = 0.066
            for off, sz, fan in ((0.009, 1.0, -0.5), (-0.009, 0.85, 0.5)):
                rr = r + off
                x, z = rr * math.cos(a), rr * math.sin(a)
                bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=16, ring_count=10)
                leaf = bpy.context.active_object
                s = sz * (1.0 - 0.035 * k)
                leaf.scale = (0.0045 * s, 0.0016, 0.0125 * s)
                # long axis (local z) along the arc's upward tangent, outer leaves fanned out, inner in
                leaf.rotation_euler = Euler((0, -side * (a + fan), 0))
                leaf.location = (side * x, 0.0, z)
                leaf.data.materials.append(gold)
                objs.append(leaf)
        # stem
        bpy.ops.mesh.primitive_torus_add(major_radius=0.066, minor_radius=0.0018, major_segments=64,
                                         minor_segments=8)
        stem = bpy.context.active_object
        stem.rotation_euler = (math.pi / 2, 0, 0)
        stem.data.materials.append(gold)
        # keep only the arc on this side between -120 and +20 degrees
        mesh = stem.data
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(mesh)
        drop = []
        for v in bm.verts:
            ang = math.degrees(math.atan2(v.co.y, side * v.co.x))  # local y is world z after the rotation
            if not (-120 <= ang <= 15):
                drop.append(v)
        bmesh.ops.delete(bm, geom=drop, context="VERTS")
        bm.to_mesh(mesh)
        bm.free()
        objs.append(stem)
    for o in objs:
        o.parent = parent
    return objs


def text_obj(bpy, name, body, font, size, loc, colour, strength=1.0):
    c = bpy.data.curves.new(name, "FONT")
    c.body = body
    c.font = font
    c.size = size
    c.align_x, c.align_y = "CENTER", "CENTER"
    o = bpy.data.objects.new(name, c)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (math.pi / 2, 0, 0)
    o.location = loc
    o.data.materials.append(emission_mat(bpy, name + "_m", colour, strength, alpha=True))
    return o


def set_fade(obj, v):
    for slot in obj.material_slots:
        n = slot.material.node_tree.nodes.get("fade")
        if n:
            n.inputs[0].default_value = min(max(v, 0.0), 1.0)


def build(width, height, samples, device="gpu"):
    import bpy
    import numpy as np
    from mathutils import Quaternion, Vector

    sys.path.insert(0, str(HERE))
    from lineage_cover import MATERIALS, styled_material

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    font_bold = bpy.data.fonts.load(str(FONTS / "InterDisplay-Bold.ttf"))
    font_semi = bpy.data.fonts.load(str(FONTS / "Inter-SemiBold.ttf"))
    font_reg = bpy.data.fonts.load(str(FONTS / "Inter-Medium.ttf"))

    # camera: at -y looking +y, narrow lens so the strip reads flat
    D = 1.05
    cam_data = bpy.data.cameras.new("cam")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.angle_y = math.radians(30)
    cam_data.clip_start = 0.01
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (0, -D, 0)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    scene.camera = cam
    view_h = 2 * D * math.tan(math.radians(15))

    # world: black to the camera, a warm studio environment for reflections (gold, the hand)
    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    wn = world.node_tree.nodes
    wl = world.node_tree.links
    bg_cam = wn["Background"]
    bg_cam.inputs["Color"].default_value = (0, 0, 0, 1)
    bg_env = wn.new("ShaderNodeBackground")
    bg_env.name = "env"
    coord = wn.new("ShaderNodeTexCoord")
    sepz = wn.new("ShaderNodeSeparateXYZ")
    wl.new(coord.outputs["Generated"], sepz.inputs[0])
    envramp = wn.new("ShaderNodeValToRGB")
    wl.new(sepz.outputs["Z"], envramp.inputs[0])
    envramp.color_ramp.elements[0].color = (0.05, 0.04, 0.03, 1)
    envramp.color_ramp.elements[0].position = 0.45
    envramp.color_ramp.elements[1].color = (1.0, 0.92, 0.80, 1)
    envramp.color_ramp.elements[1].position = 0.75
    wl.new(envramp.outputs["Color"], bg_env.inputs["Color"])
    bg_env.inputs["Strength"].default_value = 1.2
    lp = wn.new("ShaderNodeLightPath")
    wmix = wn.new("ShaderNodeMixShader")
    wl.new(lp.outputs["Is Camera Ray"], wmix.inputs[0])
    wl.new(bg_env.outputs[0], wmix.inputs[1])
    wl.new(bg_cam.outputs[0], wmix.inputs[2])
    wl.new(wmix.outputs[0], wn["World Output"].inputs["Surface"])
    scene.world = world

    # background: dark blue-grey disc fading to black (the case window)
    bgm = bpy.data.materials.new("bg")
    bgm.use_nodes = True
    nt = bgm.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    gr = nt.nodes.new("ShaderNodeTexGradient")
    gr.gradient_type = "SPHERICAL"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.25, 1.25, 1.25)
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    nt.links.new(mp.outputs[0], gr.inputs[0])
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (0, 0, 0, 1)
    rp.color_ramp.elements[1].color = (0.035, 0.04, 0.055, 1)
    rp.color_ramp.elements[1].position = 0.6
    nt.links.new(gr.outputs[0], rp.inputs[0])
    bem = nt.nodes.new("ShaderNodeEmission")
    bem.name = "em"
    nt.links.new(rp.outputs[0], bem.inputs[0])
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bem.outputs[0], o.inputs[0])
    bg = plane(bpy, "bg", 1.0, 1.0, (0, 0.45, 0), bgm)
    bg.scale = (2.4, 2.4, 1)

    # rays behind the reveal: angle bands times a radial fall-off
    rm = bpy.data.materials.new("rays")
    rm.use_nodes = True
    nt = rm.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    rad = nt.nodes.new("ShaderNodeTexGradient")
    rad.gradient_type = "RADIAL"
    nt.links.new(tc.outputs["Object"], rad.inputs[0])
    m2x = nt.nodes.new("ShaderNodeMapping")
    m2x.inputs["Scale"].default_value = (2, 2, 2)
    nt.links.new(tc.outputs["Object"], m2x.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 2 * math.pi * 12
    nt.links.new(rad.outputs["Fac"], mul.inputs[0])
    sn = nt.nodes.new("ShaderNodeMath")
    sn.operation = "SINE"
    nt.links.new(mul.outputs[0], sn.inputs[0])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "MAXIMUM"
    pw.inputs[1].default_value = 0.0
    nt.links.new(sn.outputs[0], pw.inputs[0])
    sph = nt.nodes.new("ShaderNodeTexGradient")
    sph.gradient_type = "SPHERICAL"
    nt.links.new(m2x.outputs[0], sph.inputs[0])
    fall = nt.nodes.new("ShaderNodeMath")
    fall.operation = "POWER"
    fall.inputs[1].default_value = 2.2
    nt.links.new(sph.outputs["Fac"], fall.inputs[0])
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(pw.outputs[0], m2.inputs[0])
    nt.links.new(fall.outputs[0], m2.inputs[1])
    glow = nt.nodes.new("ShaderNodeMath")
    glow.operation = "MULTIPLY_ADD"
    glow.inputs[1].default_value = 0.5
    nt.links.new(fall.outputs[0], glow.inputs[0])
    nt.links.new(m2.outputs[0], glow.inputs[2])
    rem = nt.nodes.new("ShaderNodeEmission")
    rem.name = "em"
    rem.inputs["Color"].default_value = (*GOLD, 1)
    nt.links.new(glow.outputs[0], rem.inputs["Strength"])
    strength = nt.nodes.new("ShaderNodeMath")
    strength.name = "level"
    strength.operation = "MULTIPLY"
    strength.inputs[1].default_value = 0.0
    nt.links.new(glow.outputs[0], strength.inputs[0])
    nt.links.new(strength.outputs[0], rem.inputs["Strength"])
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(rem.outputs[0], o.inputs[0])
    rays = plane(bpy, "rays", 1.0, 1.0, (0, 0.30, 0), rm)
    rays.scale = (3.2, 3.2, 1)

    # cards
    hands = json.loads((HANDS / "data.json").read_text())["hands"]
    pool = [h for h in hands if h["short"] != BEST and (HANDS / "renders" / f"{h['short']}.png").exists()]
    by_short = {h["short"]: h for h in pool}
    rng = random.Random(3)
    # weights: mostly the commoner tiers, as in a real case
    weights = [5.0 if h["vs_orca"] < 1.2 else 3.0 if h["vs_orca"] < 1.5 else 1.4 if h["vs_orca"] < 1.75 else 0.5
               for h in pool]
    seq = rng.choices(pool, weights, k=N_CARDS)
    seq[GOLD_I - 1], seq[GOLD_I + 1] = by_short[NEAR[0]], by_short[NEAR[1]]   # near misses either side

    for i in range(1, N_CARDS):
        if i in (GOLD_I - 1, GOLD_I, GOLD_I + 1):
            continue
        while seq[i] in seq[max(0, i-3):i] or (i == GOLD_I-2 and seq[i] == seq[i+1]):
            seq[i] = rng.choices(pool, weights)[0]

    def tier(v):
        return next(c for ub, c in TIERS if v < ub)

    strip = bpy.data.objects.new("strip", None)
    scene.collection.objects.link(strip)
    bar_mats = {}
    card_mats = []
    for i, h in enumerate(seq):
        if i == GOLD_I:
            continue
        c = tier(h["vs_orca"])
        m = card_mat(bpy, f"card{i}", HANDS / "renders" / f"{h['short']}.png", c)
        card_mats.append(m)
        plane(bpy, f"card{i}", W, H, (i * P, 0, 0), m, strip)
        if c not in bar_mats:
            bar_mats[c] = emission_mat(bpy, f"bar{len(bar_mats)}", c, 2.5)
            card_mats.append(bar_mats[c])
        plane(bpy, f"bar{i}", W, 0.008, (i * P, -0.001, -H / 2 + 0.004), bar_mats[c], strip)

    gold = bpy.data.objects.new("gold", None)
    scene.collection.objects.link(gold)
    gold.parent = strip
    gold.location = (GOLD_I * P, 0, 0)
    gface = bpy.data.materials.new("gold_face")
    gface.use_nodes = True
    nt = gface.node_tree
    nt.nodes.clear()
    uv = nt.nodes.new("ShaderNodeTexCoord")
    sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sp.inputs[0])
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (0.62, 0.40, 0.07, 1)
    rp.color_ramp.elements[1].color = (0.145, 0.137, 0.175, 1)
    rp.color_ramp.elements[1].position = 0.52
    nt.links.new(sp.outputs["Y"], rp.inputs[0])
    gem = nt.nodes.new("ShaderNodeEmission")
    gem.name = "em"
    nt.links.new(rp.outputs[0], gem.inputs[0])
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(gem.outputs[0], o.inputs[0])
    card_mats.append(gface)
    plane(bpy, "gold_face", W, H, (0, 0, 0), gface, gold)
    gbar = emission_mat(bpy, "gold_bar", GOLD, 3.0)
    card_mats.append(gbar)
    plane(bpy, "gold_bar", W, 0.008, (0, -0.001, -H / 2 + 0.004), gbar, gold)
    emblem = bpy.data.objects.new("emblem", None)
    scene.collection.objects.link(emblem)
    emblem.parent = gold
    emblem.location = (0, -0.012, 0.004)
    emblem.scale = (1.09, 1.09, 1.09)
    emblem_parts = build_emblem(bpy, emblem, font_bold)
    # gold halo behind the gold card
    halo_m = bpy.data.materials.new("halo")
    halo_m.use_nodes = True
    nt = halo_m.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    gr = nt.nodes.new("ShaderNodeTexGradient")
    gr.gradient_type = "SPHERICAL"
    hm = nt.nodes.new("ShaderNodeMapping")
    hm.inputs["Scale"].default_value = (2, 2, 2)
    nt.links.new(tc.outputs["Object"], hm.inputs[0])
    nt.links.new(hm.outputs[0], gr.inputs[0])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.5
    nt.links.new(gr.outputs[0], pw.inputs[0])
    lv = nt.nodes.new("ShaderNodeMath")
    lv.name = "level"
    lv.operation = "MULTIPLY"
    lv.inputs[1].default_value = 0.0
    nt.links.new(pw.outputs[0], lv.inputs[0])
    hem = nt.nodes.new("ShaderNodeEmission")
    hem.inputs["Color"].default_value = (*GOLD, 1)
    nt.links.new(lv.outputs[0], hem.inputs["Strength"])
    # additive: emission on top of whatever is behind
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(hem.outputs[0], add.inputs[0])
    nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], add.inputs[1])
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(add.outputs[0], o.inputs[0])
    halo = plane(bpy, "halo", 1, 1, (0, 0.02, 0), halo_m, gold)
    halo.scale = (0.75, 0.75, 1)

    # Soft-focus ribbed equipment case. Bake the signed-distance shapes once into
    # Blender float images, in screen coordinates measured in frame heights.
    y, x = np.mgrid[-0.5:0.5:512j, -1:1:1024j]
    radius = np.hypot(x, y)

    def screen_texture(name, rgb, depth, transparent=False):
        pixels = np.ones((*x.shape, 4), dtype=np.float32)
        pixels[:, :, :3] = rgb
        img = bpy.data.images.new(name, width=x.shape[1], height=x.shape[0], float_buffer=True)
        img.pixels.foreach_set(pixels.ravel())
        mat = emission_mat(bpy, name, (1, 1, 1))
        tree = mat.node_tree
        tex = tree.nodes.new("ShaderNodeTexImage")
        tex.image = img
        shader = tree.nodes.new("ShaderNodeBsdfTransparent") if transparent else tree.nodes["em"]
        tree.links.new(tex.outputs[0], shader.inputs[0])
        if transparent:
            tree.links.new(shader.outputs[0], tree.nodes.get("Material Output").inputs[0])
        h = view_h * (D + depth) / D
        ob = plane(bpy, name, 2*h, h, (0, depth, 0), mat)
        ob.visible_camera = True
        ob.visible_glossy = ob.visible_diffuse = ob.visible_shadow = False
        return ob

    u, v = x + 0.055*y, y + 0.045*x
    backdrop = np.array([0.053, 0.069, 0.098]) * (1 + y[..., None])

    def panel(cx, cy, w, h, colour, blur=0.016):
        d = np.maximum(abs(u-cx)-w/2, abs(v-cy)-h/2)
        mask = (0.5 - 0.5*np.tanh(d/blur))[..., None]
        backdrop[:] += mask * (colour - backdrop)

    panel(0, -0.43, 2.2, 0.33, (0.115, 0.11, 0.108))
    panel(0, -0.35, 1.03, 0.09, (0.014, 0.016, 0.022), 0.04)
    panel(0, 0.04, 0.83, 0.74, (0.26, 0.125, 0.014))
    panel(0, 0.04, 0.76, 0.67, (0.14, 0.062, 0.009))
    panel(0, 0.17, 0.72, 0.34, (0.32, 0.155, 0.012), 0.04)
    for side in (-1, 1):
        for offset in (0.22, 0.31, 0.37):
            panel(side*offset, -0.16, 0.041, 0.35, (0.36, 0.175, 0.017))
        panel(side*0.26, 0.39, 0.1, 0.055, (0.025, 0.022, 0.019))
    panel(0, -0.205, 0.21, 0.17, (0.044, 0.036, 0.027))
    panel(0, -0.187, 0.125, 0.09, (0.46, 0.31, 0.096))
    case = screen_texture("Case", backdrop * 0.66, 0.32)
    transmission = (0.68 - 0.32*np.tanh((radius-0.455)/0.003)) * np.exp(-2.0*radius**2)
    lens = screen_texture("Aperture", transmission[..., None], -0.06, True)

    # centre line
    line_m = emission_mat(bpy, "line", (1.0, 0.78, 0.018), 1.8, alpha=True)
    line = plane(bpy, "line", 0.0032, H * 0.982, (0, -0.02, 0), line_m)

    # sparks for the burst
    spark_m = emission_mat(bpy, "spark", (1.0, 0.8, 0.4), 12.0, alpha=True)
    sparks = []
    srng = random.Random(11)
    for k in range(70):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=1, subdivisions=1)
        s = bpy.context.active_object
        s.data.materials.append(spark_m)
        a = srng.uniform(0, 2 * math.pi)
        speed = srng.uniform(0.25, 0.75)
        size = srng.uniform(0.0015, 0.004)
        sparks.append((s, a, speed, size, srng.uniform(-0.2, 0.05)))

    # flash in front of the camera
    flash_m = emission_mat(bpy, "flash", (1.0, 0.88, 0.62), 3.0, alpha=True)
    flash = plane(bpy, "flash", 1.2, 0.8, (0, -D + 0.1, 0), flash_m)

    # the best hand
    src = HANDS / f"obj/tt_{BEST}"
    meta = json.loads((src / "meta.json").read_text())
    anim = np.load(src / "anim.npz")
    hpos, hquat, hcam = anim["pos"], anim["quat"], anim["cam"]
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=str(src / "parts.obj"), forward_axis="Y", up_axis="Z")
    by_name = {o.name.split(".")[0]: o for o in set(bpy.data.objects) - before if o.type == "MESH"}
    hobjs = [by_name[p] for p in meta["parts"]]
    cache = {}
    root = bpy.data.objects.new("hand_root", None)
    scene.collection.objects.link(root)
    for o in hobjs:
        o.rotation_mode = "QUATERNION"
        o.parent = root
        for slot in o.material_slots:
            key = slot.material.name.split(".")[0] if slot.material else "cad_ASA"
            if key not in cache:
                cache[key] = styled_material(bpy, key if key in MATERIALS else "cad_ASA", 1.0)
            slot.material = cache[key]
    bpy.ops.object.select_all(action="DESELECT")
    for o in hobjs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = hobjs[0]
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    # size: the hand's height over the whole turn, from part origins plus margin -> 58 % of the view
    centre = hcam[0][:3]
    rel = hpos - centre
    hand_h = (rel[..., 2].max() - rel[..., 2].min()) * 1.15
    hand_scale = 0.56 * view_h / hand_h
    root.rotation_euler = (math.radians(10), 0, 0)
    root.location = (0, 0, -0.012)

    def pose_hand(k):
        for o, p, q in zip(hobjs, rel[k], hquat[k]):
            o.location = Vector(p.tolist())
            o.rotation_quaternion = Quaternion(q.tolist())

    # the cover's lights around the camera, for the hand and the gold
    s = D * 0.9
    lights = []

    def area(name, xyz, energy, size, colour=(1, 1, 1)):
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.size, light.color = energy, size, colour
        ob = bpy.data.objects.new(name, light)
        x, y, z = xyz
        ob.location = Vector((x * s, y * s, z * s))
        ob.rotation_euler = (Vector((0, 0, 0)) - ob.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(ob)
        lights.append((ob, energy))
    area("key", (-0.5, -0.9, 1.0), 60 * s * s, 0.6 * s)
    area("fill", (0.7, -0.8, 0.3), 15 * s * s, 0.8 * s, (0.9, 0.95, 1.0))
    area("rim_l", (-0.6, 0.8, 0.6), 45 * s * s, 0.4 * s, (0.85, 0.9, 1.0))
    area("rim_r", (0.6, 0.8, 0.6), 45 * s * s, 0.4 * s, (1.0, 0.95, 0.9))

    # captions
    best = next(h for h in hands if h["short"] == BEST)
    banner = plane(bpy, "Nameplate", 0.55, 0.083, (0, -0.045, -0.204),
                   emission_mat(bpy, "Slate", (0.019, 0.022, 0.032)))
    rule = plane(bpy, "Trim", 0.55, 0.003, (0, -0.046, -0.163),
                 emission_mat(bpy, "Amber", GOLD, 1.5))
    title = text_obj(bpy, "title", "LEGENDARY HAND", font_bold, 0.021, (0, -0.05, -0.187), GOLD, 1.6)
    title.data.space_character = 1.15
    sub = text_obj(bpy, "sub", f"{BEST}   ·   {best['model']}   ·   {best['vs_orca']:.2f}× ORCA", font_semi, 0.021,
                   (0, -0.05, -0.22), (0.92, 0.94, 1.0))
    root.location.z = 0.035

    # render settings
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.use_persistent_data = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in () if device == "cpu" else ("OPTIX", "CUDA", "METAL"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
        except TypeError:
            continue
        gpus = [dev for dev in prefs.devices if dev.type == backend]
        if gpus:
            for dev in prefs.devices:
                dev.use = dev.type == backend
            scene.cycles.device = "GPU"
            print("Cycles on", backend, [dev.name for dev in gpus])
            break
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.fps = FPS

    def hide(obs, v):
        for ob in obs:
            ob.hide_render = v

    card_objs = [o for o in bpy.data.objects if o.name.startswith(("card", "bar"))]
    gold_objs = [o for o in bpy.data.objects if o.name.startswith(("gold_face", "gold_bar", "halo"))] + emblem_parts

    def apply(t):
        # strip
        strip.location.x = -strip_pos(t)
        landed = span(t, SPIN1, SPIN1 + 0.5)
        opening = span(t, HOLD1, OPEN1)
        e = opening ** 2.2
        reveal = t >= OPEN1
        dim = 1 - 0.52 * smooth(landed)
        dim *= 1 - smooth(span(t, HOLD1, HOLD1 + 0.6))
        for m in card_mats:
            em = m.node_tree.nodes["em"]
            base = 1.65 if m.name.startswith("bar") else 1.0
            if m.name in ("gold_face", "gold_bar"):
                pulse = 0.5 + 0.5 * math.sin(2 * math.pi * 1.6 * (t - SPIN1)) if t > SPIN1 else 0.0
                em.inputs["Strength"].default_value = (3.0 if m.name == "gold_bar" else 1.0) * (1 + 0.45 * smooth(landed) * pulse)
            else:
                em.inputs["Strength"].default_value = base * dim
        # gold card comes forward to the centre and the coin spins
        dx = strip_pos(t) - GOLD_I * P
        gold.location = (GOLD_I * P + e * dx, -0.32 * e, 0.0)
        gold.scale = [1 + 0.25 * e] * 3
        emblem.rotation_euler = (0, 0, math.pi * opening ** 2.6)
        halo.material_slots[0].material.node_tree.nodes["level"].inputs[1].default_value = (
            2.5 * smooth(landed) * (0.7 + 0.3 * math.sin(2 * math.pi * 1.6 * (t - SPIN1))) + 10 * e)
        set_fade(line, 1 - smooth(span(t, HOLD1, HOLD1 + 0.4)))
        # flash
        if t < OPEN1:
            fl = span(t, FLASH0, OPEN1) ** 2.0
        else:
            fl = 1 - smooth(span(t, OPEN1, FLASH1)) ** 0.7
        set_fade(flash, fl)
        # what is visible
        hide(card_objs + gold_objs, reveal)
        hide([line], reveal or t > HOLD1 + 0.4)
        hide(hobjs, not reveal)
        hide([rays, banner, rule], not reveal)
        hide([case, lens], reveal)
        # sparks fly out from the centre after the open
        ts = t - OPEN1
        for sp, a, speed, size, z in sparks:
            sp.hide_render = not (0 <= ts <= 2.0)
            r = speed * (1 - math.exp(-ts * 2.2)) * 0.55
            sp.location = (r * math.cos(a), -0.25 + z * 0.2, r * math.sin(a) - 0.15 * ts * ts * 0.3)
            sp.scale = [size * max(1 - ts / 2.0, 0.0)] * 3
        set_fade(sparks[0][0], 1.0)
        # world reflections: bright for the gold, low for the hand (its own lights do the work)
        world.node_tree.nodes["env"].inputs["Strength"].default_value = 0.25 if reveal else 1.2
        for ob, en in lights:
            ob.data.energy = en * (1.0 if reveal else 0.6)
        # hand: grows in, turns slowly
        if reveal:
            g = smooth(span(t, OPEN1, OPEN1 + 1.4))
            root.scale = [hand_scale * (0.82 + 0.18 * g)] * 3
            k = int(round(len(hpos) - 70 + (t - OPEN1) * meta["fps"] * 1.15)) % len(hpos)
            pose_hand(k)
            rays.rotation_euler = (math.pi / 2, 0.12 * (t - OPEN1), 0)
            rays.material_slots[0].material.node_tree.nodes["level"].inputs[1].default_value = (
                0.058 * smooth(span(t, OPEN1, OPEN1 + 1.0)) * (0.85 + 0.15 * math.sin(2 * math.pi * 0.4 * t)))
        set_fade(title, smooth(span(t, OPEN1 + 0.12, OPEN1 + 0.5)) if reveal else 0)
        set_fade(sub, smooth(span(t, OPEN1 + 0.22, OPEN1 + 0.65)) if reveal else 0)
        hide([title, sub], not reveal)
        title.scale = [1 + 0.08 * (1 - smooth(span(t, OPEN1 + 0.12, OPEN1 + 0.5)))] * 3

    return scene, apply


def encode(frames: Path, wav: Path, out: Path) -> None:
    ffmpeg = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-framerate", str(FPS), "-pattern_type", "glob",
                    "-i", str(frames / "f*.png"), "-i", str(wav), "-c:v", "libx264", "-crf", "24",
                    "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", str(out)], check=True)
    print(out)


def main():
    global BEST, NEAR
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out", type=Path)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--frames", help="a:b: render only these frames (no mp4)")
    ap.add_argument("--audio-only", action="store_true")
    ap.add_argument("--device", choices=("gpu", "cpu"), default="gpu",
                    help="cpu: never touch a GPU (Brev's CPU worker; also set CUDA_VISIBLE_DEVICES=)")
    ap.add_argument("--encode-only", action="store_true",
                    help="only mux the frames already in <out>.frames (e.g. after rendering in chunks with --frames)")
    ap.add_argument("--best", default=BEST, help="short id of the revealed hand (default %(default)s)")
    ap.add_argument("--near", default=",".join(NEAR), help="the two runners-up beside the gold card, a,b")
    a = ap.parse_args(argv)
    BEST, NEAR = a.best, tuple(a.near.split(","))
    out = a.out.resolve()
    wav = out.with_suffix(".wav")
    write_audio(wav)
    if a.audio_only:
        return
    import bpy

    if a.encode_only:
        encode(out.with_suffix(".frames"), wav, out)
        return
    scene, apply = build(a.width, a.height, a.samples, a.device)
    n = int(round(END * FPS))
    lo, hi = (int(x) for x in a.frames.split(":")) if a.frames else (0, n)
    tmp = out.with_suffix(".frames")
    tmp.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for f in range(lo, hi):
        apply(f / FPS)
        scene.render.filepath = str(tmp / f"f{f:05d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"frame {f + 1}/{n} {time.time() - t0:.1f} s", flush=True)
    if (lo, hi) == (0, n):
        encode(tmp, wav, out)


if __name__ == "__main__":
    main()
