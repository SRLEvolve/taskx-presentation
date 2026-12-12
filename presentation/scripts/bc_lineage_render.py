"""Offline MuJoCo -> Blender Cycles -> HTML sprite sheets for the BC lineage.

python -I bc_lineage_render.py export WORK --tree TREE
blender -b -t 16 --python-exit-code 1 -P bc_lineage_render.py -- render WORK [--cpu]
python -I bc_lineage_render.py pack WORK
See figures/bc_lineage/README.md. Export and pack require MuJoCo, SciPy,
NumPy and Pillow in the external Python. The Blender pass only needs its own Python.
All poses are forward kinematics for illustration, not controller rollouts.
"""
import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREE = Path('/home/patrik/rwr/taskx_reduced_hands/evo_bridge/root/evolution/20261212-0152-tree_e54d')
PATH = ['93f4', '838c', '6b4d', 'a716', '9d78']
STEPS = 36
SIZE = 896
# camera looking towards the palm, in millimetres relative to the wrist
TARGET = (-7, 9, 93)
AZ, EL, FIELD = 28, 15, 215


def export(work, tree):
    import mujoco as mj
    import numpy as np
    import xml.etree.ElementTree as ET
    from scipy.spatial.transform import Rotation

    nodes = {}
    for file in sorted((tree / 'nodes').glob('*.json')):
        n = json.loads(file.read_text())
        nodes[n['id'][-4:]] = n
    assert len(nodes) == 11
    jobs, shapes, metadata = {}, {}, {}
    for key, n in nodes.items():
        xml = tree / 'designs' / n['id'] / '2_design' / 'model.xml'
        m = mj.MjModel.from_xml_path(str(xml))
        d = mj.MjData(m)
        motors = [p.get('joint') for p in ET.parse(xml).findall('actuator/position')]
        assert m.nu == len(motors)
        parent = (n['parent'] or '')[-4:]
        if key in PATH:
            i = PATH.index(key)
            assert parent == (PATH[i-1] if i else '') and len(motors) == 16-i
        metadata[key] = dict(parent=parent, motors=motors, fitness=n['fitness']['mean'],
                             decision=(n['decision'] or {}).get('verdict', 'seed'))
        print(key, parent, len(motors), metadata[key]['fitness'], metadata[key]['decision'])
        for g in range(m.ngeom):
            name = m.geom(g).name
            if m.geom_type[g] == mj.mjtGeom.mjGEOM_MESH:
                h = m.geom_dataid[g]
                a, b = m.mesh_vertadr[h], m.mesh_faceadr[h]
                shape = dict(vertices=(1000*m.mesh_vert[a:a+m.mesh_vertnum[h]]).tolist(),
                             faces=m.mesh_face[b:b+m.mesh_facenum[h]].tolist())
            else:
                assert m.geom_type[g] in (mj.mjtGeom.mjGEOM_CAPSULE, mj.mjtGeom.mjGEOM_CYLINDER)
                shape = dict(size=(1000*m.geom_size[g,:2]).tolist())
            shapes.setdefault(key, {})[name] = shape

        def pose(label, angles=None, blue=(), partner=()):
            mj.mj_resetData(m, d)
            joints = {'thumb_flex1': -20, 'thumb_flex2': 17, 'thumb_flex3': 18,
                      'thumb_flex4': 12, 'index_flex1': 2, 'middle_flex1': -5,
                      'little_flex1': -5, **(angles or {})}
            for j in range(m.njnt):
                angle = math.radians(joints.get(m.joint(j).name, 0))
                if m.jnt_limited[j]:
                    assert m.jnt_range[j,0] <= angle <= m.jnt_range[j,1]
                    d.qpos[m.jnt_qposadr[j]] = angle
            for i in range(m.neq):
                assert m.eq_type[i] == mj.mjtEq.mjEQ_JOINT
                a, b = m.jnt_qposadr[m.eq_obj1id[i]], m.jnt_qposadr[m.eq_obj2id[i]]
                d.qpos[a] = np.polynomial.polynomial.polyval(d.qpos[b], m.eq_data[i,:5])
            mj.mj_forward(m, d)
            origin = d.geom('mount_flange').xpos.copy()
            objects = {}
            for g in range(m.ngeom):
                name = m.geom(g).name
                rot = Rotation.from_matrix(d.geom_xmat[g].reshape(3,3))
                xyz = (d.geom_xpos[g]-origin)*1000
                link = name.removesuffix('_geom').replace('_link','')
                mat = ('blue' if link in blue else 'partner' if link in partner else
                       'metal' if name == 'mount_flange' else 'white')
                objects[name] = [xyz.tolist(), np.roll(rot.as_quat(),1).tolist(), mat]
            marks = {m.joint(j).name: ((d.xanchor[j]-origin)*1000).tolist() for j in range(1,m.njnt)}
            marks['base'] = ((d.body('ring_base').xpos-origin)*1000).tolist() if 'ring_link1_geom' in objects else []
            jobs[label] = dict(key=key, objects=objects, marks=marks)

        pose('tree_'+key)
        for j in range(STEPS+1):
            u = j/STEPS
            if key == '838c':
                pose(f'ring{j}', {'ring_flex2': 55*u}, ['ring3'], ['ring2'])
            if key == '6b4d':
                pose(f'little{j}', {'little_flex2': 65*u}, ['little3'], ['little2'])
                pose(f'side{j}', {'ring_flex1': -9+20*u}, ['ring1'])
            if key == '9d78' and j <= 24:
                # Stop before the curling ring tip obscures the other knuckle.
                pose(f'pair{j}', {'ring_flex2': 45*u}, ['middle2'], ['ring2'])
        if key == 'a716':
            pose('fixed', blue=['ring1'])
        if key == '9d78':
            pose('end', {'ring_flex2': 6, 'little_flex2': 6, 'index_flex2': 8,
                         'middle_flex3': 8}, ['ring1','ring3','middle2','little3'])
    for i, name in enumerate(('ring_flex3','little_flex3','ring_flex1','middle_flex2')):
        assert set(metadata[PATH[i]]['motors']) - set(metadata[PATH[i+1]]['motors']) == {name}
    (work/'scene.json').write_text(json.dumps(dict(jobs=jobs, shapes=shapes, nodes=metadata)))


def render(args):
    import bpy
    from mathutils import Vector, Quaternion
    from bpy_extras.object_utils import world_to_camera_view

    work = args.work
    data = json.loads((work/'scene.json').read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    def add(name, obj):
        o = bpy.data.objects.new(name, obj)
        scene.collection.objects.link(o)
        return o
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = args.samples
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.use_adaptive_sampling = False
    scene.render.use_persistent_data = True
    if not args.cpu:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for backend in ('OPTIX','CUDA'):
            try:
                prefs.compute_device_type = backend
                prefs.get_devices()
            except TypeError:
                continue
            if any(dev.type == backend for dev in prefs.devices):
                for dev in prefs.devices:
                    dev.use = dev.type == backend
                scene.cycles.device = 'GPU'
                scene.cycles.denoising_use_gpu = True
                print('Cycles on', backend)
                break
    scene.render.film_transparent = True
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.world = bpy.data.worlds.new('studio')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.02,.02,.025,1)
    cam = add('camera', bpy.data.cameras.new('camera'))
    scene.camera = cam
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = FIELD/1000
    cam.data.clip_start = .005
    a, e = math.radians(args.az), math.radians(args.el)
    eye = Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)))
    target = Vector(TARGET)/1000
    cam.location = target + eye*.5
    cam.rotation_euler = (-eye).to_track_quat('-Z','Y').to_euler()
    def area(name, xyz, energy, size, rgb=(1,1,1)):
        light = bpy.data.lights.new(name,'AREA')
        s = .42
        light.energy, light.size, light.color = energy*s*s, size*s, rgb
        obj = add(name,light)
        x,y,z = xyz
        obj.location = target+cam.rotation_euler.to_matrix() @ Vector((x,z,-y))*s
        obj.rotation_euler = (target-obj.location).to_track_quat('-Z','Y').to_euler()
    area('key',(-.5,-.9,1),60,.6)
    area('fill',(.7,-.8,.3),15,.8,(.9,.95,1))
    area('left rim',(-.6,.8,.6),45,.4,(.85,.9,1))
    area('right rim',(.6,.8,.6),45,.4,(1,.95,.9))
    materials = {}
    def material(name, rgb, rough, metal=0, coat=0):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        b = mat.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*rgb,1)
        b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        b.inputs['Coat Weight'].default_value = coat
        materials[name] = mat
    material('white',(.62,.62,.60),.55)
    material('graphite',(.055,.062,.075),.42,0,.25)
    material('metal',(.62,.64,.67),.35,1)
    material('blue',(.004,.112,.82),.36,0,.16)
    material('partner',(.016,.235,.93),.4,0,.14)

    def capsule(r,h):
        # Lathe a true capsule. A narrow graphite seam marks the link
        # boundaries even when the aligned capsules overlap at their ends.
        n = 64
        def cap(i):
            angle = math.pi*i/40
            return (r*math.cos(angle), math.copysign(h, i)+r*math.sin(angle))
        rows = [cap(i) for i in range(-19,0)] + [(r,-h),(r,-h+1.8),(r,-h+4.4),(r,h)]
        rows += [cap(i) for i in range(1,20)]
        v = [(rad*math.cos(k*math.tau/n),rad*math.sin(k*math.tau/n),z)
             for rad,z in rows for k in range(n)]
        f, grey = [], []
        for i in range(len(rows)-1):
            for k in range(n):
                a, b = i*n+k, i*n+(k+1)%n
                if i == 20:
                    grey.append(len(f))
                f.append((a,b,b+n,a+n))
        for i, z in [(0,-h-r), (len(rows)-1,h+r)]:
            v.append((0,0,z))
            for k in range(n):
                a,b = i*n+k,i*n+(k+1)%n
                f.append((a,b,len(v)-1) if i else (b,a,len(v)-1))
        return v,f,grey

    objects = {}
    def build(name,shape):
        geo = bpy.data.meshes.new(name)
        o = add(name,geo)
        smooth = 'link' in name
        grey = []
        if smooth:
            v,f,grey = capsule(*shape['size'])
        elif name == 'mount_flange':
            r,h = shape['size']
            n = 96
            v = [(r*math.cos(k*math.tau/n),r*math.sin(k*math.tau/n),z)
                 for z in (-h,h) for k in range(n)]
            f = [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
            f += [tuple(reversed(range(n))),tuple(range(n,2*n))]
        else:
            v,f = shape['vertices'],shape['faces']
        geo.from_pydata([Vector(x)/1000 for x in v],[],f)
        geo.update()
        geo.materials.append(materials['white'])
        geo.materials.append(materials['graphite'])
        if smooth:
            geo.polygons.foreach_set('use_smooth',[True]*len(f))
            for j in grey:
                geo.polygons[j].material_index = 1
        else:
            bevel = o.modifiers.new('edge highlights','BEVEL')
            bevel.width,bevel.segments,bevel.limit_method = .0008,4,'ANGLE'
            bevel.harden_normals = True
            o.modifiers.new('normals','WEIGHTED_NORMAL')
        o.rotation_mode = 'QUATERNION'
        return o

    def project(xyz):
        p = world_to_camera_view(scene,cam,Vector(xyz)/1000)
        return [round(p.x,6),round(1-p.y,6)]
    bpy.context.view_layer.update()
    points = {}
    for label,job in data['jobs'].items():
        small = label.startswith('tree_') and label[5:] not in ('93f4','a716')
        scene.render.resolution_x = scene.render.resolution_y = min(args.size,320) if small else args.size
        points[label] = {k:project(v) for k,v in job['marks'].items() if v}
        if args.only and label not in args.only:
            continue
        path = work/(label+'.png')
        if args.resume and path.exists():
            continue
        for obj in objects.values():
            obj.hide_render = True
        for name,(xyz,q,colour) in job['objects'].items():
            shape = data['shapes'][job['key']][name]
            key = (name,json.dumps(shape))
            if key not in objects:
                objects[key] = build(name,shape)
            obj = objects[key]
            obj.hide_render = False
            obj.location = Vector(xyz)/1000
            obj.rotation_quaternion = Quaternion(q)
            obj.data.materials[0] = materials[colour]
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        print('Rendered',label,flush=True)
    (work/'points.json').write_text(json.dumps(points))


def pack(work):
    """Keep the whole palm in the stills, and only the changing region per motion."""
    from PIL import Image
    import numpy as np
    import shutil

    dest = ROOT/'figures'/'bc_lineage'
    nodes = json.loads((work/'scene.json').read_text())['nodes']
    projected = json.loads((work/'points.json').read_text())
    manifest = dict(regions={}, frames={}, size=SIZE, steps=STEPS)
    for font in ('Inter-Regular.ttf','Inter-SemiBold.ttf'):
        shutil.copyfile(ROOT/'template'/'fonts'/font, dest/font)
    def frame(name, size):
        with Image.open(work/(name+'.png')) as rgba:
            assert rgba.mode == 'RGBA' and rgba.width == rgba.height >= size
            box = rgba.getbbox()
            assert min(*box[:2], rgba.width-box[2], rgba.height-box[3]) > 0, (name,box)
            rgb = Image.new('RGB',rgba.size)
            rgb.paste(rgba,mask=rgba.getchannel('A'))
            return rgb.resize((size,size), Image.Resampling.LANCZOS)
    def sheet(file, names, cols, size, crop=None):
        x,y,w,h = crop or (0,0,size,size)
        atlas = Image.new('RGB',(w*cols,h*math.ceil(len(names)/cols)))
        if crop:
            # Ease the moving shadow back into the resting hand in the outer
            # 32 px of the patch. All moving links stay inside this margin.
            base = frame(file+'0',size).crop((x,y,x+w,y+h))
            yy,xx = np.indices((h,w))
            distance = np.minimum(np.minimum(xx,w-1-xx),np.minimum(yy,h-1-yy))
            alpha = np.clip(distance/32,0,1)
            mask = Image.fromarray(np.rint(255*alpha**2*(3-2*alpha)).astype('uint8'))
        for i,name in enumerate(names):
            u,v = w*(i%cols), h*(i//cols)
            patch = frame(name,size).crop((x,y,x+w,y+h))
            if crop:
                patch = Image.composite(patch,base,mask)
            atlas.paste(patch,(u,v))
            manifest['regions'][name] = [file,u,v,w,h,x,y,size]
        atlas.save(dest/(file+'.webp'),quality=96,method=4)
    sheet('tree', ['tree_'+k for k in nodes if k not in ('93f4','a716')],3,320)
    sheet('still',['tree_93f4','tree_a716','fixed','end','ring0','little0','side0','pair0'],4,SIZE)
    for group, crop, anchors in [
        ('ring',(128,16,528,624),['ring_flex2','ring_flex3']),
        ('little',(0,208,544,544),['little_flex2','little_flex3']),
        ('side',(80,0,448,640),['base']),
        ('pair',(128,0,672,640),['ring_flex2','middle_flex2'])]:
        count = 24 if group == 'pair' else STEPS
        sheet(group,[group+str(i) for i in range(1,count+1)],6,SIZE,crop)
        for i in range(count+1):
            name = group+str(i)
            manifest['frames'][name] = [projected[name][a] for a in anchors]
    manifest['frames']['fixed'] = [projected['fixed']['base']]
    manifest['frames']['end'] = [projected['end'][a] for a in
                                 ('ring_flex3','little_flex3','base','middle_flex2')]
    index = dest/'index.html'
    html = index.read_text()
    start = html.index('/*ATLAS*/') + len('/*ATLAS*/')
    end = html.index('/*END*/',start)
    index.write_text(html[:start]+json.dumps(manifest,separators=(',',':'))+html[end:])
    total = sum(f.stat().st_size for f in dest.iterdir() if f.suffix in ('.ttf','.html','.webp'))
    print(f'HTML with assets: {total:,} bytes')
    assert total < 8_000_000


def main():
    argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=['export','render','pack'])
    p.add_argument('work', type=Path)
    p.add_argument('--tree',type=Path,default=TREE)
    p.add_argument('--cpu',action='store_true')
    p.add_argument('--az',type=float,default=AZ)
    p.add_argument('--el',type=float,default=EL)
    p.add_argument('--size',type=int,default=SIZE)
    p.add_argument('--samples',type=int,default=24)
    p.add_argument('--only',nargs='+')
    p.add_argument('--resume',action='store_true')
    args = p.parse_args(argv)
    args.work = args.work.resolve()
    args.work.mkdir(parents=True,exist_ok=True)
    if args.mode == 'export':
        export(args.work,args.tree)
    elif args.mode == 'render':
        render(args)
    else:
        pack(args.work)


if __name__ == '__main__':
    main()
