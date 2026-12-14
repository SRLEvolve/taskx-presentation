"""Blender stills for the backup slide "How the encoder is trained" (content/05b_embedding_pipeline.typ).

Two steps, like lineage_cover.py (whose materials this reuses):

1. Export (any Python with mujoco and numpy, e.g. evolve/.venv): ORCA's CAD MJCF (model_cad.xml from
   `python -m evolve.design.build.cad`) at the zero pose, every CAD part in the design's own frame (metres, palm side
   +y, z up), no view transform, so it lines up with the spec coordinates in figures/embedding_pipeline/orca.json.
   Prints a check: the distance from each spec fingertip (orca.json) to the nearest CAD vertex.

       python -I embedding_blender.py export <cad dir> <out dir> --json orca.json

2. Render (Blender 5.x, Cycles), transparent background, cropped to the content with a margin:
   --mode sdf    the hand as see-through clay, the palm's 5 x 5 x 4 SDF grid as a lattice, cells inside the palm lit
                 (size and brightness from the input's signed distance)
   --mode tree   the hand as see-through clay, its tree as rods: input in white, decoded from the 64 numbers in dashed
                 yellow (digit bases and joints as dots)
   --mode props  the hand in its CAD materials, the fingertip box, palm box and thumb tip: input in white, the property
                 head's prediction from the 64 numbers in dashed yellow

       blender -b -P embedding_blender.py -- render <hand.obj> <orca.json> <out.png> --mode tree|sdf|props \
         [--width 1400] [--samples 64] [--device cpu]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GREEN, YELLOW, WHITE, GREY = (0.26, 0.52, 0.07), (0.91, 0.46, 0.0), (1.0, 1.0, 1.0), (0.35, 0.35, 0.36)  # linear


# --- 1. Export (mujoco) ----------------------------------------------------------------------------
def export(cad: Path, out: Path, js: Path | None) -> None:
    import mujoco
    import numpy as np

    m = mujoco.MjModel.from_xml_path(str(cad / "model_cad.xml"))
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)                       # qpos0: the zero pose, as the spec's fingertip properties
    # The CAD build mounts the hand (world != design frame). Fit the rigid transform (Kabsch) that maps the CAD's digit
    # bases (<digit>_base bodies) and fingertips (<digit>_tip sites) onto the spec's (orca.json skeletons), and apply it.
    R, t = np.eye(3), np.zeros(3)
    if js:
        geo = json.load(open(js))["geo"]
        src, dst = [], []
        for dg in geo["true"]:
            b_id = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, f"{dg['name']}_base")
            s_id = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, f"{dg['name']}_tip")
            if b_id >= 0:
                src.append(d.xpos[b_id]); dst.append(np.array(dg["pts_mm"][0]) / 1e3)
            if s_id >= 0:
                src.append(d.site_xpos[s_id]); dst.append(np.array(dg["pts_mm"][-1]) / 1e3)
        src, dst = np.array(src), np.array(dst)
        cs, cd = src.mean(0), dst.mean(0)
        U, _, Vt = np.linalg.svd((src - cs).T @ (dst - cd))
        D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
        R = Vt.T @ D @ U.T
        t = cd - R @ cs
        res = np.linalg.norm(src @ R.T + t - dst, axis=1) * 1e3
        print(f"fit CAD -> design frame on {len(src)} points: residual mm mean {res.mean():.1f} max {res.max():.1f}",
              np.round(res, 1))
    out.mkdir(parents=True, exist_ok=True)
    parts = []
    for g in range(m.ngeom):
        mesh = m.geom_dataid[g]
        if m.geom_group[g] != 1 or m.geom_type[g] != mujoco.mjtGeom.mjGEOM_MESH or mesh < 0:
            continue
        v0, nv = m.mesh_vertadr[mesh], m.mesh_vertnum[mesh]
        f0, nf = m.mesh_faceadr[mesh], m.mesh_facenum[mesh]
        verts = (m.mesh_vert[v0:v0 + nv] @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g]) @ R.T + t
        mat = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_MATERIAL, m.geom_matid[g]) or "cad_ASA"
        name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_MESH, mesh) or f"geom{g}"
        parts.append((name, mat, verts, m.mesh_face[f0:f0 + nf]))
    path = out / "hand.obj"
    with path.open("w") as f:
        f.write(f"# {cad} zero pose, design frame, metres\nmtllib cad.mtl\n")
        base = 1
        for name, mat, verts, faces in parts:
            f.write(f"o {name}\nusemtl {mat}\n")
            f.writelines(f"v {x:.6f} {y:.6f} {z:.6f}\n" for x, y, z in verts)
            f.writelines(f"f {i + base} {j + base} {k + base}\n" for i, j, k in faces)
            base += len(verts)
    (out / "cad.mtl").write_text("".join(f"newmtl {n}\nKd 0.8 0.8 0.8\n" for n in sorted({p[1] for p in parts})))
    allv = np.concatenate([p[2] for p in parts])
    print(path, len(parts), "parts; bbox mm", np.round(allv.min(0) * 1e3, 1), np.round(allv.max(0) * 1e3, 1))
    if js:
        geo = json.load(open(js))["geo"]
        for dg in geo["true"]:
            tip = np.array(dg["pts_mm"][-1]) / 1e3
            print(f"  {dg['name']:7s} spec tip -> nearest CAD vertex {np.linalg.norm(allv - tip, axis=1).min() * 1e3:5.1f} mm")
        pmin, pmax = np.array(geo["palm_bbox_min_mm"]), np.array(geo["palm_bbox_max_mm"])
        print("  spec palm bbox mm", pmin, pmax)


# --- 2. Render (Blender) ---------------------------------------------------------------------------
def render(obj: Path, js: Path, out: Path, mode: str, width: int, samples: int, device: str) -> None:
    import bpy
    import numpy as np
    from mathutils import Vector

    sys.path.insert(0, str(HERE))
    from lineage_cover import styled_material

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    d = json.load(open(js))
    geo = d["geo"]

    bpy.ops.wm.obj_import(filepath=str(obj), forward_axis="Y", up_axis="Z")
    hand = [o for o in bpy.data.objects if o.type == "MESH"]
    finish = {"tree": 0.3, "sdf": 0.4}.get(mode, 1.0)
    cache = {}
    for o in hand:
        for slot in o.material_slots:
            key = slot.material.name.split(".")[0] if slot.material else "cad_ASA"
            if key not in cache:
                cache[key] = styled_material(bpy, key, finish)
            slot.material = cache[key]
    bpy.ops.object.select_all(action="DESELECT")
    for o in hand:
        o.select_set(True)
    bpy.context.view_layer.objects.active = hand[0]
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))

    def emit(name, rgb, strength):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.remove(nt.nodes["Principled BSDF"])
        e = nt.nodes.new("ShaderNodeEmission")
        e.inputs["Color"].default_value = (*rgb, 1.0)
        e.inputs["Strength"].default_value = strength
        nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
        return mat

    def sphere(p, r, mat):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=tuple(p), segments=24, ring_count=12)
        o = bpy.context.object
        o.data.materials.append(mat)
        bpy.ops.object.shade_smooth()
        return o

    def rod(a, b, r, mat):
        a, b = Vector(a), Vector(b)
        v = b - a
        if v.length < 1e-6:
            return None
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=v.length, location=tuple((a + b) / 2), vertices=10)
        o = bpy.context.object
        o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
        o.data.materials.append(mat)
        return o

    def dashed(a, b, r, mat, dash=0.007, gap=0.005):
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        u = (b - a) / L
        s = 0.0
        while s < L:
            rod(a + u * s, a + u * min(s + dash, L), r, mat)
            s += dash + gap

    def box_edges(lo, hi):
        c = [np.array([x, y, z]) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        return [(c[i], c[j]) for i in range(8) for j in range(i + 1, 8) if np.sum(np.abs(c[i] - c[j]) > 1e-9) == 1]

    extra = []
    if mode == "tree":
        m_true, m_pred = emit("true", WHITE, 2.0), emit("pred", YELLOW, 1.6)
        for dg in geo["true"]:
            pts = np.array(dg["pts_mm"]) / 1e3
            for a, b in zip(pts[:-1], pts[1:]):
                extra.append(rod(a, b, 0.0016, m_true))
            for q in pts:
                extra.append(sphere(q, 0.0028, m_true))
        for dg in geo["decoded"]:
            pts = np.array(dg["pts_mm"]) / 1e3
            for a, b in zip(pts[:-1], pts[1:]):
                dashed(a, b, 0.0022, m_pred)
    elif mode == "sdf":
        pts = np.array(geo["sdf_grid_points_mm"]) / 1e3            # props._sdf_grid_points order = palm grid order
        g = np.array(d["palm_grid_true"])                         # scaled SDF: (clip(sdf, -20, 30 mm) - 5 mm) / 25 mm
        sdf_mm = g * 25.0 + 5.0
        m_in, m_near, m_out = emit("inside", GREEN, 3.0), emit("near", GREEN, 0.8), emit("outside", GREY, 0.6)
        m_lat = emit("lattice", GREY, 0.35)
        for p, s in zip(pts, sdf_mm):
            if s < 0:
                extra.append(sphere(p, 0.0050 + 0.00015 * min(-s, 20), m_in))
            elif s < 15:
                extra.append(sphere(p, 0.0034, m_near))
            else:
                extra.append(sphere(p, 0.0012, m_out))
        P = pts.reshape(5, 5, 4, 3)
        for i in range(5):
            for j in range(5):
                for k in range(4):
                    for di, dj, dk in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
                        if i + di < 5 and j + dj < 5 and k + dk < 4:
                            extra.append(rod(P[i, j, k], P[i + di, j + dj, k + dk], 0.00035, m_lat))
    else:
        T = dict(zip(d["props_names"], d["props_true"]))
        Q = dict(zip(d["props_names"], d["props_pred"]))
        tips = np.array([dg["pts_mm"][-1] for dg in geo["true"]]) / 1e3
        c = (tips.min(0) + tips.max(0)) / 2
        pmin, pmax = np.array(geo["palm_bbox_min_mm"]) / 1e3, np.array(geo["palm_bbox_max_mm"]) / 1e3
        pc = (pmin + pmax) / 2

        def tipbox(S):
            s = np.array([S["tip_span_x"], S["tip_span_y"], S["tip_span_z"]])
            return c - s / 2, c + s / 2

        def palmbox(S):
            w, h = S["palm_width_x"], S["palm_height_z"]
            return (np.array([pc[0] - w / 2, S["palm_min_dorsal_y"], pc[2] - h / 2]),
                    np.array([pc[0] + w / 2, S["palm_max_palmar_y"], pc[2] + h / 2]))
        m_true, m_pred = emit("true", WHITE, 2.5), emit("pred", YELLOW, 1.6)
        for lo, hi in (tipbox(T), palmbox(T)):
            for a, b in box_edges(lo, hi):
                extra.append(rod(a, b, 0.0007, m_true))
        for lo, hi in (tipbox(Q), palmbox(Q)):
            for a, b in box_edges(lo, hi):
                dashed(a, b, 0.0011, m_pred)
        tt = np.array([T["thumb_tip_x"], T["thumb_tip_y"], T["thumb_tip_z"]])
        tq = np.array([Q["thumb_tip_x"], Q["thumb_tip_y"], Q["thumb_tip_z"]])
        extra.append(sphere(tq, 0.0035, m_pred))
        ring_at = tt
    # Camera: palm side (+y), from the little-finger side and above, so the thumb (x < 0) is on the right as in the
    # ORCA render; perspective, framed on the hand plus the extras.
    allp = np.array([list(o.matrix_world @ Vector(cc)) for o in bpy.data.objects if o.type == "MESH" for cc in o.bound_box])
    lo, hi = allp.min(0), allp.max(0)
    centre = Vector(((lo + hi) / 2).tolist())
    ext = float(np.max(hi - lo))
    view = Vector((0.42, 1.0, 0.42)).normalized()
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 70
    cam = bpy.data.objects.new("cam", cam_data)
    cam.location = centre + view * (2.6 * ext)
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    if mode == "props":   # thumb-tip ring facing the camera
        bpy.ops.mesh.primitive_torus_add(major_radius=0.0075, minor_radius=0.0007, location=tuple(ring_at))
        ring = bpy.context.object
        ring.rotation_euler = (cam.location - Vector(ring_at.tolist())).to_track_quat("Z", "Y").to_euler()
        ring.data.materials.append(bpy.data.materials["true"])

    fwd = (centre - cam.location).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(fwd)
    s = 2.5 * ext

    def area(name, off, energy, size, colour=(1, 1, 1)):
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.size, light.color = energy, size, colour
        o = bpy.data.objects.new(name, light)
        o.location = centre + off
        o.rotation_euler = (centre - o.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(o)
    area("key", (-0.5 * right + 0.8 * up - 1.0 * fwd) * s, 60 * s * s, 0.6 * s)
    area("fill", (0.8 * right + 0.2 * up - 0.8 * fwd) * s, 15 * s * s, 0.8 * s, (0.9, 0.95, 1.0))
    area("rim_l", (-0.7 * right + 0.5 * up + 0.8 * fwd) * s, 45 * s * s, 0.4 * s, (0.85, 0.9, 1.0))
    area("rim_r", (0.7 * right + 0.5 * up + 0.8 * fwd) * s, 45 * s * s, 0.4 * s, (1.0, 0.95, 0.9))

    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.02, 0.025, 1)
    scene.world = world
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.device = "CPU" if device == "cpu" else "GPU"
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = width
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    tmp = out.with_name(out.stem + "_full.png")
    scene.render.filepath = str(tmp.resolve())
    bpy.ops.render.render(write_still=True)

    # Crop to the content (alpha > 2%) with a 3% margin.
    img = bpy.data.images.load(str(tmp.resolve()))
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    ys, xs = np.nonzero(px[..., 3] > 0.02)
    mg = int(0.03 * w)
    y0, y1 = max(ys.min() - mg, 0), min(ys.max() + mg + 1, h)
    x0, x1 = max(xs.min() - mg, 0), min(xs.max() + mg + 1, w)
    crop = np.ascontiguousarray(px[y0:y1, x0:x1])
    im2 = bpy.data.images.new("crop", x1 - x0, y1 - y0, alpha=True)
    im2.pixels.foreach_set(crop.ravel())
    im2.filepath_raw = str(out.resolve())
    im2.file_format = "PNG"
    im2.save()
    tmp.unlink()
    print(out, f"{x1 - x0}x{y1 - y0}")


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    ex = sub.add_parser("export")
    ex.add_argument("cad", type=Path); ex.add_argument("out", type=Path); ex.add_argument("--json", type=Path)
    rd = sub.add_parser("render")
    rd.add_argument("obj", type=Path); rd.add_argument("json", type=Path); rd.add_argument("out", type=Path)
    rd.add_argument("--mode", choices=("tree", "sdf", "props"), required=True)
    rd.add_argument("--width", type=int, default=1400); rd.add_argument("--samples", type=int, default=64)
    rd.add_argument("--device", default="cpu")
    a = ap.parse_args(argv)
    if a.cmd == "export":
        export(a.cad, a.out, a.json)
    else:
        render(a.obj, a.json, a.out, a.mode, a.width, a.samples, a.device)


if __name__ == "__main__":
    main()
