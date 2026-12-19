"""Cape Jones vs Pantera in ONE 3D shot: full skeleton, real cloth cape.

The in-engine capture (capture_wh_fight.mjs) shows the game's current Cape: his body stays
upright and his cape is a stiff slab skinned to his torso. This builds the shot to the
standard instead:
  * Cape = his own fight model, roster/cyborg-x/attires/attire1/model-rigged-refit.glb
    (50-bone Mixamo-named skeleton) driving CMU mocap 135_04 boxing (already on the rig;
    CMU licence: free incl. commercial, credit mocap.cs.cmu.edu).
  * His sculpted cape faces are found by their colour in his own texture and removed, and a
    real cloth cape (Blender cloth sim, pinned at the shoulders to Spine2, colliding with his
    body) is hung in their place, sized from the removed faces.
  * Pantera = game/assets/models/pantera.glb (49-bone, same bone names, T-pose like Cape).
    The same mocap is RETARGETED in world space per bone (delta from each rig's own rest),
    with Pantera turned to face the same way while baking, then turned to face Cape. Offset
    in time so they don't mirror each other.
  * Lit in EEVEE (real-time): dark arena, warm lamps, orange ring, bloom, like the game.
Run (meshopt already decoded with realtime/decode_meshopt.mjs):
  blender -b --factory-startup -P cape_cloth_fight.py -- <cape.glb> <pantera.glb> <outdir> [--frames 120] [--only 1,40,80]
"""
import bpy, bmesh, sys, os, math, mathutils, numpy as np
A = sys.argv[sys.argv.index('--') + 1:]
CAPE, PANT, OUT = A[0], A[1], A[2]
def opt(k, d):
    return type(d)(A[A.index(k) + 1]) if k in A else d
NF = opt('--frames', 120); ONLY = opt('--only', '')
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, NF
def imp(f):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
    return [o for o in bpy.data.objects if o in new and o.name in bpy.data.objects]
def log(*a): print('CCF', *a, flush=True)

# ---------- Cape ----------
cape_objs = imp(CAPE)
carm = [o for o in cape_objs if o.type == 'ARMATURE'][0]
body = max([o for o in cape_objs if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
act = carm.animation_data.action
for fc in act.fcurves: fc.modifiers.new('CYCLES')
log('cape action', act.name, act.frame_range[:])
# find the sculpted cape by colour in his own texture
img = [n.image for m in body.data.materials for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'][0]
W, H = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, img.channels)[:, :, :3]
me = body.data; uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
ls = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls)
lt = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
fuv = np.add.reduceat(uv, ls) / lt[:, None]
cx = np.clip((fuv[:, 0] % 1) * (W - 1), 0, W - 1).astype(int); cy = np.clip((fuv[:, 1] % 1) * (H - 1), 0, H - 1).astype(int)
lum = px[cy, cx] @ np.array([0.2126, 0.7152, 0.0722])
cen = np.zeros(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('center', cen); cen = cen.reshape(-1, 3)
sp2 = carm.data.bones['Spine2'].head_local; neck = carm.data.bones['Neck'].head_local
capef = (lum < 0.06) & (cen[:, 2] < neck.z + 0.02) & (cen[:, 1] > sp2.y - 0.02)
cv = cen[capef]
log('cape faces', int(capef.sum()), 'of', len(capef), 'x', cv[:, 0].min(), cv[:, 0].max(), 'y', cv[:, 1].min(), cv[:, 1].max(), 'z', cv[:, 2].min(), cv[:, 2].max())
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(capef)[0]], context='FACES'); bm.to_mesh(me); bm.free()
dec = body.modifiers.new('dec', 'DECIMATE'); dec.ratio = opt('--decimate', 0.12)
bpy.context.view_layer.objects.active = body
mods = [m.name for m in body.modifiers]
# decimate must come before the armature
while body.modifiers[0].name != 'dec': bpy.ops.object.modifier_move_up(modifier='dec')
bpy.ops.object.modifier_apply(modifier='dec')
log('body verts after decimate', len(body.data.vertices))
col = body.modifiers.new('col', 'COLLISION'); body.collision.thickness_outer = 0.012; body.collision.cloth_friction = 5

# real cloth cape, sized from the faces it replaces
x0, x1 = cv[:, 0].min(), cv[:, 0].max(); z1 = neck.z - 0.04; z0 = max(cv[:, 2].min(), 0.2)
yb = cv[:, 1].min() + 0.03
COLS, ROWS = 18, 30
cm = bpy.data.meshes.new('CapeCloth'); verts = []; faces = []
for r in range(ROWS + 1):
    t = r / ROWS; z = z1 - t * (z1 - z0)
    half = (0.20 + t * ((x1 - x0) / 2 - 0.20)) if r else 0.20       # narrow at the shoulders, flaring to the hem
    for c in range(COLS + 1):
        u = c / COLS * 2 - 1; x = u * half
        y = yb + 0.06 * (1 - u * u) * (1 - t) + 0.02 * t             # wraps the back at the top
        verts.append((x, y, z))
for r in range(ROWS):
    for c in range(COLS):
        i = r * (COLS + 1) + c; faces.append((i, i + 1, i + COLS + 2, i + COLS + 1))
cm.from_pydata(verts, [], faces); cm.update()
cape = bpy.data.objects.new('CapeCloth', cm); sc.collection.objects.link(cape)
cape.parent = carm; pin = cape.vertex_groups.new(name='pin'); sg = cape.vertex_groups.new(name='Spine2')
for i in range(len(verts)):
    r = i // (COLS + 1); sg.add([i], 1.0, 'REPLACE')
    if r == 0: pin.add([i], 1.0, 'REPLACE')
    elif r == 1: pin.add([i], 0.5, 'REPLACE')
am = cape.modifiers.new('arm', 'ARMATURE'); am.object = carm
sub = cape.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
cl = cape.modifiers.new('cloth', 'CLOTH'); s = cl.settings
s.quality = 10; s.mass = 0.25; s.tension_stiffness = 25; s.compression_stiffness = 25; s.bending_stiffness = 0.4
s.air_damping = 1.5; s.vertex_group_mass = 'pin'; s.pin_stiffness = 1.0
cl.collision_settings.use_collision = True; cl.collision_settings.distance_min = 0.008
cl.collision_settings.use_self_collision = False
cl.point_cache.frame_start = 1; cl.point_cache.frame_end = NF
# put subsurf after cloth
bpy.context.view_layer.objects.active = cape
bpy.ops.object.modifier_move_down(modifier='sub')
sol = cape.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.006
mat = bpy.data.materials.new('CapeCloth'); mat.use_nodes = True; nt = mat.node_tree
bs = nt.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (0.012, 0.010, 0.016, 1)
bs.inputs['Roughness'].default_value = 0.42
for k in ('Sheen Weight', 'Sheen'):
    if k in bs.inputs: bs.inputs[k].default_value = 0.6
geo = nt.nodes.new('ShaderNodeNewGeometry'); lin = nt.nodes.new('ShaderNodeBsdfPrincipled')
lin.inputs['Base Color'].default_value = (0.16, 0.03, 0.22, 1); lin.inputs['Roughness'].default_value = 0.35   # purple lining
mix = nt.nodes.new('ShaderNodeMixShader'); out = nt.nodes['Material Output']
nt.links.new(geo.outputs['Backfacing'], mix.inputs[0]); nt.links.new(bs.outputs[0], mix.inputs[1]); nt.links.new(lin.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
cape.data.materials.append(mat)

# ---------- Pantera: retarget the same mocap, world space, per bone ----------
pobjs = imp(PANT)
parm = [o for o in pobjs if o.type == 'ARMATURE'][0]
parm.animation_data_clear() if parm.animation_data else None
for o in (carm, parm): o.rotation_mode = 'XYZ'
# make Pantera face the way Cape faces (-Y) before baking: compare where each rig's LeftArm points
def side(arm):
    b = arm.data.bones['LeftArm']; return (arm.matrix_world @ b.tail_local - arm.matrix_world @ b.head_local).x
if (side(parm) > 0) != (side(carm) > 0): parm.rotation_euler.z += math.pi
body_p = [o for o in pobjs if o.type == 'MESH']
bpy.context.view_layer.update()
hc = (carm.matrix_world @ carm.data.bones['Head'].head_local).z; hp = (parm.matrix_world @ parm.data.bones['Head'].head_local).z
kscale = hp / hc; OFF = opt('--offset', 24)
order = [b.name for b in parm.data.bones if b.name in carm.data.bones]
for pb in parm.pose.bones: pb.rotation_mode = 'QUATERNION'
own = {a.name.split('_')[0]: a for a in bpy.data.actions if a.name.endswith('_' + parm.name)}
USE_OWN = all(k in own for k in ('idle', 'medium', 'heavy', 'hit'))
if USE_OWN:   # the game's own Pantera fight clips: play them in order on his own rig (no retarget)
    order = []
    parm.animation_data_create(); tr = parm.animation_data.nla_tracks.new(); t = 1
    for k in opt('--pseq', 'idle,block,hit,medium,heavy,light,idle,idle').split(','):
        a = own[k]; st = tr.strips.new(k, int(t), a); st.extrapolation = 'HOLD_FORWARD' if k == 'idle' else 'NOTHING'
        t = st.frame_end + 1
    log('pantera plays his own clips', list(own), 'until frame', t)
hips_rest_c = carm.matrix_world @ carm.data.bones['Hips'].head_local; hips_rest_p = parm.matrix_world @ parm.data.bones['Hips'].head_local
for f in (range(1, NF + 1) if not USE_OWN else []):
    sc.frame_set(((f + OFF - 1) % NF) + 1)   # source frame, cyclic
    srcw = {n: (carm.matrix_world @ carm.pose.bones[n].matrix) for n in order}
    sc.frame_set(f)
    for n in order:
        cb = carm.data.bones[n]; pbone = parm.data.bones[n]; pb = parm.pose.bones[n]
        delta = srcw[n].to_quaternion() @ (carm.matrix_world @ cb.matrix_local).to_quaternion().inverted()
        want = delta @ (parm.matrix_world @ pbone.matrix_local).to_quaternion()
        cur = parm.matrix_world @ pb.matrix
        loc = cur.translation
        if n == 'Hips':
            loc = hips_rest_p + (srcw[n].translation - hips_rest_c) * kscale
        m = mathutils.Matrix.Translation(loc) @ want.to_matrix().to_4x4()
        pb.matrix = parm.matrix_world.inverted() @ m
        bpy.context.view_layer.update()
        pb.keyframe_insert('rotation_quaternion', frame=f)
        if n == 'Hips': pb.keyframe_insert('location', frame=f)
log('pantera retargeted', len(order), 'bones x', NF, 'frames, scale', round(kscale, 3))
# stage them facing each other
GAP = opt('--gap', 0.95)
carm.location = (-GAP, 0, 0); carm.rotation_euler.z += math.radians(90)
parm.location = (GAP, 0, 0); parm.rotation_euler.z -= math.radians(90)

# ---------- arena, lights, camera (EEVEE) ----------
w = bpy.data.worlds.new('night'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.022, 0.07, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
bpy.ops.mesh.primitive_plane_add(size=30); fl = bpy.context.object
fm = bpy.data.materials.new('floor'); fm.use_nodes = True; b = fm.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.05, 0.035, 0.04, 1); b.inputs['Roughness'].default_value = 0.28; fl.data.materials.append(fm)
bpy.ops.mesh.primitive_torus_add(major_radius=2.6, minor_radius=0.012, location=(0, 0, 0.005)); ring = bpy.context.object
rm = bpy.data.materials.new('ring'); rm.use_nodes = True; e = rm.node_tree.nodes.new('ShaderNodeEmission')
e.inputs[0].default_value = (1.0, 0.42, 0.12, 1); e.inputs[1].default_value = 6
rm.node_tree.links.new(e.outputs[0], rm.node_tree.nodes['Material Output'].inputs[0]); ring.data.materials.append(rm)
for i, (x, y) in enumerate([(-3.5, 3.5), (3.5, 3.5), (0, -5)]):
    L = bpy.data.lights.new('lamp%d' % i, 'POINT'); L.energy = 900 if i < 2 else 350; L.color = (1, 0.62, 0.32) if i < 2 else (0.6, 0.55, 1)
    L.shadow_soft_size = 0.3; o = bpy.data.objects.new(L.name, L); o.location = (x, y, 3.2); sc.collection.objects.link(o)
K = bpy.data.lights.new('rim', 'SPOT'); K.energy = 1200; K.color = (0.7, 0.5, 1); K.spot_size = math.radians(50)
ko = bpy.data.objects.new('rim', K); ko.location = (0, 4.5, 3.5); sc.collection.objects.link(ko)
tr = ko.constraints.new('TRACK_TO'); tgt = bpy.data.objects.new('aim', None); tgt.location = (0, 0, 1.0); sc.collection.objects.link(tgt); tr.target = tgt
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 32
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt
for f, (x, y, z) in ((1, (1.4, -4.4, 1.25)), (NF, (0.5, -3.3, 1.05))):
    cam.location = (x, y, z); cam.keyframe_insert('location', frame=f)
ee = sc.eevee
for k, v in (('use_bloom', True), ('bloom_intensity', 0.06), ('use_gtao', True), ('use_ssr', True), ('use_soft_shadows', True), ('taa_render_samples', 32)):
    if hasattr(ee, k): setattr(ee, k, v)
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = opt('--w', 1280); sc.render.resolution_y = opt('--h', 720)
sc.view_settings.view_transform = 'Filmic' if 'Filmic' in [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'AgX'
sc.view_settings.look = 'None'
# bake the cloth, then render
sc.frame_set(1)
with bpy.context.temp_override(scene=sc):
    bpy.ops.ptcache.bake_all(bake=True)
log('cloth baked')
if ONLY:
    for f in [int(x) for x in ONLY.split(',')]:
        sc.frame_set(f); sc.render.filepath = os.path.join(OUT, 'ccf_%04d.png' % f); bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(OUT, 'ccf_'); bpy.ops.render.render(animation=True)
log('RENDERED ->', OUT)
