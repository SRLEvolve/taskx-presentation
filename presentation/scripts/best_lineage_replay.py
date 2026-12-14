#!/usr/bin/env python3
"""Our best hand (content/03c_best_lineage.typ): the best hand's lineage replayed as a rebuild, finger by finger.

MuJoCo export, deterministic Blender frame evaluation, ffmpeg encode. Written by GPT-6.3 Astra (see scripts/README.md).
Run from the replay's work folder (or set REPLAY_DIR), which holds cad/<id>/ (the four CAD builds), specs/<id>.json and
steps.json; the script writes build/ and timeline.json there. All frame intervals are zero-based and half open.
Coordinate data in the build are metres, WXYZ.

    python best_lineage_replay.py export
    blender --factory-startup -b --python-exit-code 1 -P best_lineage_replay.py -- render our_best_hand.mp4 --device gpu
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(os.getenv('REPLAY_DIR', '.')).resolve()
BUILD = ROOT / 'build'
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

# All times are integer frames. Local offsets are measured from the first pulse.
FPS = 30       # the animation's own clock: every timing below is in these frames
PLAY_FPS = 48  # the movie plays the same frames faster, 708 frames in 14.75 s (the slide's slot is 15 s)
LEAD, EDIT, TURN, FINALE = 30, 138, 54, 156
STARTS = tuple(LEAD + n * (EDIT + TURN) for n in range(3))
HERO = STARTS[-1] + EDIT
N = HERO + FINALE
PULSE_PEAK, PULSE_END, RELEASE = 10, 20, 14
LAST_RELEASE, EXIT_FLIGHT = 31, 22
ARRIVE, FIRST_CONTACT, LAST_CONTACT = 54, 76, 106
SETTLE, FADE = 7, 24
FADE_START = EDIT - FADE
# Local morph windows. The existing middle fingertip lifts first, waits above
# the pin during extraction and comes to rest on the assembled vault last.
BASE_SLIDE = (47, 78)
FORK_RESIZE = (53, 76)
TIP_LIFT, TIP_TRAVEL, TIP_SEAT = (11, 25), (52, 94), (91, 112)
BEAM_GROW = (49, 76)
# Fractions of a flight. A part reaches full scale well before its pin seats.
PIN_CLEAR, SHRINK_FROM, SHRINK_TO = .30, .64, 1.
TURN_RAMP = .28
POSTER_REST = 9
SHEET_OFFSETS = (0, PULSE_PEAK, 25, 39, 53, EDIT//2, 81, 94, 106, 114, 127, EDIT+TURN//2)
SHEET_FRAMES = [s+offset for s in STARTS for offset in SHEET_OFFSETS]
SHEET_FRAMES[0] = 0
SHEET_FRAMES[-1] = HERO-1
SHEET_FRAMES += [HERO+d for d in (12, 40, 68, 90, 116, FINALE-1)]
KEY_FRAMES = [s + EDIT // 2 for s in STARTS] + [N - 1]

CURL = .15
# MuJoCo azimuth, degrees above horizontal. Unwrapped for a continuous orbit.
VIEWS = [(-53., 11.), (45., 15.), (156., 10.), (251., 11.)]
CAM_DISTANCE = .58
LOOK = [0., 0., .09]
VIEW_HEIGHT = .260
BASE_Y = .744                         # fraction of image measured from its top
VFOV = math.degrees(2 * math.atan(VIEW_HEIGHT / (2 * CAM_DISTANCE)))
ACCENT = 'ff5a36'
WEAK = .29
MESH_MM = .02
POSE_MM, POSE_DEG = .002, .002


def read(p):
    return json.loads(p.read_text())


def write(p, v):
    p.write_text(json.dumps(v, indent=2) + '\n')


def smooth(x):
    x = min(1., max(0., x))
    return x * x * (3 - 2 * x)


def span(t, a, b):
    return smooth((t - a) / (b - a))


def ease_turn(x):
    """Quadratic acceleration at each end, uniform central arc."""
    x = max(0., min(1., x))
    r = TURN_RAMP
    if x < r:
        return x*x / (2*r*(1-r))
    if x > 1-r:
        return 1 - (1-x)**2 / (2*r*(1-r))
    return (x-r/2) / (1-r)


def view(k):
    a, e = VIEWS[0]
    for i, start in enumerate(STARTS):
        t = k - start - EDIT
        if t <= 0:
            break
        b, f = VIEWS[i+1]
        u = ease_turn(t / (TURN if i < 2 else FINALE - POSTER_REST - 1))
        a, e = a + u*(b-a), e + u*(f-e)
    return [*LOOK, CAM_DISTANCE, a, -e, VFOV]


def timing(hands, edits):
    def at(f):
        return dict(frame=f, seconds=round(f / FPS, 6))
    steps = []
    for i, (e, s) in enumerate(zip(edits, STARTS)):
        step = dict(parent=hands[i]['id'], child=hands[i+1]['id'], digit=hands[i+1]['digit'],
                    x_orca=hands[i+1]['x_orca'], start=at(s), first_release=at(s+RELEASE),
                    parts_off=at(s+LAST_RELEASE+EXIT_FLIGHT), arrival_start=at(s+ARRIVE),
                    first_contact=at(s+FIRST_CONTACT), dock=at(s+LAST_CONTACT+SETTLE),
                    fade_start=at(s+FADE_START), end=at(s+EDIT),
                    releases={p: at(s+t) for p,t in e['release'].items()},
                    contacts={p: at(s+t) for p,t in e['contact'].items()})
        steps.append(step)
    return dict(fps=FPS, frames=N, duration_s=N/FPS, end_exclusive=True,
                initial=hands[0]['id'], steps=steps,
                turns=[dict(start=at(s+EDIT), end=at(t)) for s,t in zip(STARTS,STARTS[1:])],
                final_hold=dict(hand=hands[-1]['id'],start=at(HERO),
                                poster=at(N-POSTER_REST-1),last_frame=at(N-1),end=at(N)))


# ----- CAD and correspondence (isolated MuJoCo Python) ------------------------

def role_of(p, digits):
    """Numbering is local to a chain. Match mechanical roles before names."""
    name = p['name']
    if p['kind'] not in ('link','cover'):
        return name
    digit, link, *cover = name.split('_')
    links = digits[digit]['links']
    j = int(link[4:])-1
    item = links[j]
    def axis(row):
        return row['joint'].get('axis_deg',0) % 180
    if j == len(links)-1:
        # A normal tip survives renumbering. A rubber shoe or steering foot
        # with a different joint is a new end effector.
        tag = f"tip.{item.get('material','normal')}.{axis(item)}"
    elif item['joint']['mode'] == 'fixed':
        tag = 'fixed_return'
    elif links[j+1]['joint']['mode'] == 'fixed':
        tag = 'fixed_start'
    elif axis(links[0]) == axis(links[1]) and j < 2:
        tag = 'sweep' + str(j+1)
    else:
        tag = link
    return '.'.join([digit,tag,*cover])


def hand_data(h):
    import numpy as np
    import mujoco as mj
    from scipy.spatial.transform import Rotation
    from lineage_cover import curl_pose
    from blender_hand_video import geom_mesh

    folder = ROOT/'cad'/h
    parts = read(folder/'parts.json')['parts']
    layout = {p['name']:p for p in read(folder/'layout.json')['parts']}
    digits = {d['name']:d for d in read(ROOT/'specs'/f'{h}.json')['digits']}
    m = mj.MjModel.from_xml_path(str(folder/'model_cad.xml'))
    rest, d = mj.MjData(m), mj.MjData(m)
    d.qpos[:] = curl_pose(m,CURL)
    for state in (rest,d):
        mj.mj_forward(m,state)
    flange = d.geom('mount_flange')
    origin, axes = flange.xpos.copy(), flange.xmat.reshape(3,3).copy()
    # CAD place is on the bottom face. The cylinder pose is half a thickness above it.
    fl = layout['mount_flange']
    assert np.allclose(origin*1000,fl['place']['pos']+axes[:,2]*fl['thickness']/2,atol=.001)
    visible = {m.geom(g).name for g in range(m.ngeom) if m.geom_group[g]==1}
    assert visible == {'cad_'+p['name'] for p in parts}
    result = {}
    for p in parts:
        name = p['name']
        g = m.geom('cad_'+name).id
        b = m.geom_bodyid[g]
        assert m.body(b).name == p['body']
        l = layout[name]
        # Strip the arbitrary STL print origin and MuJoCo's mesh inertia
        # principal axes. The CAD placement gives a stable frame at the pin.
        place = l['place']
        load_R = Rotation.from_rotvec(np.array(place['axis'])*math.radians(place['angle'])).as_matrix()
        moved = d.xmat[b].reshape(3,3) @ rest.xmat[b].reshape(3,3).T
        R = axes.T @ moved @ load_R
        # A -Y clevis and a +Y clevis open on opposite sides. Align the
        # slots for the morph so the carrier physically turns on its way out.
        if l['kind']=='base' and l['hinge']['axis'][1] < 0:
            R = R @ np.diag([-1.,-1.,1.])
        anchor = axes.T @ (d.xpos[b] + moved @ (np.array(place['pos'])*.001-rest.xpos[b]) - origin)
        local, tri = geom_mesh(m,g)
        world = (local @ d.geom_xmat[g].reshape(3,3).T + d.geom_xpos[g]-origin) @ axes
        v = (world-anchor) @ R
        mat = m.material(m.geom_matid[g]).name
        role = role_of(p,digits)
        assert role not in result
        result[role] = dict(name=name, role=role, kind=p['kind'], material=mat,
                            volume=p['volume_mm3'], verts=v, faces=tri.copy(), pos=anchor,
                            R=R, layout={k:x for k,x in l.items() if k not in ('place','mesh','name','body','geom')})
    print(h, len(parts),'parts. Flange centre (mm)', origin*1000,flush=True)
    return result


def compare(a,b):
    """CAD parameters, solid volume, triangulated shape and independent posed frame."""
    import numpy as np
    from scipy.spatial.transform import Rotation
    # Directional support is stable under changes to tessellation, even on the
    # big planar faces of the palm. Check internal features via CAD definitions
    # and volume as well. Both meshes are in the local pin frame.
    dirs = np.mgrid[-2:3,-2:3,-2:3].reshape(3,-1).T
    dirs = dirs[np.abs(dirs).max(1)==2].astype(float)
    dirs /= np.linalg.norm(dirs,axis=1)[:,None]
    def support(p):
        return np.einsum('ij,kj->ik',p['verts'],dirs).max(0)
    dx = float(np.linalg.norm(a['pos']-b['pos'])*1000)
    dr = math.degrees(Rotation.from_matrix(a['R'].T@b['R']).magnitude())
    ds = float(abs(support(a)-support(b)).max()*1000)
    mesh = (a['volume']==b['volume'] and a['layout']==b['layout'] and ds<MESH_MM)
    pose = dx < POSE_MM and dr < POSE_DEG
    return dict(old=a['name'], new=b['name'], same_mesh=mesh, same_pose=pose,
                position_mm=round(dx,6), angle_deg=round(dr,6), support_mm=round(ds,6),
                volumes_mm3=[a['volume'],b['volume']],
                triangles=[len(a['faces']),len(b['faces'])])


def order(name):
    if name.startswith('palm_'):
        return 0
    return 2*int(name.split('_link')[1].split('_')[0]) + int(name.endswith('_cover'))


def schedule(names, first, last, reverse=False):
    names = sorted(names,key=order,reverse=reverse)
    return {n:round(first+(last-first)*i/max(1,len(names)-1)) for i,n in enumerate(names)}


def export():
    import numpy as np
    import blender_hand_video as deck
    from scipy.spatial.transform import Rotation
    BUILD.mkdir(exist_ok=True)
    hands = read(ROOT/'steps.json')['hands']
    assert len(hands)==len(STARTS)+1
    meshes, states, edits, diffs = {}, [], [], []
    prev = {}
    for i,h in enumerate(hands):
        curr = hand_data(h['id'])
        state, kept, changed, checks = {}, [], {}, []
        removed = [p['name'] for r,p in prev.items() if r not in curr]
        added = [p['name'] for r,p in curr.items() if r not in prev]
        for role,p in curr.items():
            n = p['name']
            if role in prev:
                old = prev[role]
                c = compare(old,p)
                checks.append(c)
                if c['same_mesh'] and c['same_pose'] and old['material']==p['material']:
                    kept.append(n)
                    state[n] = states[-1][old['name']]
                    continue
                changed[old['name']] = n
            key = f'p{len(meshes):04d}'
            state[n] = key
            meshes[key] = p
        if i:
            print('Diff',h['digit'],len(kept),'kept, removed',removed,'added',added,'morph',changed,flush=True)
            if any(not n.startswith(h['digit']+'_') and not n.startswith('palm_')
                   for n in removed+added+list(changed)):
                raise ValueError('Unexpected secondary edit. Inspect the named CAD parts before rendering.')
            # Record same-name comparisons too when a slot was reassigned.
            # Different mechanical roles have separate out and in tracks.
            old_by_name = {p['name']:p for p in prev.values()}
            reassigned = []
            for role,part in curr.items():
                prior = old_by_name.get(part['name'])
                if prior and prior['role'] != role:
                    reassigned.append(dict(old_role=prior['role'],new_role=role,
                                           **compare(prior,part)))
            assert len(prev)==len(kept)+len(removed)+len(changed)
            assert len(curr)==len(kept)+len(added)+len(changed)
            diffs.append(dict(parent=hands[i-1]['id'],child=h['id'],kept=kept,
                              removed=removed,added=added,changed_in_place=changed,
                              measurements=checks,reassigned_names=reassigned))
            edits.append(dict(digit=h['digit'],changed=changed,
                              release=schedule(removed,RELEASE,LAST_RELEASE,True),
                              contact=schedule(added,FIRST_CONTACT,LAST_CONTACT)))
        states.append(state)
        prev = curr
    write(BUILD/'diff.json', diffs)
    write(ROOT/'timeline.json',timing(hands,edits))
    # One deck OBJ and one scene setup for all frames, including all the
    # reusable shapes. The deck importer preserves local coordinates.
    data = {}
    with (BUILD/'parts.obj').open('w') as f:
        f.write('mtllib parts.mtl\n')
        base = 1
        for key,p in meshes.items():
            v = p['verts']
            f.write(f"o {key}\nusemtl {p['material']}\n")
            f.writelines('v %.8f %.8f %.8f\n' % tuple(x) for x in v)
            f.writelines('f %d %d %d\n' % tuple(x) for x in p['faces']+base)
            base += len(v)
            q = np.roll(Rotation.from_matrix(p['R']).as_quat(),1).tolist()
            data[key] = dict(name=p['name'],pos=p['pos'].tolist(),quat=q,material=p['material'],
                             centre=((v.min(0)+v.max(0))/2).tolist(),layout=p['layout'])
    materials=sorted(set(p['material'] for p in meshes.values()))
    (BUILD/'parts.mtl').write_text(''.join(f'newmtl {m}\nKd 1 1 1\n' for m in materials))
    # A one-frame setup for deck.render. The actual animation is evaluated
    # analytically below and has no dependency on a preceding render range.
    deck.save_anim(BUILD,[[p['pos'] for p in data.values()]],[[p['quat'] for p in data.values()]],
                   [view(0)],FPS,list(data))
    write(BUILD/'replay.json',dict(parts=data,states=states,edits=edits))


# ----- Blender. Each frame is a pure evaluation of k. ------------------------

def prepare_morph(obj, parent, old, new):
    """Register the new topology to the old surface in joint coordinates.

    The first key is the CAD child. Fit its vertices on the parent BVH using
    a dimensional warp as correspondence prior. For the extending beam the
    two bearing ends retain their shape, only the intervening web stretches.
    No opacity animation, duplicate shells or whole-hand changeovers.
    """
    import numpy as np
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    a,b = old['layout'],new['layout']
    surface = BVHTree.FromPolygons([v.co[:] for v in parent.data.vertices],
                                  [f.vertices[:] for f in parent.data.polygons],all_triangles=True)
    obj.shape_key_add(name='CAD')
    key = obj.shape_key_add(name='Parent surface')
    pts = np.empty(3*len(obj.data.vertices),np.float32)
    obj.data.vertices.foreach_get('co',pts)
    pts = pts.reshape(-1,3)*1000
    z = pts[:,2]
    if a['kind']=='base':
        ra,rb = a['hinge']['radius'], b['hinge']['radius']
        pts[:,0] *= ra/rb
        pts[:,1] *= a['hinge']['extent']/b['hinge']['extent']
        z[:] = np.where(z < -rb, z+rb-ra, z*ra/rb)
    elif a['kind']=='link' and a['length']!=b['length']:
        scale = a['width']/b['width']
        pts[:,:2] *= scale
        # Map the shortened web between the two bearing seats.
        def stations(l):
            return [-l['proximal']['radius'], 0, l['proximal']['radius'],
                    l['length']-l['distal']['radius'], l['length'], l['length']+l['distal']['radius']]
        z[:] = np.interp(z,stations(b),stations(a))
    elif a['kind']=='cover':
        z[:] = np.interp(z,[b['start'],b['stop']],[a['start'],a['stop']])
    elif 'cap' in a:
        z[:] += (a['cap']['start']-b['cap']['start'])*np.clip(z/b['cap']['start'],0,1)
    # The local closest-surface solve takes up the remaining hinge, sleeve
    # and thickness changes. Constrain the fit to avoid folding across holes.
    pts *= .001
    for i,x in enumerate(pts):
        p = Vector(x)
        target,_,_,dist = surface.find_nearest(p)
        pts[i] = p.lerp(target, min(1., .001/max(dist,1e-9)))
    key.data.foreach_set('co',pts.ravel())
    return key


def pick_path(name, digit, incoming, q, info, camrot):
    """Outward service side of each assembly, plus the local pin or cap lead."""
    from mathutils import Vector
    right = camrot @ Vector((1,0,0))
    up = camrot @ Vector((0,1,0))
    front = camrot @ Vector((0,0,1))
    side = -1 if digit=='little' else 1
    l = info['layout']
    if l['kind']=='palm':
        return -right*.116 + up*.008 - front*.025, Vector((0,0,0))
    j = int(name.split('_link')[1].split('_')[0])
    cover = l['kind']=='cover'
    # Split shells and structural links into two slightly fanned paths.
    if digit=='little':
        reach = .117 if incoming else .121
        height = (.010 + .015*j) if not incoming else (.014 - .010*(j-1))
        depth = .015
    elif digit=='middle':
        # The old span passes below the parked tip as it clears the fork.
        reach, height, depth = .166, (.014 if j==2 else -.006) if incoming else -.047, .064
    else:
        reach = (.129 if j<=2 else .114 if j==3 else .098) if incoming else .135
        height = .013 if not incoming else .016 if j==1 else -.017
        depth = .036
    if cover:
        height += .013 if (not incoming or j<3) else -.008
    travel = side*reach*right + height*up + depth*front
    # Initial clearance is a short pull along the hinge pin, or along the
    # local +Z of a cap. The offset dies away as parts fan into the free side.
    if cover and l['cap']:
        lead = q @ Vector((0,0,1))
    elif l.get('proximal',{}).get('axis'):
        lead = q @ Vector(l['proximal']['axis'])
        if lead.dot(travel) < 0:
            lead = -lead
    else:
        lead = travel.normalized()
    return travel, lead*.011


def flight(k, duration):
    """Distance from the pin, local clearance and uniform size. k=0 at seat."""
    if k < 0:
        u = min(1.,-k/SETTLE)
        return .014 * math.sin(math.pi*u)*(1-u), 0., 1.
    t = min(1., k/duration)
    x = smooth(t)
    return x, smooth(t/PIN_CLEAR)*(1-x), 1-span(t,SHRINK_FROM,SHRINK_TO)


def srgb(hexcode):
    def linear(x):
        return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
    return tuple(linear(x/255) for x in bytes.fromhex(hexcode))


class Replay:
    def __init__(self, opt):
        import bpy
        import blender_hand_video as deck
        from lineage_cover import MATERIALS
        from mathutils import Vector,Quaternion
        self.deck = deck
        rig = read(BUILD/'replay.json')
        self.parts, self.states, self.edits = rig['parts'],rig['states'],rig['edits']
        # Zero frames invokes the actual deck scene builder without entering
        # its animation loop. This imports the same OBJ smoothing, styled
        # materials, camera-parented four lights, world and colour management.
        deck.render(BUILD,opt.out,opt.width,opt.height,opt.samples,'0:0',opt.device)
        self.scene = sc = bpy.context.scene
        if opt.device=='gpu':
            if sc.cycles.device!='GPU':
                raise RuntimeError('No Cycles GPU selected. Use --device cpu for local tests.')
            sc.cycles.denoising_use_gpu = True
        else:
            sc.cycles.device='CPU'
            sc.cycles.denoising_use_gpu=False
        sc.render.fps = FPS
        self.cam = sc.camera
        self.cam.rotation_mode = 'QUATERNION'
        self.objects = {key:bpy.data.objects[key] for key in self.parts}
        self.pose = {}
        self.shaders = {}
        self.red = srgb(ACCENT)
        self.tint = {}
        for key,o in self.objects.items():
            data = self.parts[key]
            p,q,c = Vector(data['pos']),Quaternion(data['quat']),Vector(data['centre'])
            self.pose[key]=(p,q,c)
            o.location, o.rotation_quaternion = p,q
            mat = o.active_material.copy()
            o.active_material = mat
            bs = mat.node_tree.nodes['Principled BSDF'].inputs
            bs['Emission Color'].default_value=(*self.red,1.)
            self.shaders[key] = bs,MATERIALS[data['material']][0]
        self.keys = {}
        for i,e in enumerate(self.edits):
            for old,new in e['changed'].items():
                src,dst = self.states[i][old], self.states[i+1][new]
                self.keys[dst] = prepare_morph(self.objects[dst],self.objects[src],
                                               self.parts[src],self.parts[dst])

    def light(self,key,weight):
        if self.tint.get(key)==weight:
            return
        self.tint[key]=weight
        bs,base = self.shaders[key]
        flash = max(0.,weight-1.)
        weight = min(1.,weight)
        bright = sum(base)>1
        # The white shells catch a strong softbox reflection under AgX.
        # Keep the requested sRGB in the emission and compensate the diffuse
        # lobe for highlight desaturation, retaining the lighter shell value.
        f = weight*(.992 if bright else .88)
        f = 1-(1-f)**(1.8 if bright else 1.)
        albedo = (.72 if bright else .34)
        color = [x*(1-f)+albedo*(y**1.55)*f for x,y in zip(base,self.red)]
        bs['Base Color'].default_value=(*color,1.)
        bs['Emission Strength'].default_value = weight*(.18 if bright else .11)+flash

    def place(self,key,weight=0.,offset=None,scale=1.):
        o = self.objects[key]
        p,q,c = self.pose[key]
        o.hide_render=False
        o.scale=(scale,)*3
        o.rotation_quaternion=q
        o.location=p if offset is None else p+offset+(q@c)*(1-scale)
        if key in self.keys:
            self.keys[key].value=0.
        self.light(key,weight)

    def morph(self,src,dst,t,weight):
        from mathutils import Vector
        n = self.parts[src]['name']
        lift = 0.
        if n=='little_base':
            u = span(t,*BASE_SLIDE)
        elif n.startswith('ring'):
            u = span(t,*BEAM_GROW)
        elif n=='middle_link1':
            u = span(t,*FORK_RESIZE)
        else:
            u = span(t,*TIP_TRAVEL)
            lift = .011*(span(t,*TIP_LIFT)-span(t,*TIP_SEAT))
        # Keep the exact original triangulation until the deformation starts.
        # Transfer to the registered shape key in the same pin frame.
        key = src if u==0 else dst
        self.place(key,weight)
        obj = self.objects[key]
        p,q,_=self.pose[src]
        r,w,_=self.pose[dst]
        if 0 < u < 1:
            self.keys[dst].value=1-u
            obj.rotation_quaternion=q.slerp(w,u)
            obj.location=p.lerp(r,u)
            if n=='little_base':
                obj.location += Vector((.013,0.,.006))*math.sin(math.pi*u)
        if lift:
            obj.location.z += lift
            obj.location += (self.cam.rotation_quaternion @ Vector((1,0,0))) * (4.2*lift)

    def frame(self,k):
        cam = self.cam
        cam.location,rot=self.deck.camera_pose(view(k))
        cam.rotation_quaternion=rot
        # Track the centre of the mounting cylinder at exactly the same pixel.
        base=rot.inverted()@(-cam.location)
        cam.data.shift_y=BASE_Y-.5-base.y/base.z*CAM_DISTANCE/VIEW_HEIGHT
        for obj in self.objects.values():
            obj.hide_render=True
        i=sum(k>=s+EDIT for s in STARTS)
        if i==len(STARTS) or k<STARTS[i]:
            for key in self.states[i].values():
                self.place(key)
            return
        t=k-STARTS[i]
        e=self.edits[i]
        before,after=self.states[i:i+2]
        pulse=span(t,0,PULSE_PEAK)*(1.52-.59*span(t,PULSE_PEAK,PULSE_END))
        glow=1-span(t,FADE_START,EDIT)
        for name,key in before.items():
            if name in e['release']:
                age=t-e['release'][name]
                if age<0:
                    self.place(key,pulse)
                elif age<EXIT_FLIGHT:
                    self.fly(key,name,e['digit'],False,rot,age,EXIT_FLIGHT,pulse)
            elif name in e['changed']:
                self.morph(key,after[e['changed'][name]],t,WEAK*span(t,0,PULSE_PEAK)*glow)
            else:
                assert key==after[name]
                self.place(key)
        for name,contact in e['contact'].items():
            until=contact-t
            if until < FIRST_CONTACT-ARRIVE:
                strength=WEAK if name.startswith('palm_') else 1.
                self.fly(after[name],name,e['digit'],True,rot,until,FIRST_CONTACT-ARRIVE,strength*glow)

    def fly(self,key,name,digit,incoming,rot,age,duration,weight):
        drive,lead,scale=flight(age,duration)
        if scale<=0:
            return
        travel,initial=pick_path(name,digit,incoming,self.pose[key][1],self.parts[key],rot)
        self.place(key,weight,travel*drive+initial*lead,scale)


def ranges(spec):
    if spec is None:
        return list(range(N))
    indices=[]
    for item in spec.split(','):
        if ':' in item:
            a,b=map(int,item.split(':'))
            if not 0<=a<b<=N:
                raise ValueError(f'Invalid half-open range {item} for {N} frames')
            indices.extend(range(a,b))
        else:
            k=int(item)
            if not 0<=k<N:
                raise ValueError(f'Invalid frame {k}')
            indices.append(k)
    return sorted(set(indices))


def encode(out):
    import struct
    folder=out.with_suffix('.frames')
    size=None
    for k in range(N):
        path=folder/f'f{k:05d}.png'
        with path.open('rb') as fp:
            header=fp.read(26)
            if len(header)!=26 or header[1:4]!=b'PNG' or header[25]!=6:
                raise ValueError(f'Expected RGBA PNG at {path}')
            wh=struct.unpack('>II',header[16:24])
            size=size or wh
            fp.seek(-8,2)
            if wh!=size or fp.read(4)!=b'IEND':
                raise ValueError(f'Incomplete PNG or mixed frame sizes at {path}')
    w,h=size
    # Explicit numbered sequence and frame count protect parallel renders
    # against a missed range or stale PNGs left by a longer edit.
    subprocess.run([os.getenv('FFMPEG','ffmpeg'),'-y','-loglevel','error','-xerror','-framerate',str(PLAY_FPS),
                    '-start_number','0','-i',str(folder/'f%05d.png'),'-filter_complex',
                    f'color=black:s={w}x{h}:r={PLAY_FPS}[bg];[bg][0:v]overlay=shortest=1,setsar=1,format=yuv420p',
                    '-frames:v',str(N),'-c:v','libx264','-crf','18','-preset','slow',
                    '-movflags','+faststart',str(out)],check=True)


def render(opt):
    import bpy
    frames=ranges(opt.frames)
    rig=Replay(opt)
    folder=opt.out.with_suffix('.frames')
    for k in frames:
        rig.frame(k)
        rig.scene.render.filepath=str(folder/f'f{k:05d}.png')
        bpy.ops.render.render(write_still=True)
        print(f'Frame {k}  {k/FPS:.3f} s',flush=True)


def sheet(folder):
    """Review stills only. Labels never enter an encoded or individual frame."""
    from PIL import Image, ImageDraw, ImageFont
    out=ROOT/'animatic'
    out.mkdir(exist_ok=True)
    font_dir=Path('/usr/share/fonts/truetype/dejavu')
    timeface=ImageFont.truetype(str(font_dir/'DejaVuSansMono.ttf'),16)
    small=ImageFont.truetype(str(font_dir/'DejaVuSansMono.ttf'),13)
    w,h,columns,gap=384,216,6,2
    rows=math.ceil(len(SHEET_FRAMES)/columns)
    board=Image.new('RGB',(columns*(w+gap)-gap,rows*(h+gap)-gap),'#22262a')
    draw=ImageDraw.Draw(board)
    for i,k in enumerate(SHEET_FRAMES):
        with Image.open(folder/f'f{k:05d}.png') as im:
            black=Image.new('RGB',im.size,'black')
            black.paste(im,(0,0),im.getchannel('A'))
        key=k in KEY_FRAMES
        if key:
            assert black.size==(960,540)
            black.save(out/f'key_{KEY_FRAMES.index(k)+1}.png')
        x,y=(i%columns)*(w+gap),(i//columns)*(h+gap)
        board.paste(black.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+14,y+h-17),f'{k/FPS:05.2f} s',font=timeface,anchor='lm',
                  fill=('#ff7656' if key else '#e1e5ec'))
        draw.text((x+w-14,y+h-17),f'f{k:04d}',font=small,anchor='rm',fill='#9098a3')
    board.save(out/'sheet.png')


def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='action',required=True)
    sub.add_parser('export')
    sub.add_parser('sheet').add_argument('folder',type=Path,nargs='?',default=BUILD/'review.frames')
    r=sub.add_parser('render')
    r.add_argument('out',type=Path)
    r.add_argument('--width',type=int,default=1920)
    r.add_argument('--height',type=int,default=1080)
    r.add_argument('--samples',type=int,default=64)
    r.add_argument('--frames',help='zero-based a:b exclusive, or comma-separated frames/ranges')
    r.add_argument('--device',choices=['gpu','cpu'],default='gpu')
    r.add_argument('--encode-only',action='store_true')
    opt=p.parse_args(args)
    if opt.action=='export':
        export()
        return
    if opt.action=='sheet':
        sheet(opt.folder)
        return
    opt.out=opt.out.resolve()
    if opt.encode_only:
        if opt.frames:
            p.error('Encode after all ranges have finished.')
        encode(opt.out)
    else:
        if opt.width*9!=opt.height*16:
            p.error('Use a 16:9 frame for the locked composition.')
        render(opt)
        if opt.frames is None:
            encode(opt.out)


if __name__=='__main__':
    main()
