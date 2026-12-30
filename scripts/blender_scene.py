"""Runs inside Blender: blender -b --factory-startup -P blender_scene.py -- SCENE.npz OUTDIR [SPP] [W H]
SCENE.npz: V (frames, verts, 3) y up z forward in metres, quads, mat (per quad: 0 skin 1 white of eye 2 iris 3 pupil 4 teeth 5 gums 6 tongue 7 cap), bg (frames, 3), cam (frames, 3): x, y, half height."""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; Z = np.load(a[0]); out = os.path.abspath(a[1]); spp = int(a[2]) if len(a) > 2 else 24; W, H = (int(a[3]), int(a[4])) if len(a) > 4 else (720, 1280); os.makedirs(out, exist_ok=True)
S = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
V = Z['V']; Q = Z['quads']; M = Z['mat']; sw = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1).astype(np.float32)
me = bpy.data.meshes.new('h'); me.from_pydata(sw(V[0]).tolist(), [], [[int(i) for i in q if i >= 0] for q in Q]); ob = bpy.data.objects.new('h', me); S.collection.objects.link(ob); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
def mat(n, c, r, s=.35, coat=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; b.inputs['Specular IOR Level'].default_value = s; b.inputs['Coat Weight'].default_value = coat; return m
for m in (mat('skin', (.36, .36, .365), .62, .3), mat('white', (.62, .62, .62), .25, .5, .3), mat('iris', (.12, .12, .13), .3), mat('pupil', (.006, .006, .006), .2), mat('teeth', (.80, .79, .76), .28, .5), mat('gums', (.20, .13, .13), .4), mat('tongue', (.30, .15, .15), .42), mat('cap', (.30, .30, .305), .7, .2)): me.materials.append(m)
me.polygons.foreach_set('material_index', M.astype(np.int32)); me.update()
bgm = bpy.data.materials.new('bg'); bgm.use_nodes = True; nt = bgm.node_tree; nt.nodes.clear(); em = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], o.inputs[0])
p = bpy.data.meshes.new('b'); p.from_pydata([(-3, 1.2, -3), (3, 1.2, -3), (3, 1.2, 3), (-3, 1.2, 3)], [], [(0, 1, 2, 3)]); p.materials.append(bgm); bo = bpy.data.objects.new('b', p); S.collection.objects.link(bo)
for at in ('visible_diffuse', 'visible_glossy', 'visible_shadow'): setattr(bo, at, False)
c = bpy.data.cameras.new('c'); c.lens = 85; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; co = bpy.data.objects.new('c', c); S.collection.objects.link(co); S.camera = co; co.rotation_euler = (np.pi / 2, 0, 0)
def area(n, loc, e, size, tgt=(0, 0, .24)):
    l = bpy.data.lights.new(n, 'AREA'); l.energy = e; l.size = size; q = bpy.data.objects.new(n, l); S.collection.objects.link(q); q.location = loc
    from mathutils import Vector as Ve; q.rotation_euler = (Ve(tgt) - Ve(loc)).to_track_quat('-Z', 'Y').to_euler()
area('key', (-.55, -1.1, .62), 13, .55); area('fill', (.8, -1.0, .25), 4.5, .9); area('mouth', (0, -1.3, .22), 3.2, .35); area('rim', (.5, .7, .7), 7, .5)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .5, .5, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .35
S.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; dev = None
for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):                # first graphics card type that works, otherwise the processor
    try: pr.compute_device_type = kind; pr.get_devices()
    except Exception: continue
    if any(d.type == kind for d in pr.devices): dev = kind; [setattr(d, 'use', d.type == kind) for d in pr.devices]; break
S.cycles.device = 'GPU' if dev else 'CPU'; print('@@ device', dev or 'CPU')
S.cycles.samples = spp; S.cycles.use_denoising = True; S.cycles.denoiser = 'OPTIX' if dev == 'OPTIX' else 'OPENIMAGEDENOISE'; S.cycles.max_bounces = 4; S.render.use_persistent_data = True
S.view_settings.view_transform = 'Standard'; S.render.resolution_x, S.render.resolution_y = W, H; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.compression = 15
sel = Z['frames'] if 'frames' in Z.files else np.arange(len(V))
for i in sel:
    fp = os.path.join(out, f'f{i:04d}.png')
    if os.path.exists(fp): continue
    me.vertices.foreach_set('co', sw(V[i]).ravel()); me.update(); x, y, hh = Z['cam'][i]; co.location = (x, -hh * 2 * 85 / 36, y); em.inputs[0].default_value = (*Z['bg'][i], 1); S.render.filepath = fp; bpy.ops.render.render(write_still=True)
print('@@ done', len(sel))
