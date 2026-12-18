"""Smoke & Mirrors — real-time (EEVEE) atmosphere shots for the promo.

Owner, 2026-12-18 17:07 UTC: "do it like advertisements... no controls on the screen...
real-time rendering... lighting, 3D lighting, and reflections and shapes and different
surfaces and materials". Show law: voiceless, first person, dark, no text/HUD.

Run (headless, EEVEE needs a GL context, so under Xvfb):
  xvfb-run -a -s "-screen 0 1280x720x24" blender -b --factory-startup \
      -P smoke_and_mirrors_eevee.py -- <shot> <out_dir> [--w 1280 --h 720 --fps 24 --secs 4]
shots: corridor | mirrors | lattice | rings | threshold
Everything is built procedurally here (no third-party assets), so it carries no licence.
"""
import bpy, math, sys, os, random
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["corridor", "/tmp/sm"]
SHOT, OUT = argv[0], argv[1]
def opt(k, d):
    return type(d)(argv[argv.index(k) + 1]) if k in argv else d
W, H, FPS, SECS = opt("--w", 1280), opt("--h", 720), opt("--fps", 24), opt("--secs", 4.0)
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y, sc.render.fps = W, H, FPS
sc.frame_start, sc.frame_end = 1, int(round(SECS * FPS))
e = sc.eevee
e.taa_render_samples = opt("--samples", 10)
e.use_ssr = True; e.use_ssr_refraction = True; e.ssr_quality = 1.0; e.ssr_thickness = 0.5
e.use_bloom = True; e.bloom_intensity = 0.06; e.bloom_threshold = 0.9
e.use_gtao = True; e.gtao_distance = 1.5
e.use_soft_shadows = True; e.shadow_cube_size = "1024"; e.shadow_cascade_size = "2048"
e.volumetric_start, e.volumetric_end = 0.1, 60; e.volumetric_tile_size = "8"
e.volumetric_samples = 32; e.use_volumetric_lights = True; e.use_volumetric_shadows = True
sc.view_settings.view_transform = "Filmic"; sc.view_settings.look = "High Contrast"
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = os.path.join(OUT, f"{SHOT}_####")

world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; wn["Background"].inputs[0].default_value = (0.002, 0.003, 0.006, 1); wn["Background"].inputs[1].default_value = 1
vol = wn.new("ShaderNodeVolumePrincipled"); vol.inputs["Density"].default_value = opt("--fog", 0.035)  # mirrors reads better at ~0.012: the default haze buried its reflections
vol.inputs["Anisotropy"].default_value = 0.55
world.node_tree.links.new(vol.outputs[0], wn["World Output"].inputs["Volume"])

def mat(name, base, rough=0.5, metal=0.0, emit=None, strength=0.0, noise_rough=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = strength
    if noise_rough:  # wet concrete: puddle-patchy roughness so the floor reads as a real surface
        nt = m.node_tree; n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 3.0
        n.inputs["Detail"].default_value = 8; r = nt.nodes.new("ShaderNodeMapRange")
        r.inputs[3].default_value, r.inputs[4].default_value = 0.02, 0.45
        nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Roughness"])
        bm = nt.nodes.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = 0.08
        nt.links.new(n.outputs[0], bm.inputs["Height"]); nt.links.new(bm.outputs[0], b.inputs["Normal"])
    return m

CONC = mat("concrete", (0.08, 0.08, 0.085), 0.75)
WET = mat("wet_floor", (0.03, 0.03, 0.035), 0.1, noise_rough=True)
MIRROR = mat("mirror", (0.9, 0.92, 0.95), 0.02, 1.0)
CHROME = mat("chrome", (0.95, 0.85, 0.7), 0.12, 1.0)
BLUE_E = mat("blue_strip", (0, 0, 0), emit=(0.05, 0.45, 1.0), strength=18)
AMBER_E = mat("amber_strip", (0, 0, 0), emit=(1.0, 0.42, 0.06), strength=22)
WHITE_E = mat("door_light", (0, 0, 0), emit=(1.0, 0.86, 0.7), strength=14)
STEEL = mat("steel", (0.25, 0.26, 0.28), 0.35, 1.0)

def box(loc, size, m, name="box"):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2); o.data.materials.append(m); return o

def area(loc, rot, color, power, size=(1, 1)):
    d = bpy.data.lights.new("a", "AREA"); d.color = color; d.energy = power; d.shape = "RECTANGLE"
    d.size, d.size_y = size; o = bpy.data.objects.new("a", d); sc.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot; return o

def spot(loc, aim, color, power, angle=0.6):
    d = bpy.data.lights.new("s", "SPOT"); d.color = color; d.energy = power; d.spot_size = angle
    d.spot_blend = 0.4; d.shadow_soft_size = 0.05; o = bpy.data.objects.new("s", d); sc.collection.objects.link(o)
    o.location = loc; look(o, aim); return o

def look(o, at):
    o.rotation_euler = (Vector(at) - o.location).to_track_quat("-Z", "Y").to_euler()

def probes(lo, hi):  # EEVEE light probes: baked irradiance + reflection cubemap, the real-time GI path
    bpy.ops.object.lightprobe_add(type="GRID", location=((lo[0]+hi[0])/2, (lo[1]+hi[1])/2, (lo[2]+hi[2])/2))
    g = bpy.context.object; g.scale = ((hi[0]-lo[0])/2, (hi[1]-lo[1])/2, (hi[2]-lo[2])/2)
    g.data.grid_resolution_x, g.data.grid_resolution_y, g.data.grid_resolution_z = 4, 8, 3
    bpy.ops.object.lightprobe_add(type="CUBEMAP", location=g.location); c = bpy.context.object
    c.data.influence_distance = max(hi[0]-lo[0], hi[1]-lo[1])

cam_d = bpy.data.cameras.new("eye"); cam_d.lens = 24; cam_d.dof.use_dof = False
cam = bpy.data.objects.new("eye", cam_d); sc.collection.objects.link(cam); sc.camera = cam
N = sc.frame_end

def walk(p0, p1, aim0, aim1, bob=0.018):
    """first-person walk: eased dolly plus a small step bob and sway (a person, not a crane)"""
    tgt = bpy.data.objects.new("aim", None); sc.collection.objects.link(tgt)
    c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    for f in range(1, N + 1):
        t = (f - 1) / max(1, N - 1); s = t * t * (3 - 2 * t) * 0.35 + t * 0.65
        step = math.sin(t * SECS * 2 * math.pi * 1.7)
        cam.location = Vector(p0).lerp(Vector(p1), s) + Vector((0.012 * step, 0, bob * abs(step)))
        cam.keyframe_insert("location", frame=f)
        tgt.location = Vector(aim0).lerp(Vector(aim1), s); tgt.keyframe_insert("location", frame=f)

if SHOT == "corridor":
    L = 40
    box((0, L / 2, -0.05), (6, L + 4, 0.1), WET); box((0, L / 2, 4.05), (6, L + 4, 0.1), CONC)
    box((-3.05, L / 2, 2), (0.1, L + 4, 4), CONC); box((3.05, L / 2, 2), (0.1, L + 4, 4), CONC)
    box((0, L + 1.5, 2), (6, 0.1, 4), CONC)
    for i in range(12):  # amber sconces down both walls, cold strip on the far wall
        y = 2 + i * 3.2
        for x in (-2.95, 2.95):
            box((x, y, 2.6), (0.05, 0.5, 0.15), AMBER_E)
            area((x * 0.98, y, 2.6), (0, math.copysign(math.pi / 2, -x), 0), (1, 0.45, 0.1), 60, (0.5, 0.15))
    box((0, L + 1.4, 3.6), (3.5, 0.05, 0.08), BLUE_E)
    area((0, L + 1.3, 3.6), (math.pi / 2, 0, 0), (0.1, 0.5, 1), 900, (3.5, 0.1))
    probes((-2.9, 0, 0.1), (2.9, L, 3.9))
    walk((0, 0.5, 1.62), (0, 9.0, 1.62), (0, 20, 1.5), (0, 30, 1.55))

elif SHOT == "mirrors":
    box((0, 10, -0.05), (5, 30, 0.1), WET); box((0, 10, 5.05), (5, 30, 0.1), CONC)
    for x in (-2.5, 2.5):
        box((x, 10, 2.5), (0.06, 30, 5), MIRROR)
        bpy.ops.object.lightprobe_add(type="PLANAR", location=(x * 0.99, 10, 2.5), rotation=(0, math.pi / 2, 0))
        p = bpy.context.object; p.scale = (2.5, 15, 1)
    box((0, 25, 2.5), (5, 0.1, 5), CONC)
    spot((0, 12, 4.9), (0, 12.6, 0), (1, 0.5, 0.12), 9000, 0.3)
    box((0, 12.6, 0.002), (1.4, 1.4, 0.004), mat("warm_pool", (0.02, 0.02, 0.02), 0.2, emit=(1.0, 0.45, 0.1), strength=1.5))  # the warm shaft through cold haze
    for y in (2, 8, 14, 20):
        box((0, y, 4.95), (1.6, 0.06, 0.05), BLUE_E)
        area((0, y, 4.9), (0, 0, 0), (0.1, 0.45, 1), 420, (1.6, 0.1))
    probes((-2.4, 0, 0.1), (2.4, 24, 4.9))
    walk((0.0, 0.8, 1.62), (0.15, 7.2, 1.62), (0.4, 14, 1.4), (-0.3, 16, 1.3))

elif SHOT == "lattice":
    box((0, 0, -0.05), (30, 30, 0.1), WET)
    for i in range(-6, 7):  # a split-temperature scaffold: thin steel members on a grid
        for k in range(0, 4):
            box((i * 1.6, 0, 0.75 + k * 1.5), (0.06, 24, 0.06), STEEL)
            box((0, i * 1.6, 0.75 + k * 1.5), (24, 0.06, 0.06), STEEL)
        for j in range(-6, 7):
            if (i + j) % 2 == 0:
                box((i * 1.6, j * 1.6, 3), (0.08, 0.08, 6), STEEL)
    area((-12, 0, 4), (0, -math.pi / 2, 0), (0.08, 0.4, 1.0), 9000, (8, 6))
    area((12, 0, 4), (0, math.pi / 2, 0), (1.0, 0.4, 0.08), 9000, (8, 6))
    spot((0, 6, 9), (0, 6, 0), (0.6, 0.7, 1), 3000, 0.25)
    probes((-9, -9, 0.1), (9, 9, 6))
    walk((-0.8, -7.0, 1.62), (0.8, 1.5, 1.7), (0, 4, 2.6), (1.0, 9, 2.0))

elif SHOT == "rings":
    box((0, 0, -0.05), (40, 40, 0.1), WET)
    for i, (r, rot, m) in enumerate([(1.6, (1.2, 0.2, 0), CHROME), (1.25, (0.3, 1.1, 0.5), MIRROR), (1.9, (0.8, -0.6, 1.2), CHROME)]):
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.07, major_segments=128, minor_segments=24,
                                         location=(0, 0, 2.0), rotation=rot)
        o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth()
        o.keyframe_insert("rotation_euler", frame=1)
        o.rotation_euler.z += (0.6 + 0.25 * i) * (1 if i % 2 else -1); o.keyframe_insert("rotation_euler", frame=N)
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    area((-4, -2, 3), (0, -1.2, -0.4), (0.1, 0.45, 1.0), 380, (0.6, 4))
    area((4, 1, 2.5), (0, 1.2, 0.3), (1.0, 0.4, 0.08), 460, (0.4, 4))
    spot((0, 0, 7), (0, 0, 0), (1, 0.9, 0.8), 900, 0.22)
    probes((-4, -4, 0.1), (4, 4, 4))
    walk((-1.4, -6.2, 1.55), (1.2, -4.4, 1.9), (0, 0, 2.0), (0, 0, 2.0), bob=0.006)

elif SHOT == "threshold":
    L = 18
    box((0, L / 2, -0.05), (4, L + 2, 0.1), WET); box((0, L / 2, 3.55), (4, L + 2, 0.1), CONC)
    box((-2.05, L / 2, 1.75), (0.1, L + 2, 3.5), CONC); box((2.05, L / 2, 1.75), (0.1, L + 2, 3.5), CONC)
    box((-1.25, L, 1.75), (1.5, 0.2, 3.5), CONC); box((1.25, L, 1.75), (1.5, 0.2, 3.5), CONC)
    box((0, L, 3.05), (1.0, 0.2, 1.0), CONC)
    box((0, L + 1.2, 1.3), (3, 0.05, 3), WHITE_E)  # light past the doorway, no source shown
    area((0, L + 1.0, 1.3), (-math.pi / 2, 0, 0), (1, 0.85, 0.7), 900, (1.0, 2.5))
    for y in (3, 9):
        box((-1.95, y, 0.12), (0.05, 2.0, 0.05), BLUE_E)
    probes((-1.9, 0, 0.1), (1.9, L, 3.4))
    walk((0, 1.0, 1.62), (0, 14.6, 1.62), (0, 19, 1.4), (0, 22, 1.45))

bpy.ops.scene.light_cache_bake()
sc.frame_start = opt("--start", 1)   # resume a shot whose render was cut off part way
bpy.ops.render.render(animation=True)
print("RENDERED", SHOT, N, "frames ->", OUT)
