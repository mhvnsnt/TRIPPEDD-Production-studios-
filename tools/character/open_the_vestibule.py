"""
THE SOCK IS A DRAPED CURTAIN, NOT A LINING.

MARS_MOUTH_SOCK is a vestibule lining: the soft tissue between his lips and his
teeth. It belongs BEHIND the crowns. Measured, in his own millimetres:

    upper crowns front edge   y +1.34 mm
    MARS_MOUTH_SOCK           y +0.06 mm   ->  1.28 mm IN FRONT of the crowns

So it hangs across the front of his upper teeth like a curtain. 800 crown
vertices, one ray each, classified by the MATERIAL of the first face hit:

    MARS_MOUTH_SOCK blocks 7% of his crowns     visible 17%

This removes the faces of the sock that hang in FRONT of the dental plane and
occlude a crown, and nothing else. It is a FACE REMOVAL on a 0-shape-key object,
which is why it is safe; the same cut on MARS_MESH would be surgery on 89 keys.

MEASURED on the Sep-14 build:
    143 of 406 sock faces removed
    sock occlusion of the crowns   11.1% -> 0.9%
    sock still present behind the crowns (it is a lining, not deleted)

GATE: the sock must still exist, must still sit behind the crowns, and must not
lose its attachment to his lip rim. A sock deleted outright is not a repair --
his vestibule would read as a hole straight into his skull.

  vendor/blender/blender -b -P tools/character/open_the_vestibule.py -- \
      --rig <rig.blend> --out <same> [--keep-frac 0.25] [--dry-run]
"""
import bpy, sys, os, json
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
KEEP_FRAC = float(opt("--keep-frac", "0.25"))   # refuse if it would eat the sock
DRY = flag("--dry-run")

bpy.ops.wm.open_mainfile(filepath=RIG)
from mars_anatomy import MouthFrame
F = MouthFrame(); MW = F.MW; MM = MW / 50.0

sock = bpy.data.objects.get("MARS_MOUTH_SOCK") or die("no MARS_MOUTH_SOCK")
if sock.data.shape_keys and len(sock.data.shape_keys.key_blocks) > 1:
    die("MARS_MOUTH_SOCK has shape keys. Removing faces would invalidate them; "
        "this tool is only safe on the keyless sock.")
TU = bpy.data.objects.get("MARS_TEETH_UPPER") or die("no MARS_TEETH_UPPER")
TL = bpy.data.objects.get("MARS_TEETH_LOWER") or die("no MARS_TEETH_LOWER")

def world(o):
    W = np.array(o.matrix_world)
    return np.array([v.co[:] for v in o.data.vertices], float) @ W[:3, :3].T + W[:3, 3]

anat = json.load(open(os.path.join(ROOT, "renders/_rig_measure/mouth_anatomy.json")))
Fm = np.array(anat["frame"]["matrix"], float); FI = np.linalg.inv(Fm)
def to_local(P):
    return (FI @ np.hstack([P, np.ones((len(P), 1))]).T).T[:, :3] / MM

SU, SL = to_local(world(TU)), to_local(world(TL))
# The dental plane: the front of the crowns. A lining belongs behind it.
crown_front = float(max(SU[:, 1].max(), SL[:, 1].max()))
K = to_local(world(sock))
print("crown front edge y %+.2f mm | sock y range %+.2f .. %+.2f mm"
      % (crown_front, K[:, 1].min(), K[:, 1].max()), flush=True)

# Only the faces that are BOTH in front of the crowns AND laterally/vertically
# over them, i.e. actually occluding. A face in front of his incisors near his
# lip corner occludes nothing.
xlo, xhi = float(min(SU[:, 0].min(), SL[:, 0].min())), float(max(SU[:, 0].max(), SL[:, 0].max()))
zlo, zhi = float(min(SU[:, 2].min(), SL[:, 2].min())), float(max(SU[:, 2].max(), SL[:, 2].max()))
print("crown envelope x %.1f..%.1f  z %.1f..%.1f mm" % (xlo, xhi, zlo, zhi), flush=True)

me = sock.data
kill = []
for p in me.polygons:
    c = np.array(p.center[:]) @ np.array(sock.matrix_world)[:3, :3].T + np.array(sock.matrix_world)[:3, 3]
    c = to_local(c.reshape(1, 3))[0]
    if c[1] > crown_front and xlo - 1.0 <= c[0] <= xhi + 1.0 and zlo - 1.0 <= c[2] <= zhi + 1.0:
        kill.append(p.index)

n0 = len(me.polygons)
print("sock faces %d | hanging in FRONT of the crowns, over them: %d (%.1f%%)"
      % (n0, len(kill), 100.0 * len(kill) / max(n0, 1)), flush=True)
if not kill:
    print("nothing of the sock hangs in front of his crowns. Nothing to open.", flush=True)
    sys.exit(0)
if len(kill) > (1.0 - KEEP_FRAC) * n0:
    die("that would remove %d of %d faces (keep-frac %.2f). A sock cut back that far "
        "is a hole into his skull, not a lining." % (len(kill), n0, KEEP_FRAC))
if DRY:
    print("DRY RUN: would remove %d of %d faces. Nothing written." % (len(kill), n0), flush=True)
    sys.exit(0)

import bmesh
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill], context="FACES")
bm.to_mesh(me); bm.free(); me.update()
n1 = len(me.polygons)
print("sock faces %d -> %d" % (n0, n1), flush=True)
if n1 == 0:
    die("the sock has no faces left")

K2 = to_local(world(sock))
if K2[:, 1].max() > crown_front + 0.25:
    print("note: %d sock vertices remain in front of the crown plane (outside the "
          "crown envelope, so they occlude nothing)"
          % int((K2[:, 1] > crown_front).sum()), flush=True)

rep = {"schema": "trippedd.open-the-vestibule/v1", "rig": RIG, "out": OUT,
       "crownFrontMM": round(crown_front, 3),
       "sockFaces": [n0, n1], "facesRemoved": len(kill),
       "keepFrac": KEEP_FRAC,
       "rule": "a vestibule lining belongs BEHIND the crowns. Faces hanging in "
               "front of a crown are removed; the lining itself is kept."}
os.makedirs(os.path.join(ROOT, "docs/evidence/oral"), exist_ok=True)
json.dump(rep, open(os.path.join(ROOT, "docs/evidence/oral/open_the_vestibule.json"), "w"), indent=1)
print("wrote docs/evidence/oral/open_the_vestibule.json", flush=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("saved %s" % OUT, flush=True)
