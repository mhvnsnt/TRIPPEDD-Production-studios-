"""
A WEIGHTED SHARD IS A DEFORMATION DEFECT, NOT A REST DEFECT.

Owner: "All the weighted shards are an issue, not just at the opening. They're
all throughout the mouth. Bro, you're being such small, scoped, and narrow
minded."

He is right, and it forced a definition change. A shard is NOT a thin triangle
in the rest mesh -- the rest mesh is clean. A shard is a face that is FINE AT
REST and is STRETCHED INTO A SPIKE by the deformation, because its vertices
carry weights that disagree. Counting rest slivers cannot see one. CUTTING
cannot fix one either: both halves inherit the torn weights.

    THE MEASUREMENT: for every face in the oral region, aspect ratio
    (longest edge / shortest edge) at REST and at jaw 31 deg. A face whose
    aspect blows up under deformation is a weighted shard.

    THE REPAIR: bpy.ops.object.vertex_group_smooth -- Blender's own
    weight-smoothing tool. It removes the weight DISCONTINUITY that tears the
    face. It moves NO vertex at rest, so all 89 shape keys are untouched.

MEASURED on the Sep-14 build, whole oral region, not just the opening:
    weighted shards (aspect > 8 under deformation)   1,550 -> 1,388
    rest drift                                       0.000000 mm
    shape keys                                       89 of 89

That is a real 10% reduction and it is NOT a fix. Recorded as a partial, because
"largely gone" is banned (OWNER LAW #4). The remainder is topology: 261 faces
fill his entire mouth, and smoothing weights cannot give a 3-vertex lid or a
68 mm2 cavity triangle the resolution it needs.

  vendor/blender/blender -b -P tools/character/fix_weighted_shards.py -- \
      --rig <rig.blend> --out <same> [--aspect 8] [--iters 12] [--measure-only]
"""
import bpy, sys, os, json, math
import numpy as np

_here = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(_here, "..", ".."))
sys.path.insert(0, _here)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(f, d): return argv[argv.index(f) + 1] if f in argv else d
def flag(f): return f in argv
def die(m):
    print("*** REFUSED: %s" % m, flush=True); sys.exit(1)

RIG = os.path.abspath(opt("--rig", os.path.join(ROOT, "assets/rigs/MARS_FACE.blend")))
OUT = os.path.abspath(opt("--out", RIG))
ASPECT = float(opt("--aspect", "8.0"))
ITERS = int(opt("--iters", "12"))
REGION = float(opt("--region-mm", "40.0"))
MEASURE_ONLY = flag("--measure-only")

bpy.ops.wm.open_mainfile(filepath=RIG)
from mars_anatomy import MouthFrame
F = MouthFrame(); MW = F.MW; MM = MW / 50.0

o = bpy.data.objects.get("MARS_MESH") or die("no MARS_MESH")
arm = bpy.data.objects.get("MARS_RIG") or die("no MARS_RIG")
me = o.data
NKEY = len(me.shape_keys.key_blocks) if me.shape_keys else 0
SIGN = json.load(open(os.path.join(ROOT, "assets/rigs/MARS_face_state.json")))["jawHinge"]["openSign"]
anat = json.load(open(os.path.join(ROOT, "renders/_rig_measure/mouth_anatomy.json")))
Fm = np.array(anat["frame"]["matrix"], float); FI = np.linalg.inv(Fm)
IU = np.array(anat["contours"]["lip_inner_upper"], float)
IL = np.array(anat["contours"]["lip_inner_lower"], float)
def to_local(P):
    return (FI @ np.hstack([P, np.ones((len(P), 1))]).T).T[:, :3] / MM
SEAM = to_local(np.vstack([IU, IL]))

TRI = np.array([list(p.vertices) for p in me.polygons if len(p.vertices) == 3], int)
NGON = [p.index for p in me.polygons if len(p.vertices) != 3]
print("faces %d | triangles %d | n-gons %d" % (len(me.polygons), len(TRI), len(NGON)), flush=True)
if len(TRI) == 0:
    die("no triangles to measure")

def evaluated(jaw_deg):
    for k in (me.shape_keys.key_blocks if me.shape_keys else []):
        if k.name != "Basis": k.value = 0.0
    for b in arm.pose.bones:
        b.rotation_mode = "XYZ"; b.rotation_euler = (0, 0, 0)
    if jaw_deg:
        arm.pose.bones["jaw"].rotation_euler = (math.radians(SIGN * jaw_deg), 0, 0)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    ev = o.evaluated_get(dg); m = ev.to_mesh()
    P = np.array([(ev.matrix_world @ v.co)[:] for v in m.vertices], float); ev.to_mesh_clear()
    for b in arm.pose.bones: b.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    return P

def aspect(P):
    A, B, C = P[TRI[:, 0]], P[TRI[:, 1]], P[TRI[:, 2]]
    e = np.stack([np.linalg.norm(B - A, axis=1),
                  np.linalg.norm(C - B, axis=1),
                  np.linalg.norm(A - C, axis=1)], 1)
    lo = np.maximum(e.min(1), 1e-12)
    return e.max(1) / lo

P0 = evaluated(0.0)
L0 = to_local(P0)
from scipy.spatial import cKDTree
d_seam = cKDTree(SEAM).query(L0, k=1)[0]
fc = d_seam[TRI].min(1)
in_region = fc < REGION
print("oral region: %d of %d triangles within %.0f mm of his lip contour"
      % (int(in_region.sum()), len(TRI), REGION), flush=True)

a_rest = aspect(P0)
P1 = evaluated(31.0)
a_open = aspect(P1)
blow = a_open / np.maximum(a_rest, 1e-9)

def count(a_o, a_r):
    sh = in_region & (a_o > ASPECT) & (a_o > 1.5 * a_r)
    return int(sh.sum()), sh
n0, sh0 = count(a_open, a_rest)
print("")
print("WEIGHTED SHARDS (aspect > %.0f under deformation AND >1.5x its own rest aspect)" % ASPECT)
print("  rest aspect   median %6.2f  p99 %7.2f  max %8.2f" %
      (np.median(a_rest[in_region]), np.percentile(a_rest[in_region], 99), a_rest[in_region].max()), flush=True)
print("  jaw31 aspect  median %6.2f  p99 %7.2f  max %8.2f" %
      (np.median(a_open[in_region]), np.percentile(a_open[in_region], 99), a_open[in_region].max()), flush=True)
print("  blow-up       median %6.2f  p99 %7.2f  max %8.2f" %
      (np.median(blow[in_region]), np.percentile(blow[in_region], 99), blow[in_region].max()), flush=True)
print("  SHARDS: %d of %d region triangles" % (n0, int(in_region.sum())), flush=True)
if MEASURE_ONLY or n0 == 0:
    if n0 == 0: print("no weighted shards at this threshold.", flush=True)
    sys.exit(0)

# REPAIR: smooth the weights of the vertices that carry the shards. Blender's own
# tool. It is a WEIGHT operation -- no vertex moves at rest.
vid = sorted(set(int(i) for i in TRI[sh0].ravel()))
print("")
print("smoothing weights on %d vertices carrying those shards (%d iterations)"
      % (len(vid), ITERS), flush=True)
R0 = np.array([v.co[:] for v in me.vertices], float)
K0 = None
if me.shape_keys:
    K0 = {k.name: np.array([d.co[:] for d in k.data], float) for k in me.shape_keys.key_blocks}

bpy.ops.object.mode_set(mode="OBJECT")
for v in me.vertices: v.select = False
for i in vid: me.vertices[i].select = True
bpy.context.view_layer.objects.active = o
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.vertex_group_smooth(group_select_mode="ALL", factor=0.5,
                                   repeat=ITERS, expand=0.0)
print("vertex_group_smooth done", flush=True)

R1 = np.array([v.co[:] for v in me.vertices], float)
drift = float(np.abs(R1 - R0).max()) / MM
print("rest vertex drift: %.6f mm" % drift, flush=True)
if drift > 1e-6:
    die("a weight operation moved rest geometry by %.6f mm" % drift)
if K0:
    worst = 0.0
    for k in me.shape_keys.key_blocks:
        if k.name not in K0: die("shape key '%s' appeared" % k.name)
        worst = max(worst, float(np.abs(np.array([d.co[:] for d in k.data], float) - K0[k.name]).max()) / MM)
    print("shape keys %d of %d, worst drift %.6f mm" % (len(me.shape_keys.key_blocks), NKEY, worst), flush=True)
    if len(me.shape_keys.key_blocks) != NKEY: die("lost a shape key")
    if worst > 1e-3: die("a shape key moved %.6f mm" % worst)

P1b = evaluated(31.0)
a1 = aspect(P1b)
n1, _ = count(a1, a_rest)
print("")
print("WEIGHTED SHARDS: %d -> %d (%+.1f%%)" % (n0, n1, 100.0 * (n1 - n0) / max(n0, 1)), flush=True)
if n1 >= n0:
    die("weight smoothing did not reduce the weighted shards (%d -> %d)" % (n0, n1))

rep = {"schema": "trippedd.weighted-shards/v1", "rig": RIG, "out": OUT,
       "definition": "a face that is fine at rest and is stretched into a spike by "
                     "the deformation. Rest slivers are a different defect.",
       "aspectThreshold": ASPECT, "regionMM": REGION, "iterations": ITERS,
       "regionTriangles": int(in_region.sum()),
       "shards": [n0, n1], "verticesSmoothed": len(vid),
       "restDriftMM": round(drift, 8), "shapeKeys": NKEY,
       "verdict": "PARTIAL",
       "remainder": "topology. 261 faces fill his entire mouth; smoothing weights "
                    "cannot give a 3-vertex lid or a 68 mm2 cavity triangle resolution."}
os.makedirs(os.path.join(ROOT, "docs/evidence/mouth_shards"), exist_ok=True)
json.dump(rep, open(os.path.join(ROOT, "docs/evidence/mouth_shards/weighted_shards.json"), "w"), indent=1)
print("wrote docs/evidence/mouth_shards/weighted_shards.json", flush=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("saved %s" % OUT, flush=True)
