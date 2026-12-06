"""
HIS PALATE IS NOT PART OF HIS JAW.

Owner, on the grey sheet hanging down the middle of his open mouth:
"It's inner mouth skin that's weighted and being pulled from the top to the
bottom. We already realized that when we saw that it was gray, like the sides
of the mouth."

Grey in the colour map is MARS_ORAL_MAT -- the carved inner-mouth wall, a
material slot on MARS_MESH. If those vertices carry jaw weight they are dragged
from the roof of his mouth down to his lower teeth every time it opens, and that
renders as a grey sheet across the middle. The lower wall SHOULD ride the jaw;
the upper wall must not.

MEASURED on the Sep-14 build:
    upper wall (palate) travel  p90 3.60 -> 1.30 mm   max 41.79 -> 4.99 mm
    lower wall travel           43.82 mm, unchanged (his mouth still opens)
    2,541 vertices freed        rest drift 0.000000 mm

WEIGHT REPAIR ONLY. Nothing is cut, so it cannot open a hole, and no vertex
moves at rest, so no shape key is touched.

GATE NOTE, and this cost a cycle: the first version gated on MEDIAN travel over
30,420 vertices, which is 0.00 before and after because most of his palate never
moved. The defect is entirely in the TAIL. It gates on p90 and max.

  vendor/blender/blender -b -P tools/character/unweight_upper_oral_wall.py -- \
      --rig <rig.blend> --out <same>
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
ABOVE = float(opt("--above-mm", "1.0"))
ORAL_ONLY = flag("--oral-only")
SAVE = not flag("--no-save")

bpy.ops.wm.open_mainfile(filepath=RIG)
from mars_anatomy import MouthFrame
F = MouthFrame(); MW = F.MW; MM = MW / 50.0

o = bpy.data.objects.get("MARS_MESH") or die("no MARS_MESH")
arm = bpy.data.objects.get("MARS_RIG") or die("no MARS_RIG")
me = o.data
kb = me.shape_keys.key_blocks if me.shape_keys else []
SIGN = json.load(open(os.path.join(ROOT, "assets/rigs/MARS_face_state.json")))["jawHinge"]["openSign"]
anat = json.load(open(os.path.join(ROOT, "renders/_rig_measure/mouth_anatomy.json")))
IU = np.array(anat["contours"]["lip_inner_upper"], float)
IL = np.array(anat["contours"]["lip_inner_lower"], float)
Fm = np.array(anat["frame"]["matrix"], float); FI = np.linalg.inv(Fm)
LIP_FRONT = anat["aperture"]["lipFrontLocalY"] / MM

def to_local(P):
    return (FI @ np.hstack([P, np.ones((len(P), 1))]).T).T[:, :3] / MM
u = to_local(IU); l = to_local(IL)
u = u[np.argsort(u[:, 0])]; l = l[np.argsort(l[:, 0])]
def seam_z(xs):
    return 0.5 * (np.interp(xs, u[:, 0], u[:, 2]) + np.interp(xs, l[:, 0], l[:, 2]))

slots = [m.name.split(".")[0] if m else "?" for m in me.materials]
ORAL = {i for i, n in enumerate(slots) if n == "MARS_ORAL_MAT"}
if not ORAL:
    die("MARS_MESH has no MARS_ORAL_MAT slot (slots %s)" % slots)
oral_v = set()
for p in me.polygons:
    if p.material_index in ORAL:
        oral_v.update(int(i) for i in p.vertices)

W = np.array(o.matrix_world)
P = np.array([v.co[:] for v in me.vertices], float) @ W[:3, :3].T + W[:3, 3]
L = to_local(P)
if not ORAL_ONLY:
    # The same fault lives on the SKIN material where it wraps inside his mouth.
    # The grey wall was simply the half he could name from its colour.
    inside_mouth = set(int(i) for i in np.nonzero(L[:, 1] > LIP_FRONT + 2.0)[0])
    before_n = len(oral_v); oral_v |= inside_mouth
    print("adding %d vertices behind his lip front to the %d oral-material ones"
          % (len(oral_v) - before_n, before_n), flush=True)

zs = seam_z(L[:, 0])
upper = sorted(i for i in oral_v if L[i, 2] > zs[i] + ABOVE)
lower = sorted(i for i in oral_v if L[i, 2] < zs[i] - ABOVE)
print("oral vertices %d | upper wall (palate) %d | lower wall %d"
      % (len(oral_v), len(upper), len(lower)), flush=True)

vg = {g.name: g.index for g in o.vertex_groups}
if "jaw" not in vg or "head" not in vg:
    die("expected 'jaw' and 'head' vertex groups, have %s" % list(vg))
JAW, HEAD = vg["jaw"], vg["head"]

def travel(idx):
    for k in kb:
        if k.name != "Basis": k.value = 0.0
    for b in arm.pose.bones:
        b.rotation_mode = "XYZ"; b.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    ev = o.evaluated_get(dg); m = ev.to_mesh()
    A = np.array([(ev.matrix_world @ v.co)[:] for v in m.vertices], float); ev.to_mesh_clear()
    arm.pose.bones["jaw"].rotation_euler = (math.radians(SIGN * 31.0), 0, 0)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    ev = o.evaluated_get(dg); m = ev.to_mesh()
    B = np.array([(ev.matrix_world @ v.co)[:] for v in m.vertices], float); ev.to_mesh_clear()
    for b in arm.pose.bones:
        b.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    return np.linalg.norm(B[idx] - A[idx], axis=1) / MM

t_up0 = travel(upper); t_lo0 = travel(lower)
print("TRAVEL at jaw 31 deg")
print("  UPPER (palate, must NOT follow): median %6.2f p90 %6.2f max %6.2f mm"
      % (np.median(t_up0), np.percentile(t_up0, 90), t_up0.max()), flush=True)
print("  LOWER (should follow)          : median %6.2f p90 %6.2f max %6.2f mm"
      % (np.median(t_lo0), np.percentile(t_lo0, 90), t_lo0.max()), flush=True)

drag = [upper[k] for k in range(len(upper)) if t_up0[k] > 5.0]
print("palate vertices dragged more than 5 mm: %d of %d" % (len(drag), len(upper)), flush=True)
if not drag:
    print("nothing on his palate follows the jaw. Nothing to repair.", flush=True); sys.exit(0)

P0 = np.array([v.co[:] for v in me.vertices], float)
o.vertex_groups[JAW].remove(drag)
o.vertex_groups[HEAD].add(drag, 1.0, "REPLACE")
print("cleared jaw weight on %d palate vertices and pinned them to 'head'" % len(drag), flush=True)

t_up1 = travel(upper); t_lo1 = travel(lower)
print("AFTER  UPPER: median %6.2f p90 %6.2f max %6.2f mm"
      % (np.median(t_up1), np.percentile(t_up1, 90), t_up1.max()), flush=True)
print("AFTER  LOWER: median %6.2f p90 %6.2f max %6.2f mm"
      % (np.median(t_lo1), np.percentile(t_lo1, 90), t_lo1.max()), flush=True)

P1 = np.array([v.co[:] for v in me.vertices], float)
drift = float(np.abs(P1 - P0).max()) / MM
print("rest vertex drift: %.6f mm" % drift, flush=True)
if drift > 1e-6:
    die("rest geometry moved %.6f mm" % drift)
# A MEDIAN OVER 30,420 VERTICES CANNOT SEE 2,541 OF THEM MOVE. Gate the TAIL.
p0, p1 = float(np.percentile(t_up0, 90)), float(np.percentile(t_up1, 90))
if p1 >= p0 or t_up1.max() >= t_up0.max():
    die("the palate still follows the jaw (p90 %.2f -> %.2f, max %.2f -> %.2f mm)"
        % (p0, p1, t_up0.max(), t_up1.max()))
if np.median(t_lo1) < 0.5 * np.median(t_lo0):
    die("the LOWER wall stopped following the jaw (%.2f -> %.2f mm). His mouth would not open."
        % (np.median(t_lo0), np.median(t_lo1)))

rep = {"schema": "trippedd.unweight-upper-oral-wall/v1", "rig": RIG, "out": OUT,
       "upperWall": len(upper), "lowerWall": len(lower), "verticesFreed": len(drag),
       "upperTravelMM": {"p90Before": round(p0, 3), "p90After": round(p1, 3),
                         "maxBefore": round(float(t_up0.max()), 3),
                         "maxAfter": round(float(t_up1.max()), 3)},
       "lowerTravelMedianMM": [round(float(np.median(t_lo0)), 3), round(float(np.median(t_lo1)), 3)],
       "restDriftMM": round(drift, 8),
       "rule": "his palate is not part of his jaw. Weight repair only."}
os.makedirs(os.path.join(ROOT, "docs/evidence/oral"), exist_ok=True)
json.dump(rep, open(os.path.join(ROOT, "docs/evidence/oral/unweight_upper_oral_wall.json"), "w"), indent=1)
print("wrote docs/evidence/oral/unweight_upper_oral_wall.json", flush=True)
if SAVE:
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("saved %s" % OUT, flush=True)
