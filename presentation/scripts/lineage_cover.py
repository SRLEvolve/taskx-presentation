"""Cover image: a row of CAD hands from one evolution lineage, rendered in Blender.

Two steps, both from this one file. Run them from the folder that holds the `taskx-presentation` and
`evolve` checkouts.

1. Export (any Python with mujoco and numpy, e.g. evolve/.venv): each hand's CAD MJCF (model_cad.xml from
   `python -m evolve.design.build.cad`) is posed and every CAD part is written in world coordinates to
   one OBJ per hand, seen from the slide's camera: x to the right, z up, y into the screen.

       evolve/.venv/bin/python -I taskx-presentation/presentation/scripts/lineage_cover.py export \
         <out dir> <cad dir> [<cad dir> ...] [--curl 0.15] [--azimuth -58] [--elevation -8]

2. Render (Blender, Cycles): the OBJs side by side, left to right in the order given, on a transparent
   background, lit for a black slide. Each hand is centred in an equal-width slot (the widest hand plus
   --gap), so a grid of equal columns on the slide lines up with them.

       blender -b -P taskx-presentation/presentation/scripts/lineage_cover.py -- render \
         <out.png> <hand.obj> [<hand.obj> ...] [--width 3840] [--height auto] [--samples 128]

The materials follow evolve's CAD (cad_mjcf.py): graphite PETG joints, pale ASA covers and palm, an
aluminium flange. The graphite is lighter than the real filament so it reads on black.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

# --- 1. Export (mujoco) ----------------------------------------------------------------------------


def curl_pose(m, frac: float):
    """Every flexion hinge `frac` of the way to its larger end, abduction/twist at mid-range
    (the same pose as evolve.design.build.cad_mjcf.curl_pose)."""
    import mujoco

    q = m.qpos0.copy()
    for j in range(m.njnt):
        if m.jnt_type[j] != mujoco.mjtJoint.mjJNT_HINGE:
            continue
        lo, hi = m.jnt_range[j] if m.jnt_limited[j] else (-1.0, 1.0)
        name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) or ""
        tgt = 0.5 * (lo + hi) if any(k in name for k in ("_abd", "_twist")) else (hi if abs(hi) >= abs(lo) else lo)
        q[m.jnt_qposadr[j]] = min(max(frac * tgt, lo), hi)
    return q


def mtl_names(path: Path) -> list[str]:
    return [l.split()[1] for l in path.read_text().splitlines() if l.startswith("newmtl")] if path.exists() else []


def export(out: Path, cad_dirs: list[Path], curl: float, azimuth: float, elevation: float) -> None:
    import mujoco
    import numpy as np

    a, e = math.radians(azimuth), math.radians(elevation)
    forward = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
    right = np.array([math.sin(a), -math.cos(a), 0.0])
    up = np.cross(right, forward)
    view = np.column_stack((right, forward, up))  # world -> (x right, y into screen, z up)
    out.mkdir(parents=True, exist_ok=True)
    for cad in cad_dirs:
        m = mujoco.MjModel.from_xml_path(str(cad / "model_cad.xml"))
        d = mujoco.MjData(m)
        d.qpos[:] = curl_pose(m, curl)
        mujoco.mj_forward(m, d)
        parts = []
        for g in range(m.ngeom):
            mesh = m.geom_dataid[g]
            if m.geom_group[g] != 1 or m.geom_type[g] != mujoco.mjtGeom.mjGEOM_MESH or mesh < 0:
                continue
            v0, nv = m.mesh_vertadr[mesh], m.mesh_vertnum[mesh]
            f0, nf = m.mesh_faceadr[mesh], m.mesh_facenum[mesh]
            verts = (m.mesh_vert[v0:v0 + nv] @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g]) @ view
            mat = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_MATERIAL, m.geom_matid[g]) or "cad_ASA"
            name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_MESH, mesh) or f"geom{g}"
            parts.append((name, mat, verts, m.mesh_face[f0:f0 + nf]))
        allv = np.concatenate([p[2] for p in parts])
        lo, hi = allv.min(0), allv.max(0)
        shift = np.array([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])  # centred, standing on z = 0
        path = out / f"{cad.name}.obj"
        with path.open("w") as f:
            f.write(f"# {cad} curl {curl} azimuth {azimuth} elevation {elevation}, metres\nmtllib cad.mtl\n")
            base = 1
            for name, mat, verts, faces in parts:
                f.write(f"o {name}\nusemtl {mat}\n")
                f.writelines(f"v {x:.6f} {y:.6f} {z:.6f}\n" for x, y, z in verts + shift)
                f.writelines(f"f {i + base} {j + base} {k + base}\n" for i, j, k in faces)
                base += len(verts)
        mtl = out / "cad.mtl"  # names only: the render step sets the real materials
        mtl.write_text("".join(f"newmtl {n}\nKd 0.8 0.8 0.8\n" for n in sorted({p[1] for p in parts}
                                                                           | set(mtl_names(mtl)))))
        print(f"{path}: {len(parts)} parts, {hi[0] - lo[0]:.3f} x {hi[2] - lo[2]:.3f} m")


# --- 2. Render (Blender) ---------------------------------------------------------------------------

# name: (base colour (linear), roughness, metallic, coat)
MATERIALS = {
    "cad_Graphite_PETG": ((0.055, 0.062, 0.075), 0.42, 0.0, 0.25),
    "cad_ASA": ((0.62, 0.62, 0.60), 0.55, 0.0, 0.0),
    "cad_PETG": ((0.05, 0.25, 0.60), 0.35, 0.0, 0.3),
    "cad_TPU": ((0.03, 0.03, 0.035), 0.7, 0.0, 0.0),
    "cad_Steel": ((0.55, 0.56, 0.58), 0.3, 1.0, 0.0),
    "cad_Aluminum": ((0.62, 0.64, 0.67), 0.35, 1.0, 0.0),
}


def render(out: Path, objs: list[Path], width: int, height: int, samples: int, gap: float) -> None:
    import bpy
    from mathutils import Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    mats = {}
    for name, (rgb, rough, metal, coat) in MATERIALS.items():
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        bsdf.inputs["Coat Weight"].default_value = coat
        mats[name] = mat

    # Import each hand, then lay them out left to right with `gap` metres between bounding boxes.
    hands = []
    for path in objs:
        before = set(bpy.data.objects)
        bpy.ops.wm.obj_import(filepath=str(path), forward_axis="Y", up_axis="Z")
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            for slot in o.material_slots:
                key = slot.material.name.split(".")[0] if slot.material else "cad_ASA"
                slot.material = mats.get(key, mats["cad_ASA"])
        bpy.ops.object.select_all(action="DESELECT")
        for o in new:
            o.select_set(True)
        bpy.context.view_layer.objects.active = new[0]
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
        xs = [(o.matrix_world @ Vector(c)).x for o in new for c in o.bound_box]
        hands.append((new, min(xs), max(xs)))
    # Every hand is centred in a slot as wide as the widest hand, so equal columns on the slide line
    # up with the hands.
    slot = max(hi - lo for _, lo, hi in hands) + gap
    total = slot * len(hands)
    for i, (new, lo, hi) in enumerate(hands):
        for o in new:
            o.location.x += (i + 0.5) * slot - total / 2 - (lo + hi) / 2
    zmax = max((o.matrix_world @ Vector(c)).z for new, _, _ in hands for o in new for c in o.bound_box)

    # Orthographic camera looking along +y. The image is exactly the row of slots wide; its height
    # fits the tallest hand with a small margin.
    height = height or round(width * zmax * 1.06 / total)
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = total
    cam = bpy.data.objects.new("cam", cam_data)
    cam.location = (0.0, -2.0, zmax / 2)
    cam.rotation_euler = (math.radians(90), 0.0, 0.0)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # Key from upper left front, fill from the right, two rims from behind so the dark parts
    # separate from a black slide.
    def area(name, loc, energy, size, colour=(1, 1, 1)):
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.size, light.color = energy, size, colour
        obj = bpy.data.objects.new(name, light)
        obj.location = loc
        direction = Vector((0, 0, zmax / 2)) - Vector(loc)
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(obj)

    s = total
    area("key", (-0.5 * s, -0.9 * s, 1.0 * s), 60 * s * s, 0.6 * s)
    area("fill", (0.7 * s, -0.8 * s, 0.3 * s), 15 * s * s, 0.8 * s, (0.9, 0.95, 1.0))
    area("rim_l", (-0.6 * s, 0.8 * s, 0.6 * s), 45 * s * s, 0.4 * s, (0.85, 0.9, 1.0))
    area("rim_r", (0.6 * s, 0.8 * s, 0.6 * s), 45 * s * s, 0.4 * s, (1.0, 0.95, 0.9))

    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.02, 0.025, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    scene.world = world

    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for dev in prefs.devices:
            dev.use = True
        scene.cycles.device = "GPU"
    except Exception as exc:  # no GPU backend: CPU is fine, just slower
        print("Cycles on CPU:", exc)
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.filepath = str(out.resolve())
    bpy.ops.render.render(write_still=True)
    print(out, f"{width}x{height}")


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    ex = sub.add_parser("export", help="CAD MJCF -> posed OBJ per hand (mujoco)")
    ex.add_argument("out", type=Path)
    ex.add_argument("cad", type=Path, nargs="+", help="CAD output folders (with model_cad.xml)")
    ex.add_argument("--curl", type=float, default=0.15)
    ex.add_argument("--azimuth", type=float, default=-58.0)
    ex.add_argument("--elevation", type=float, default=-8.0)
    rd = sub.add_parser("render", help="OBJs -> PNG row (inside Blender)")
    rd.add_argument("out", type=Path)
    rd.add_argument("obj", type=Path, nargs="+")
    rd.add_argument("--width", type=int, default=3840)
    rd.add_argument("--height", type=int, help="default: fit the tallest hand")
    rd.add_argument("--samples", type=int, default=128)
    rd.add_argument("--gap", type=float, default=0.03, help="metres between the widest hands")
    a = ap.parse_args(argv)
    if a.cmd == "export":
        export(a.out, a.cad, a.curl, a.azimuth, a.elevation)
    else:
        render(a.out, a.obj, a.width, a.height, a.samples, a.gap)


if __name__ == "__main__":
    main()
