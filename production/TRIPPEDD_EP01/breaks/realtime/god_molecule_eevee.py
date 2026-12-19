"""God Molecule — real-time (EEVEE) atmosphere shots for the promo, staged from the bible.

Canon used (god-molecule-show-studio docs/GOD-MOLECULE-UNIFIED-BIBLE.md, [A]):
  Mars is a floating head, cobalt skin, violet dreads, solid white eyes; the symbol on his
  forehead is a literal door; Scene 001 is the Void (looks left, looks away, looks at camera);
  Kevin enters from behind/through that symbol; the world runs head -> molecular lattice.
Models are the Tripo statues from that repo (fetch with fetch_god_molecule_models.sh), shown
as statues: no rig, no mouth motion, so nothing unfinished in the face rig is on screen.

  xvfb-run -a -s "-screen 0 1280x720x24" blender -b --factory-startup -P god_molecule_eevee.py \
      -- <shot> <out_dir> --models <dir> [--w 960 --h 540 --fps 24 --secs 3.5 --samples 10]
shots: void | door | kevin | molecule
"""
import bpy, math, sys, os, random
from mathutils import Vector, Euler

argv = sys.argv[sys.argv.index("--") + 1:]
SHOT, OUT = argv[0], argv[1]
def opt(k, d):
    return type(d)(argv[argv.index(k) + 1]) if k in argv else d
W, H, FPS, SECS = opt("--w", 960), opt("--h", 540), opt("--fps", 24), opt("--secs", 3.5)
MODELS = opt("--models", "/home/claude/gm")
random.seed(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y, sc.render.fps = W, H, FPS
sc.frame_start, sc.frame_end = 1, int(round(SECS * FPS)); N = sc.frame_end
e = sc.eevee
e.taa_render_samples = opt("--samples", 10)
e.use_ssr = True; e.use_bloom = True; e.bloom_intensity = 0.08; e.bloom_threshold = 0.85
e.use_gtao = True; e.use_soft_shadows = True
e.volumetric_tile_size = "4"; e.volumetric_samples = 48; e.use_volumetric_lights = True   # tile 8 stair-stepped the violet shaft in the void (test 4)
sc.view_settings.view_transform = "Filmic"; sc.view_settings.look = "High Contrast"
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = os.path.join(OUT, f"gm_{SHOT}_####")

world = bpy.data.worlds.new("void"); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; wn["Background"].inputs[0].default_value = (0.001, 0.0008, 0.003, 1)
vol = wn.new("ShaderNodeVolumePrincipled"); vol.inputs["Density"].default_value = 0.02
vol.inputs["Color"].default_value = (0.5, 0.4, 1.0, 1)
world.node_tree.links.new(vol.outputs[0], wn["World Output"].inputs["Volume"])

def emit(name, col, s):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = s
    return m

def glass(name, col):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = 0.05
    b.inputs["Transmission Weight"].default_value = 0.85; b.inputs["IOR"].default_value = 1.45
    b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = 0.6
    m.blend_method = "BLEND"; m.use_screen_refraction = True; return m

def light(kind, loc, col, power, size=0.5, aim=(0, 0, 0)):
    d = bpy.data.lights.new(kind, kind); d.color = col; d.energy = power
    if kind == "AREA": d.size = size
    if kind == "SPOT": d.spot_size = 0.7; d.spot_blend = 0.5
    o = bpy.data.objects.new(kind, d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o

def load(path, ratio=None):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    mesh = max((o for o in new if o.type == "MESH"), key=lambda o: len(o.data.polygons))
    for o in new:
        if o is not mesh and o.type == "MESH": bpy.data.objects.remove(o)
    mesh.rotation_mode = "XYZ"   # glTF imports in QUATERNION mode, which silently ignores rotation_euler (Kevin stayed in profile twice)
    if ratio:
        d = mesh.modifiers.new("dec", "DECIMATE"); d.ratio = ratio
    return mesh

def dust(n, spread, col=(0.6, 0.7, 1.0), s=6):
    m = emit("dust", col, s)
    for _ in range(n):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=random.uniform(0.004, 0.012),
            location=(random.uniform(-spread, spread), random.uniform(-spread * 0.5, spread * 1.5), random.uniform(-spread * 0.6, spread * 0.6)))
        bpy.context.object.data.materials.append(m)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
def campath(p0, p1, a0, a1, ease=True):
    tgt = bpy.data.objects.new("aim", None); sc.collection.objects.link(tgt)
    c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    for f in range(1, N + 1):
        t = (f - 1) / max(1, N - 1); s = t * t * (3 - 2 * t) if ease else t
        cam.location = Vector(p0).lerp(Vector(p1), s); cam.keyframe_insert("location", frame=f)
        tgt.location = Vector(a0).lerp(Vector(a1), s); tgt.keyframe_insert("location", frame=f)

def mars():
    m = load(os.path.join(MODELS, "marshead.glb"), ratio=0.12)
    # this Tripo head already faces -Y at identity (seen in test frames while the euler was being ignored); no pitch
    return m

if SHOT == "void":  # Scene 001: looks left, looks away, then straight at the camera
    m = mars(); dust(140, 3.0)
    keys = [(1, 0), (int(N * 0.22), 28), (int(N * 0.45), 28), (int(N * 0.62), -22), (int(N * 0.78), -22), (N, 0)]
    for f, yaw in keys:
        m.rotation_euler = (0, 0, math.radians(yaw)); m.keyframe_insert("rotation_euler", frame=f)
        m.location = (0, 0, 0.02 * math.sin(f / N * math.pi * 2)); m.keyframe_insert("location", frame=f)
    light("AREA", (-1.6, -1.8, 1.4), (0.2, 0.45, 1.0), 220, 1.2)
    light("AREA", (1.8, 1.2, 0.8), (0.65, 0.3, 1.0), 260, 1.0)   # violet rim from behind
    light("SPOT", (0, -2.2, -1.0), (0.9, 0.9, 1.0), 40, aim=(0, 0, 0.1))
    campath((0, -3.4, 0.42), (0, -2.8, 0.42), (0, 0, 0.42), (0, 0, 0.42))   # head spans z 0..0.84: frame its centre

elif SHOT == "door":  # push into the symbol on his forehead: it is a literal door
    m = mars(); dust(200, 2.5, (0.8, 0.7, 1.0))
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = m.evaluated_get(dg); W = [me.matrix_world @ v.co for v in me.data.vertices]
    zt, zb = max(v.z for v in W), min(v.z for v in W); xc = sum(v.x for v in W) / len(W)
    zf = zt - 0.17 * (zt - zb)   # the symbol sits ~0.17 of head height below the top (0.11 put the ring on his hairline, test 2)
    hit = sc.ray_cast(dg, Vector((xc, -3, zf)), Vector((0, 1, 0)))
    print("DOOR head z", round(zb, 3), round(zt, 3), "forehead z", round(zf, 3), "hit", hit[0], tuple(round(c, 3) for c in hit[1]))
    door = hit[1] + Vector((0, -0.006, 0)) if hit[0] else Vector((xc, -0.42, zf))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.042, minor_radius=0.0035, location=door, rotation=(math.pi / 2, 0, 0))
    ring = bpy.context.object; rm = emit("door", (0.75, 0.6, 1.0), 2); ring.data.materials.append(rm)
    s = rm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for f, v in [(1, 0.5), (int(N * 0.6), 12), (int(N * 0.88), 22), (N, 400)]:   # white only on the last beats: through the door
        s.default_value = v; s.keyframe_insert("default_value", frame=f)
    pl = light("POINT", door + Vector((0, -0.03, 0)), (0.8, 0.65, 1.0), 0)
    for f, v in [(1, 0), (int(N * 0.6), 4), (int(N * 0.88), 10), (N, 400)]:
        pl.data.energy = v; pl.data.keyframe_insert("energy", frame=f)
    light("AREA", (-1.4, -1.6, 1.2), (0.2, 0.45, 1.0), 200, 1.2)
    light("AREA", (1.6, 1.0, 1.0), (0.65, 0.3, 1.0), 220, 1.0)
    campath((0.35, -2.6, 0.45), door + Vector((0, -0.09, 0)), (0, 0, 0.45), door)

elif SHOT == "kevin":  # Kevin comes through the door, backlit
    k = load(os.path.join(MODELS, "kevin_plain.glb"))   # no decimate: collapsing his UV seams speckled the texture white
    k.rotation_euler = (0, 0, math.radians(-90))  # identity faces +X (profile in test frames); -90 about Z turns him to camera (-Y)
    for f, y in [(1, 1.6), (N, 0.5)]:   # slow: he steps out of the door, he does not slide at the camera
        k.location = (0, y, 0); k.keyframe_insert("location", frame=f)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.25, minor_radius=0.03, location=(0, 0.9, 1.05), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(emit("door_big", (0.8, 0.65, 1.0), 25))
    bpy.ops.mesh.primitive_circle_add(radius=1.22, fill_type="NGON", location=(0, 1.0, 1.05), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(emit("door_light", (1.0, 0.95, 1.0), 1.6))
    light("SPOT", (0, 2.6, 1.6), (0.85, 0.7, 1.0), 700, aim=(0, -1, 0.9))
    # Kevin is still an unrigged Tripo statue (A-pose). Keep him a backlit SILHOUETTE coming out of the light,
    # so nothing reads as a finished character until his rig lands (God Molecule channel). Only a faint violet rim.
    light("AREA", (1.6, -0.6, 1.8), (0.65, 0.3, 1.0), 40, 1.0)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    f = bpy.data.materials.new("floor"); f.use_nodes = True; b = f.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.01, 0.01, 0.015, 1); b.inputs["Roughness"].default_value = 0.08
    bpy.context.object.data.materials.append(f); dust(120, 3.0, (0.8, 0.7, 1.0))
    campath((0.4, -4.6, 0.9), (0.15, -3.9, 1.0), (0, 0.5, 1.0), (0, 0, 1.05))

elif SHOT == "molecule":  # DMT, ball and stick, the room is a molecule
    C, Nn, Hh = glass("carbon", (0.25, 0.3, 0.9)), glass("nitrogen", (0.75, 0.35, 1.0)), glass("hydrogen", (0.85, 0.9, 1.0))
    bond = emit("bond", (0.6, 0.7, 1.0), 3)
    def ring(c, r, n, a0):
        return [Vector((c[0] + r * math.cos(a0 + i * 2 * math.pi / n), c[1] + r * math.sin(a0 + i * 2 * math.pi / n), 0)) for i in range(n)]
    benz = ring((0, 0), 1.4, 6, math.pi / 6)                   # indole: benzene fused to pyrrole
    p0, p1 = benz[0], benz[1]
    mid = (p0 + p1) / 2; out = (mid - Vector((0, 0, 0))).normalized()
    pyr = [p0, p1, p1 + out * 1.3 + (p1 - p0).normalized() * 0.2, mid + out * 2.1, p0 + out * 1.3 - (p1 - p0).normalized() * 0.2]
    c3 = pyr[2]; ch2a = c3 + Vector((0.9, 1.0, 0.3)); ch2b = ch2a + Vector((1.3, 0.2, -0.2)); n2 = ch2b + Vector((0.8, 1.1, 0.2))
    me1, me2 = n2 + Vector((1.3, 0.2, 0.4)), n2 + Vector((-0.2, 1.4, -0.3))
    atoms = [(p, C) for p in benz] + [(pyr[2], C), (pyr[4], C), (pyr[3], Nn), (ch2a, C), (ch2b, C), (n2, Nn), (me1, C), (me2, C)]
    bonds = [(benz[i], benz[(i + 1) % 6]) for i in range(6)] + [(pyr[i], pyr[(i + 1) % 5]) for i in range(1, 5)] + [(pyr[4], pyr[0])]
    bonds += [(c3, ch2a), (ch2a, ch2b), (ch2b, n2), (n2, me1), (n2, me2)]
    hyd = [(benz[i], benz[i] * 1.55) for i in (2, 3, 4, 5)] + [(pyr[3], pyr[3] + out * 0.9)]
    def build(origin, scale, rot):
        M = Euler(rot).to_matrix()
        T = lambda p: Vector(origin) + M @ (p * scale)
        for p, m in atoms:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.42 * scale, location=T(p), segments=32, ring_count=16)
            bpy.ops.object.shade_smooth(); bpy.context.object.data.materials.append(m)
        for a, b in hyd:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.25 * scale, location=T(b), segments=24, ring_count=12)
            bpy.ops.object.shade_smooth(); bpy.context.object.data.materials.append(Hh); bonds_local.append((a, b))
        for a, b in bonds + bonds_local:
            A, B = T(a), T(b); d = B - A
            bpy.ops.mesh.primitive_cylinder_add(radius=0.07 * scale, depth=d.length, location=(A + B) / 2)
            bpy.context.object.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); bpy.context.object.data.materials.append(bond)
    bonds_local = []; build((0, 0, 0), 0.35, (0.3, 0.2, 0))
    for i in range(10):  # the same molecule, again and again, out into the dark
        bonds_local = []
        build((random.uniform(-9, 9), random.uniform(6, 30), random.uniform(-4, 4)), random.uniform(0.25, 0.5),
              (random.uniform(0, 6), random.uniform(0, 6), random.uniform(0, 6)))
    light("POINT", (0.3, 0.2, 0.2), (0.7, 0.5, 1.0), 120)
    light("AREA", (-3, -3, 2), (0.2, 0.45, 1.0), 300, 2.0)
    light("AREA", (3, 4, -1), (0.8, 0.3, 1.0), 400, 2.0)
    dust(250, 8.0, (0.7, 0.75, 1.0), 8)
    tgt0 = Vector((0.2, 0.3, 0))
    for f in range(1, N + 1):
        a = -1.9 + 1.0 * (f - 1) / max(1, N - 1)
        cam.location = tgt0 + Vector((2.6 * math.cos(a), 2.6 * math.sin(a), 0.9 - 0.4 * (f - 1) / max(1, N - 1)))
        cam.rotation_euler = (tgt0 - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

ONLY = [a for a in sys.argv if a.startswith("--only=")]   # --only=0.6,0.88 : test stills at fractions of the shot
if ONLY:
    for fr in ONLY[0][7:].split(","):
        f = max(1, int(round(float(fr) * N))); sc.frame_set(f)
        sc.render.filepath = os.path.join(OUT, "%s_%04d.png" % (SHOT, f)); bpy.ops.render.render(write_still=True)
    print("RENDERED stills", SHOT, ONLY[0])
else:
    sc.frame_start = int(opt("--start", 1))  # resume a shot cut off part-way
    bpy.ops.render.render(animation=True)
    print("RENDERED", SHOT, N, "frames ->", OUT)
