"""Hand videos rendered in Blender in the cover's style (lineage_cover.py: CAD materials, Cycles, rim lights).

Two steps, like lineage_cover.py. Run them from the folder that holds the `taskx-presentation` checkout.

1. Export (any Python with mujoco and numpy, e.g. evolve/.venv): a folder with
     parts.obj   every visible part once, in its own frame, `usemtl` = its material name
     anim.npz    per frame: each part's world position and quaternion, and the camera
     meta.json   fps, frame count, part names
   from one of
     turntable <cad dir | model.xml> <out dir> [--seconds 12] [--fps 30] [--still] [--meshdir DIR]
         the scripted loop of hand_turntable.py on a CAD build (model_cad.xml from
         `python -m evolve.design.build.cad`) or on the real ORCA (pomdar_sim/hand/orca_v1.xml, an
         <include> fragment: --meshdir pomdar_sim/assets; its meshes get the cover's materials by name,
         as in policy_rollout.py); the hand turns, the camera and lights stay put, so the video loops
         seamlessly.
   (Policy rollouts are exported by policy_rollout.py --export, which writes the same three files.)

       evolve/.venv/bin/python -I taskx-presentation/presentation/scripts/blender_hand_video.py \
         turntable taskx-presentation/presentation/figures/lineage/cad/cdf3 <out dir>

2. Render (Blender, Cycles): frames on a transparent background, then ffmpeg puts them on black and
   encodes an H.264 mp4.

       blender -b -P taskx-presentation/presentation/scripts/blender_hand_video.py -- render \
         <export dir> <out.mp4> [--width 1920] [--height 1080] [--samples 48] [--frames 0:360]
         [--orbit 60] [--azimuth 0] [--elevation 0] [--zoom 1]

Materials come from lineage_cover.py (MATERIALS, styled_material at finish 1), so the videos and the
cover share colours. Part materials that are not CAD materials (task scenes) use SCENE_MATERIALS below.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent

# --- 1. Export (mujoco) ----------------------------------------------------------------------------


def geom_mesh(m, g):
    """Vertices (in the geom's frame) and triangles of geom `g`: its mesh, or a tessellated primitive."""
    import mujoco
    import numpy as np

    t, size = m.geom_type[g], m.geom_size[g]
    if t == mujoco.mjtGeom.mjGEOM_MESH:
        mesh = m.geom_dataid[g]
        v0, nv = m.mesh_vertadr[mesh], m.mesh_vertnum[mesh]
        f0, nf = m.mesh_faceadr[mesh], m.mesh_facenum[mesh]
        return m.mesh_vert[v0:v0 + nv], m.mesh_face[f0:f0 + nf]
    if t == mujoco.mjtGeom.mjGEOM_BOX:
        v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * size
        f = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1),
             (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
        return v, np.array(f)
    # sphere, ellipsoid, capsule, cylinder: a UV sphere stretched along z (two hemispheres for capsules)
    nu, nv = 48, 24
    verts, faces = [], []
    for i in range(nv + 1):
        th = math.pi * i / nv
        for j in range(nu):
            ph = 2 * math.pi * j / nu
            x, y, z = math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)
            if t == mujoco.mjtGeom.mjGEOM_SPHERE:
                verts.append((size[0] * x, size[0] * y, size[0] * z))
            elif t == mujoco.mjtGeom.mjGEOM_ELLIPSOID:
                verts.append((size[0] * x, size[1] * y, size[2] * z))
            elif t == mujoco.mjtGeom.mjGEOM_CAPSULE:
                verts.append((size[0] * x, size[0] * y, size[0] * z + (size[1] if i <= nv // 2 else -size[1])))
            else:  # cylinder: flat caps
                r = size[0] if 0 < i < nv else 0.0
                verts.append((r * math.cos(ph), r * math.sin(ph), size[1] if i <= nv // 2 else -size[1]))
    for i in range(nv):
        for j in range(nu):
            a, b = i * nu + j, i * nu + (j + 1) % nu
            faces += [(a, a + nu, b + nu), (a, b + nu, b)]
    return np.array(verts, float), np.array(faces)


def write_parts(out: Path, m, geoms: list[int], material_of) -> list[str]:
    """One OBJ object per geom, vertices in the geom's own frame."""
    names = []
    with (out / "parts.obj").open("w") as f:
        f.write("mtllib parts.mtl\n")
        base = 1
        for g in geoms:
            verts, faces = geom_mesh(m, g)
            name = f"p{len(names):04d}"
            names.append(name)
            f.write(f"o {name}\nusemtl {material_of(g)}\n")
            f.writelines(f"v {x:.6f} {y:.6f} {z:.6f}\n" for x, y, z in verts)
            f.writelines(f"f {i + base} {j + base} {k + base}\n" for i, j, k in faces)
            base += len(verts)
    mats = sorted({material_of(g) for g in geoms})
    (out / "parts.mtl").write_text("".join(f"newmtl {n}\nKd 0.8 0.8 0.8\n" for n in mats))
    return names


def save_anim(out: Path, pos, quat, cams, fps: float, names: list[str], **meta) -> None:
    import numpy as np

    np.savez_compressed(out / "anim.npz", pos=np.asarray(pos, np.float32), quat=np.asarray(quat, np.float32),
                        cam=np.asarray(cams, np.float32))
    (out / "meta.json").write_text(json.dumps({"fps": fps, "frames": len(pos), "parts": names, **meta}, indent=1))
    print(f"{out}: {len(names)} parts, {len(pos)} frames at {fps:g} fps")


def turntable(src: Path, out: Path, seconds: float, fps: int, still: bool, zoom: float, elevation: float,
              meshdir: Path | None = None, primitives: bool = False) -> None:
    import mujoco
    import numpy as np

    sys.path.insert(0, str(HERE))
    from hand_turntable import Hand, choreography, load_spec
    from policy_rollout import PALE

    path = src / "model_cad.xml" if src.is_dir() else src
    m = load_spec(path, meshdir).compile() if meshdir else mujoco.MjModel.from_xml_path(str(path))
    m.opt.gravity[:] = 0
    hand = Hand(m)
    geoms = [g for g in range(m.ngeom) if m.geom_group[g] == 1 and m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH
             and m.geom_dataid[g] >= 0]
    if not geoms:  # not a CAD build: every visible mesh
        geoms = [g for g in hand.visible if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH]
    if primitives:  # a sim model with no CAD build: its capsules and boxes too (links pale, palm graphite)
        geoms = list(hand.visible)
    out.mkdir(parents=True, exist_ok=True)
    def material_of(g):
        mat = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_MATERIAL, m.geom_matid[g]) or ""
        if mat.startswith("cad_"):
            return mat
        if primitives:
            name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or ""
            return "cad_Graphite_PETG" if name.startswith(("palm", "mount")) else "cad_ASA"
        # not a CAD build (the real ORCA): palm and finger shells pale, the rest graphite, as in the rollouts
        mesh = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_MESH, m.geom_dataid[g]) or ""
        return "cad_ASA" if any(k in mesh for k in PALE) else "cad_Graphite_PETG"
    names = write_parts(out, m, geoms, material_of)

    n = int(round(seconds * fps))
    poses = []
    for k in range(n):
        curl, spread = choreography(k / n, hand.digits)
        hand.pose({} if still else curl, 0.0 if still else spread)
        poses.append((hand.d.geom_xpos[geoms].copy(), hand.d.geom_xmat[geoms].copy(), hand.points()))
    pts = np.concatenate([p[2] for p in poses])
    centre = 0.5 * (pts.min(0) + pts.max(0))
    # The hand turns once about the vertical through the centre; the camera stays at azimuth 90.
    radius = np.linalg.norm((pts - centre)[:, :2], axis=1).max()
    height = pts[:, 2].max() - pts[:, 2].min()
    fovy = 45.0
    distance = 1.08 * math.hypot(radius, height / 2) / math.sin(math.radians(fovy / 2)) / zoom
    pos, quat, cams = [], [], []
    for k, (xpos, xmat, _) in enumerate(poses):
        a = 2 * math.pi * k / n
        rot = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        p = (xpos - centre) @ rot.T + centre
        q = np.zeros((len(geoms), 4))
        for i, mat in enumerate(xmat):
            mujoco.mju_mat2Quat(q[i], (rot @ mat.reshape(3, 3)).flatten())
        pos.append(p)
        quat.append(q)
        el = elevation + 4.0 * math.sin(a)
        cams.append([*centre, distance, 90.0, el, fovy])
    save_anim(out, pos, quat, cams, fps, names, source=str(path), loop=True, still=still)


def cadswap(src: Path, cad: Path, out: Path) -> None:
    """A rollout export of an evolved hand (whose sim model is capsules and boxes) -> the same export with the hand
    drawn from its CAD build: each CAD part rides on the sim body of the same name (the CAD build and the sim model
    come from the same spec, so their bodies match). Parts on bodies without CAD parts are kept as they are.
    Needs the export's bodies.npz (policy_rollout.py --export writes it)."""
    import mujoco
    import numpy as np

    path = cad / "model_cad.xml" if cad.is_dir() else cad
    m = mujoco.MjModel.from_xml_path(str(path))
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    geoms = [g for g in range(m.ngeom) if m.geom_group[g] == 1 and m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH
             and m.geom_dataid[g] >= 0]
    body_of = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(m.geom_bodyid[g])) for g in geoms]
    rel = []  # each CAD part's pose in its body's frame
    for g in geoms:
        b = int(m.geom_bodyid[g])
        rb = d.xmat[b].reshape(3, 3)
        qb_inv = np.zeros(4)
        mujoco.mju_negQuat(qb_inv, d.xquat[b])
        qg = np.zeros(4)
        mujoco.mju_mat2Quat(qg, d.geom_xmat[g])
        qr = np.zeros(4)
        mujoco.mju_mulQuat(qr, qb_inv, qg)
        rel.append((rb.T @ (d.geom_xpos[g] - d.xpos[b]), qr))

    meta = json.loads((src / "meta.json").read_text())
    anim = np.load(src / "anim.npz")
    bodies = np.load(src / "bodies.npz")
    bnames = list(bodies["names"])
    missing = sorted({b for b in body_of if b not in bnames})
    if missing:
        raise SystemExit(f"CAD bodies not in the sim model: {missing}")
    cad_bodies = set(body_of)
    part_body = list(bodies["part_body"])
    hand_parts = set(bodies["hand_parts"])
    keep = [i for i, n in enumerate(meta["parts"]) if not (n in hand_parts and part_body[i] in cad_bodies)]
    print(f"{src}: {len(meta['parts']) - len(keep)} sim hand parts replaced by {len(geoms)} CAD parts")

    # OBJ: the kept parts copied over, then the CAD parts
    objs, cur, verts = {}, None, []
    for line in (src / "parts.obj").read_text().splitlines():
        if line.startswith("o "):
            cur = line[2:].strip()
            objs[cur] = {"mtl": None, "v": [], "f": []}
        elif line.startswith("usemtl ") and cur:
            objs[cur]["mtl"] = line[7:].strip()
        elif line.startswith("v "):
            verts.append(line)
            objs[cur]["v"].append(len(verts))
        elif line.startswith("f ") and cur:
            objs[cur]["f"].append([int(x.split("/")[0]) for x in line.split()[1:]])
    out.mkdir(parents=True, exist_ok=True)
    names, mats = [], set()
    material_of = lambda g: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_MATERIAL, m.geom_matid[g]) or "cad_ASA"
    with (out / "parts.obj").open("w") as f:
        f.write("mtllib parts.mtl\n")
        base = 1
        for i in keep:
            o = objs[meta["parts"][i]]
            name = f"p{len(names):04d}"
            names.append(name)
            mats.add(o["mtl"])
            f.write(f"o {name}\nusemtl {o['mtl']}\n")
            f.writelines(verts[k - 1] + "\n" for k in o["v"])
            off = o["v"][0] - base
            f.writelines("f " + " ".join(str(k - off) for k in tri) + "\n" for tri in o["f"])
            base += len(o["v"])
        for g in geoms:
            v, fc = geom_mesh(m, g)
            name = f"p{len(names):04d}"
            names.append(name)
            mats.add(material_of(g))
            f.write(f"o {name}\nusemtl {material_of(g)}\n")
            f.writelines(f"v {x:.6f} {y:.6f} {z:.6f}\n" for x, y, z in v)
            f.writelines(f"f {i + base} {j + base} {k + base}\n" for i, j, k in fc)
            base += len(v)
    (out / "parts.mtl").write_text("".join(f"newmtl {n}\nKd 0.8 0.8 0.8\n" for n in sorted(mats)))

    bidx = [bnames.index(b) for b in body_of]
    pos, quat = [], []
    for k in range(len(anim["pos"])):
        p = [anim["pos"][k][i] for i in keep]
        q = [anim["quat"][k][i] for i in keep]
        for (rp, rq), b in zip(rel, bidx):
            bp, bq = bodies["pos"][k][b].astype(float), bodies["quat"][k][b].astype(float)
            rb = np.zeros(9)
            mujoco.mju_quat2Mat(rb, bq)
            p.append(bp + rb.reshape(3, 3) @ rp)
            qq = np.zeros(4)
            mujoco.mju_mulQuat(qq, bq, rq)
            q.append(qq)
        pos.append(p)
        quat.append(q)
    extra = {k: v for k, v in meta.items() if k not in ("fps", "frames", "parts")}
    save_anim(out, pos, quat, anim["cam"], meta["fps"], names, **extra, cad=str(path))


# --- 2. Render (Blender) ---------------------------------------------------------------------------

# Task scenes (policy rollouts): name -> (base colour (linear), roughness, metallic, coat)
SCENE_MATERIALS = {
    "scene_fixture": ((0.50, 0.50, 0.49), 0.5, 0.0, 0.0),   # white printed fixtures
    "scene_object": ((0.70, 0.36, 0.08), 0.45, 0.0, 0.2),   # the manipulated object, the one accent
    "scene_dark": ((0.035, 0.037, 0.042), 0.6, 0.0, 0.0),   # plates and dark parts
    "scene_table": ((0.003, 0.003, 0.0035), 0.9, 0.0, 0.0),  # table top, barely visible
}


def scene_material(bpy, name: str):
    rgb, rough, metal, coat = SCENE_MATERIALS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Coat Weight"].default_value = coat
    return mat


def camera_pose(c):
    """MuJoCo free camera (lookat, distance, azimuth, elevation) -> Blender location and rotation."""
    from mathutils import Vector

    lookat, dist, az, el = Vector(c[:3]), float(c[3]), math.radians(c[4]), math.radians(c[5])
    forward = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    loc = lookat - dist * forward
    return loc, forward.to_track_quat("-Z", "Y")


def render(src: Path, out: Path, width: int, height: int, samples: int, frames: str | None, device: str,
           orbit: float = 0.0, azimuth: float = 0.0, elevation: float = 0.0, zoom: float = 1.0) -> None:
    import bpy
    import numpy as np
    from mathutils import Quaternion, Vector

    sys.path.insert(0, str(HERE))
    from lineage_cover import MATERIALS, styled_material

    meta = json.loads((src / "meta.json").read_text())
    anim = np.load(src / "anim.npz")
    pos, quat, cams = anim["pos"], anim["quat"], anim["cam"].copy()
    n = len(pos)
    # Camera changes on top of the exported camera: fixed offsets, and a pan of `orbit` degrees of azimuth
    # spread evenly over the whole clip (eased in and out), so the camera moves around the hand while it plays.
    t = np.linspace(0.0, 1.0, n)
    ease = 0.5 - 0.5 * np.cos(np.pi * t)
    cams[:, 4] += azimuth + orbit * ease
    cams[:, 5] += elevation
    cams[:, 3] /= zoom
    lo, hi = (int(x) for x in frames.split(":")) if frames else (0, n)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.wm.obj_import(filepath=str(src / "parts.obj"), forward_axis="Y", up_axis="Z")
    by_name = {o.name.split(".")[0]: o for o in bpy.data.objects if o.type == "MESH"}
    objs = [by_name[p] for p in meta["parts"]]
    cache = {}
    for o in objs:
        o.rotation_mode = "QUATERNION"
        for slot in o.material_slots:
            key = slot.material.name.split(".")[0] if slot.material else "cad_ASA"
            if key not in cache:
                cache[key] = (scene_material(bpy, key) if key in SCENE_MATERIALS
                              else styled_material(bpy, key if key in MATERIALS else "cad_ASA", 1.0))
            slot.material = cache[key]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))

    cam_data = bpy.data.cameras.new("cam")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.angle_y = math.radians(float(cams[0][6]))
    cam_data.clip_start = 0.005
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # The cover's four area lights, placed in the camera's frame so the lighting follows the view.
    # Cover layout (camera at -y looking +y, size s): x right, y into the screen, z up.
    s = float(cams[0][3]) * 0.9
    def area(name, xyz, energy, size, colour=(1, 1, 1)):
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.size, light.color = energy, size, colour
        obj = bpy.data.objects.new(name, light)
        x, y, z = xyz
        obj.location = Vector((x * s, z * s, -(y * s + float(cams[0][3]))))
        target = Vector((0, 0, -float(cams[0][3])))
        obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()
        obj.parent = cam
        scene.collection.objects.link(obj)
    area("key", (-0.5, -0.9, 1.0), 60 * s * s, 0.6 * s)
    area("fill", (0.7, -0.8, 0.3), 15 * s * s, 0.8 * s, (0.9, 0.95, 1.0))
    area("rim_l", (-0.6, 0.8, 0.6), 45 * s * s, 0.4 * s, (0.85, 0.9, 1.0))
    area("rim_r", (0.6, 0.8, 0.6), 45 * s * s, 0.4 * s, (1.0, 0.95, 0.9))

    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.02, 0.025, 1)
    scene.world = world
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.use_persistent_data = True       # keep the scene on the GPU between frames
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in () if device == "cpu" else ("OPTIX", "CUDA", "METAL"):  # NVIDIA or Apple; else CPU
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
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    tmp = out.with_suffix(".frames")
    tmp.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for k in range(lo, hi):
        for o, p, q in zip(objs, pos[k], quat[k]):
            o.location = Vector(p.tolist())
            o.rotation_quaternion = Quaternion(q.tolist())
        cam.location, rot = camera_pose(cams[k])
        cam.rotation_mode = "QUATERNION"
        cam.rotation_quaternion = rot
        scene.render.filepath = str((tmp / f"f{k:05d}.png").resolve())
        bpy.ops.render.render(write_still=True)
        print(f"frame {k + 1}/{n} {time.time() - t0:.1f} s", flush=True)
    if (lo, hi) == (0, n):
        encode(tmp, out, meta["fps"])


def encode(frames: Path, out: Path, fps: float) -> None:
    """PNG frames (transparent) -> mp4 on black."""
    ffmpeg = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-framerate", f"{fps:g}", "-pattern_type", "glob",
                    "-i", str(frames / "f*.png"), "-filter_complex",
                    f"color=black:s=16x16:r={fps:g}[bg];[bg][0:v]scale2ref[bg][fg];[bg][fg]overlay=shortest=1,setsar=1,format=yuv420p",
                    "-c:v", "libx264", "-crf", "24", "-preset", "slow", "-movflags", "+faststart", str(out)],
                   check=True)
    print(out)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    tt = sub.add_parser("turntable", help="scripted loop of a CAD hand -> export dir (mujoco)")
    tt.add_argument("src", type=Path)
    tt.add_argument("out", type=Path)
    tt.add_argument("--seconds", type=float, default=12.0)
    tt.add_argument("--fps", type=int, default=30)
    tt.add_argument("--still", action="store_true")
    tt.add_argument("--zoom", type=float, default=1.3)
    tt.add_argument("--elevation", type=float, default=-12.0)
    tt.add_argument("--meshdir", type=Path, help="mesh folder for an <include> fragment such as orca_v1.xml")
    tt.add_argument("--primitives", action="store_true",
                    help="a sim model.xml without a CAD build: export its primitive geoms too")
    rd = sub.add_parser("render", help="export dir -> mp4 (inside Blender)")
    rd.add_argument("src", type=Path)
    rd.add_argument("out", type=Path)
    rd.add_argument("--width", type=int, default=1920)
    rd.add_argument("--height", type=int, default=1080)
    rd.add_argument("--samples", type=int, default=24)
    rd.add_argument("--frames", help="a:b, render only these frames (no mp4)")
    rd.add_argument("--device", choices=("gpu", "cpu"), default="gpu",
                    help="cpu: never touch a GPU (e.g. Brev's CPU worker; also set CUDA_VISIBLE_DEVICES=)")
    rd.add_argument("--orbit", type=float, default=0.0,
                    help="pan the camera this many degrees around the hand over the clip (e.g. 60)")
    rd.add_argument("--azimuth", type=float, default=0.0, help="add to the exported camera azimuth (deg)")
    rd.add_argument("--elevation", type=float, default=0.0, help="add to the exported camera elevation (deg)")
    rd.add_argument("--zoom", type=float, default=1.0, help=">1 moves the camera closer")
    cs = sub.add_parser("cadswap", help="rollout export of an evolved hand -> same with its CAD parts (mujoco)")
    cs.add_argument("src", type=Path)
    cs.add_argument("cad", type=Path, help="CAD build dir (model_cad.xml) of the same design")
    cs.add_argument("out", type=Path)
    ec = sub.add_parser("encode", help="frames dir -> mp4 on black")
    ec.add_argument("frames", type=Path)
    ec.add_argument("out", type=Path)
    ec.add_argument("--fps", type=float, default=30)
    a = ap.parse_args(argv)
    if a.cmd == "turntable":
        turntable(a.src, a.out, a.seconds, a.fps, a.still, a.zoom, a.elevation, a.meshdir, a.primitives)
    elif a.cmd == "cadswap":
        cadswap(a.src, a.cad, a.out)
    elif a.cmd == "render":
        render(a.src, a.out, a.width, a.height, a.samples, a.frames, a.device, a.orbit, a.azimuth, a.elevation, a.zoom)
    else:
        encode(a.frames, a.out, a.fps)


if __name__ == "__main__":
    main()
