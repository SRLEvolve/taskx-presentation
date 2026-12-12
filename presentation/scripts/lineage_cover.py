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
   --gap), so a grid of equal columns on the slide lines up with them. The hands go from a pencil
   sketch (Freestyle lines only) through a see-through clay and solid clay with ink lines to the full
   render (`--finish`, default evenly 0 .. 1); each is rendered on its own and the tiles are stitched.

       blender -b -P taskx-presentation/presentation/scripts/lineage_cover.py -- render \
         <out.png> <hand.obj> [<hand.obj> ...] [--width 3840] [--height auto] [--samples 128] [--finish t ...] [--line-scale 2]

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


def styled_material(bpy, name: str, t: float):
    """Material `name` at finish `t`: 0 is invisible (lines only), then a see-through clay, solid clay,
    and at 1 the real CAD material."""
    rgb, rough, metal, coat = MATERIALS.get(name, MATERIALS["cad_ASA"])
    mat = bpy.data.materials.new(f"{name}_t{t:.2f}")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    real = nodes["Principled BSDF"]
    real.inputs["Base Color"].default_value = (*rgb, 1.0)
    real.inputs["Roughness"].default_value = rough
    real.inputs["Metallic"].default_value = metal
    real.inputs["Coat Weight"].default_value = coat
    clay = nodes.new("ShaderNodeBsdfPrincipled")
    clay.inputs["Base Color"].default_value = (0.42, 0.42, 0.43, 1.0)
    clay.inputs["Roughness"].default_value = 0.8
    colour = nodes.new("ShaderNodeMixShader")
    colour.inputs["Fac"].default_value = min(max((t - 0.6) / 0.4, 0.0), 1.0)
    links.new(clay.outputs[0], colour.inputs[1])
    links.new(real.outputs[0], colour.inputs[2])
    clear = nodes.new("ShaderNodeBsdfTransparent")
    opacity = nodes.new("ShaderNodeMixShader")
    opacity.inputs["Fac"].default_value = min(1.6 * t ** 1.4, 1.0)
    links.new(clear.outputs[0], opacity.inputs[1])
    links.new(colour.outputs[0], opacity.inputs[2])
    links.new(opacity.outputs[0], nodes["Material Output"].inputs["Surface"])
    mat.blend_method = "BLEND" if t < 0.625 else "OPAQUE"
    return mat


def line_style(scene, t: float, px: float) -> None:
    """Freestyle lines at finish `t` (none at 1): rough, overshooting white pencil strokes that get
    thinner, straighter and darker (ink on the clay) as t grows. `px` scales pixel sizes to the render width."""
    scene.render.use_freestyle = t < 1.0
    if t >= 1.0:
        return
    scene.render.line_thickness_mode = "ABSOLUTE"
    layer = scene.view_layers[0]
    layer.use_freestyle = True
    fs = layer.freestyle_settings
    fs.crease_angle = math.radians(140)
    lineset = fs.linesets[0] if fs.linesets else fs.linesets.new("lines")
    lineset.select_silhouette = lineset.select_border = lineset.select_crease = True
    if lineset.linestyle is None:
        import bpy

        lineset.linestyle = bpy.data.linestyles.new("pencil")
    ls = lineset.linestyle
    for mod in list(ls.geometry_modifiers):
        ls.geometry_modifiers.remove(mod)
    for mod in list(ls.thickness_modifiers):
        ls.thickness_modifiers.remove(mod)
    rough = (1.0 - t) ** 1.5
    ink = min(max((t - 0.25) / 0.4, 0.0), 1.0)  # white pencil on black, dark ink once the surface fills in
    ls.color = tuple(c * (1 - ink) + 0.1 * ink for c in (0.92, 0.92, 0.9))
    ls.alpha = 0.95 - 0.15 * t
    ls.thickness = px * (1.0 + 1.6 * rough)
    ls.caps = "ROUND"
    ls.chaining = "PLAIN"
    ls.use_chain_count = False
    sampling = ls.geometry_modifiers.new("sampling", "SAMPLING")
    sampling.sampling = 2.0 * px
    if rough > 0.05:
        stretch = ls.geometry_modifiers.new("overshoot", "BACKBONE_STRETCHER")
        stretch.backbone_length = 9.0 * px * rough
        noise = ls.geometry_modifiers.new("wobble", "PERLIN_NOISE_1D")
        noise.frequency, noise.amplitude, noise.octaves = 12.0, 2.2 * px * rough, 2
        taper = ls.thickness_modifiers.new("taper", "ALONG_STROKE")
        taper.mapping = "CURVE"
        curve = taper.curve.curves[0]
        curve.points[0].location = (0.0, 0.25)
        curve.points[1].location = (1.0, 0.25)
        curve.points.new(0.5, 1.0)
        taper.curve.update()
        taper.blend = "MULTIPLY"


def render(out: Path, objs: list[Path], width: int, height: int, samples: int, gap: float,
           finish: list[float] | None, line_scale: float = 2.0, slot_width: float | None = None,
           zmax: float | None = None) -> None:
    import bpy
    import numpy as np
    from mathutils import Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    n = len(objs)
    finish = finish or [i / max(n - 1, 1) for i in range(n)]

    # Import each hand with its materials at the hand's finish.
    hands = []
    for path, t in zip(objs, finish):
        before = set(bpy.data.objects)
        bpy.ops.wm.obj_import(filepath=str(path), forward_axis="Y", up_axis="Z")
        new = [o for o in bpy.data.objects if o not in before]
        cache = {}
        for o in new:
            for slot in o.material_slots:
                key = slot.material.name.split(".")[0] if slot.material else "cad_ASA"
                if key not in cache:
                    cache[key] = styled_material(bpy, key, t)
                slot.material = cache[key]
        bpy.ops.object.select_all(action="DESELECT")
        for o in new:
            o.select_set(True)
        bpy.context.view_layer.objects.active = new[0]
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
        xs = [(o.matrix_world @ Vector(c)).x for o in new for c in o.bound_box]
        hands.append((new, min(xs), max(xs)))
    # Every hand is centred in a slot as wide as the widest hand, so equal columns on the slide line
    # up with the hands. Each slot is rendered on its own (its own line style), then stitched.
    slot = slot_width or max(hi - lo for _, lo, hi in hands) + gap
    total = slot * n
    for i, (new, lo, hi) in enumerate(hands):
        for o in new:
            o.location.x += (i + 0.5) * slot - total / 2 - (lo + hi) / 2
    zmax = zmax or max((o.matrix_world @ Vector(c)).z for new, _, _ in hands for o in new for c in o.bound_box)

    # Orthographic camera looking along +y, one slot wide; the height fits the tallest hand.
    slot_px = width // n
    height = height or round(slot_px * zmax * 1.06 / slot)
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = slot
    cam = bpy.data.objects.new("cam", cam_data)
    cam.location = (0.0, -2.0, zmax / 2)
    cam.rotation_euler = (math.radians(90), 0.0, 0.0)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # Key from upper left front, fill from the right, two rims from behind so the dark parts
    # separate from a black slide (sized for the whole row, as before).
    def area(name, loc, energy, size, colour=(1, 1, 1)):
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.size, light.color = energy, size, colour
        obj = bpy.data.objects.new(name, light)
        obj.location = loc
        direction = Vector((0, 0, zmax / 2)) - Vector(loc)
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(obj)
        return obj

    s = total
    lights = [
        area("key", (-0.5 * s, -0.9 * s, 1.0 * s), 60 * s * s, 0.6 * s),
        area("fill", (0.7 * s, -0.8 * s, 0.3 * s), 15 * s * s, 0.8 * s, (0.9, 0.95, 1.0)),
        area("rim_l", (-0.6 * s, 0.8 * s, 0.6 * s), 45 * s * s, 0.4 * s, (0.85, 0.9, 1.0)),
        area("rim_r", (0.6 * s, 0.8 * s, 0.6 * s), 45 * s * s, 0.4 * s, (1.0, 0.95, 0.9)),
    ]

    light_x = [light.location.x for light in lights]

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
    scene.render.resolution_x, scene.render.resolution_y = slot_px, height
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    tiles = []
    for i, ((new, _, _), t) in enumerate(zip(hands, finish)):
        for j, (other, _, _) in enumerate(hands):
            for o in other:
                o.hide_render = j != i
        cam.location.x = (i + 0.5) * slot - total / 2
        for light, x0 in zip(lights, light_x):  # the same lighting relative to each hand
            light.location.x = x0 + cam.location.x
        line_style(scene, t, line_scale * slot_px / 960)
        tile = out.with_name(f"{out.stem}_{i}.png")
        scene.render.filepath = str(tile.resolve())
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(str(tile.resolve()))
        px = np.empty(slot_px * height * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        tiles.append(px.reshape(height, slot_px, 4))
        bpy.data.images.remove(img)
        tile.unlink()
    row = np.concatenate(tiles, axis=1)
    img = bpy.data.images.new("row", row.shape[1], height, alpha=True)
    img.pixels.foreach_set(row.ravel())
    img.filepath_raw = str(out.resolve())
    img.file_format = "PNG"
    img.save()
    print(out, f"{row.shape[1]}x{height}", "finish", finish)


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
    rd.add_argument("--gap", type=float, default=0.08, help="metres between the widest hands")
    rd.add_argument("--line-scale", type=float, default=2.0,
                    help="sketch line width; raise it when the image is shown small")
    rd.add_argument("--finish", type=float, nargs="+",
                    help="per hand, 0 (pencil sketch) .. 1 (full render); default evenly 0 .. 1")
    rd.add_argument("--slot", type=float, help="slot width in metres (default: widest hand + gap); fix it, and "
                    "--zmax, to render several batches at the same scale")
    rd.add_argument("--zmax", type=float, help="frame top in metres above the base (default: the tallest hand)")
    a = ap.parse_args(argv)
    if a.cmd == "export":
        export(a.out, a.cad, a.curl, a.azimuth, a.elevation)
    else:
        render(a.out, a.obj, a.width, a.height, a.samples, a.gap, a.finish, a.line_scale, a.slot, a.zmax)


if __name__ == "__main__":
    main()
