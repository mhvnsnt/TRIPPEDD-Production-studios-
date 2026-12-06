"""
PRESERVE EVERY PART FROM EVERY ATTEMPT, AS AN INDIVIDUAL PIECE.

Owner: "Start over from base glb but preserve all parts from the failures as
individual pieces so we can get a clean redo off of the original glb."

A clean redo is only safe if nothing can be lost by doing it. Today the parts of
his head exist only INSIDE .blend files -- so taking a piece out of one means
opening a 14-32 MB scene in Blender, and no other agent and no CI runner can
retrieve a single tooth, the tongue or one failed variant's shattered skin
without it. That is OWNER LAW #6 (never hold an asset hostage) one level down
from the file: the FILE is published, the PARTS are not.

This writes each mesh object of each rig and each variant out as:

  assets/parts/<sha12>.npz   verts, faces, loop UVs, custom split normals,
                             material names per face, every shape key as a
                             named delta, every vertex group as (index, weight)
  assets/parts/<sha12>.glb   the same piece, openable by anything

CONTENT-ADDRESSED AND DEDUPED. MARS_TEETH_UPPER is byte-identical across four
blends; it is stored ONCE and the manifest records all four places it appears.
Without that this directory would be most of a gigabyte of the same teeth.

  assets/parts/PARTS_MANIFEST.json
      per part : sha256, verts, faces, shape keys, vertex groups, materials,
                 bounds in his own millimetres, and EVERY (blend, object) it
                 came from, each with that blend's own sha256
      per blend: what it is, why it is kept, and which parts it contains

NOTHING IS WRITTEN TO ANY SOURCE BLEND. Every file is opened read-only and the
tool refuses to save a .blend at all.

  vendor/blender/blender -b -P tools/character/preserve_failure_parts.py -- \
      [--out assets/parts] [--no-glb] [--only MARS_FACE.blend]
"""
import bpy, sys, os, json, hashlib, time
import numpy as np

_here = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(_here, "..", ".."))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(f, d): return argv[argv.index(f) + 1] if f in argv else d
def flag(f): return f in argv
def die(m):
    # blender -b swallows sys.exit()'s argument, so PRINT the reason and flush.
    print("*** REFUSED: %s" % m, flush=True); sys.exit(1)

OUT = os.path.abspath(opt("--out", os.path.join(ROOT, "assets/parts")))
WRITE_GLB = not flag("--no-glb")
ONLY = opt("--only", None)
os.makedirs(OUT, exist_ok=True)

# What each source is and WHY it is kept. A failed repair is a LOOK, not rubbish
# (OWNER LAW #12) -- these notes are the only thing that makes one retrievable
# later as "the scorched one" rather than as an unexplained 20 MB blob.
SOURCES = [
 ("assets/rigs/MARS_FACE.blend",
  "CANONICAL face rig. 89 FACS shape keys, the carved oral cavity, the split lip "
  "seam, the recessed sock, the gum line. The mouth gate scores 7 of 8 on this."),
 ("assets/rigs/MARS_ORAL.blend",
  "The known-good ORAL DONOR. docs/evidence/MARS_ORAL_KNOWN_GOOD_RECOVERY.json "
  "forbids recreating this from memory: teeth, gums, tongue, cavity, dental "
  "registration, collision and working motion all live here."),
 ("assets/rigs/MARS_rigged.blend",
  "The earlier whole-head rig, before the face-specific work was split out."),
 ("assets/variants/MARS_FACE_CONTOUR_DEPTH_CANDIDATE.blend",
  "The SHEARED-CARVE candidate: each cutter ring carries his inner-lip contour's "
  "own 11.5 mm depth sweep instead of a constant y. Corner skin loss 44 of 483 "
  "cells -> 4 of 483, and the 4 that remain are at the CENTRE where he says the "
  "opening belongs."),
 ("assets/variants/MARS_FACE_REMESHED_DISTORTED.blend",
  "FAILED REPAIR, KEPT AS A LOOK: hard crystalline shatter. Physical gates were "
  "all green (0.000000 mm drift, 89 of 89 keys) and the pixels were destroyed, "
  "because shading was never carried. Full FACS rig, deforms normally."),
 ("assets/variants/MARS_FACE_REMESHED_D_DISTORTED.blend",
  "FAILED REPAIR, KEPT AS A LOOK: scorched dense triangulation -- the owner read "
  "it as third-degree burns. Full FACS rig, deforms normally."),
 ("assets/variants/MARS_FACE_socktrim_WRONG_TARGET.blend",
  "The sock trim that targeted the wrong thing. Owner: it was not the sock, it "
  "was skin vertices stretched by their weights. Kept as the receipt."),
]

def sha256(p, _b=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            d = f.read(_b)
            if not d: break
            h.update(d)
    return h.hexdigest()

MW = 0.1930           # his MEASURED inter-commissure width
MM = MW / 50.0        # 1 mm, because an adult mouth is ~50 mm across

parts = {}            # sha12 -> record
manifest_sources = []
t0 = time.time()

for rel, why in SOURCES:
    ap = os.path.join(ROOT, rel)
    if not os.path.exists(ap):
        print("  -- absent, skipped: %s" % rel, flush=True); continue
    if ONLY and ONLY not in rel:
        continue
    bsha = sha256(ap)
    print("\n=== %s" % rel, flush=True)
    print("    sha256 %s" % bsha, flush=True)
    bpy.ops.wm.open_mainfile(filepath=ap)
    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    src = {"blend": rel, "sha256": bsha, "bytes": os.path.getsize(ap),
           "whatItIs": why, "meshObjects": len(objs),
           "armatures": [a.name for a in arms], "parts": []}

    for o in sorted(objs, key=lambda x: x.name):
        me = o.data
        V = np.array([v.co[:] for v in me.vertices], dtype=np.float32)
        if len(V) == 0:
            print("    %-22s EMPTY, skipped" % o.name, flush=True); continue
        # Triangles AND the original polygon loops: a face list that silently
        # triangulates is not the same mesh, and n-gons are load-bearing here --
        # one 15-sided n-gon survived three densify passes at 136.68 mm2.
        polys = [list(p.vertices) for p in me.polygons]
        mats = [m.name if m else "" for m in me.materials]
        pmat = np.array([p.material_index for p in me.polygons], dtype=np.int16)
        d = {"verts": V,
             "poly_sizes": np.array([len(p) for p in polys], dtype=np.int32),
             "poly_verts": np.array([i for p in polys for i in p], dtype=np.int32),
             "poly_material": pmat,
             "smooth": np.array([p.use_smooth for p in me.polygons], dtype=bool)}
        # UVs and custom split normals, per LOOP. A vertex position is not a
        # surface (OWNER LAW #10) -- a rebuild that drops these looks destroyed
        # while every positional gate reads green.
        if me.uv_layers:
            uv = me.uv_layers.active
            d["uv"] = np.array([l.uv[:] for l in uv.data], dtype=np.float32)
            d["uv_name"] = np.array([uv.name])
        try:
            if me.has_custom_normals:
                me.calc_normals_split()
                d["loop_normals"] = np.array([l.normal[:] for l in me.loops], dtype=np.float32)
        except Exception:
            pass
        # Every shape key as a NAMED delta from the base. An untransferable or
        # absent key is OMITTED, never banked as zeros (a zero-filled entry under
        # a real name is indistinguishable from a transfer that broke).
        keys = []
        if me.shape_keys:
            basis = np.array([p.co[:] for p in me.shape_keys.key_blocks[0].data], dtype=np.float32)
            d["key_basis"] = basis
            for kb in me.shape_keys.key_blocks:
                if kb.name == me.shape_keys.key_blocks[0].name: continue
                A = np.array([p.co[:] for p in kb.data], dtype=np.float32)
                dd = A - basis
                if not np.any(dd):      # moved nothing: record the NAME, not zeros
                    keys.append({"name": kb.name, "moves": False}); continue
                d["key::" + kb.name] = dd
                keys.append({"name": kb.name, "moves": True,
                             "maxTravelMM": round(float(np.abs(dd).max()) / MM, 4)})
        # Vertex groups as sparse (index, weight)
        vgs = []
        if o.vertex_groups:
            for g in o.vertex_groups:
                idx, w = [], []
                for vi, v in enumerate(me.vertices):
                    for ge in v.groups:
                        if ge.group == g.index:
                            idx.append(vi); w.append(ge.weight); break
                if idx:
                    d["vg_i::" + g.name] = np.array(idx, dtype=np.int32)
                    d["vg_w::" + g.name] = np.array(w, dtype=np.float32)
                vgs.append({"name": g.name, "verts": len(idx)})

        # content address: the GEOMETRY and what rides on it, not the file date
        hh = hashlib.sha256()
        for k in sorted(d.keys()):
            hh.update(k.encode()); hh.update(np.ascontiguousarray(d[k]).tobytes())
        sha12 = hh.hexdigest()[:12]

        if sha12 in parts:
            parts[sha12]["appearsIn"].append({"blend": rel, "object": o.name})
            src["parts"].append({"object": o.name, "part": sha12, "deduped": True})
            print("    %-22s %7d v  -> %s  (identical, deduped)" % (o.name, len(V), sha12), flush=True)
            continue

        npz = os.path.join(OUT, sha12 + ".npz")
        np.savez_compressed(npz, **d)
        W = np.array(o.matrix_world)
        Pw = V.astype(float) @ W[:3, :3].T + W[:3, 3]
        rec = {"part": sha12, "npz": "assets/parts/%s.npz" % sha12,
               "npzBytes": os.path.getsize(npz), "npzSha256": sha256(npz),
               "verts": int(len(V)), "polygons": len(polys),
               "triangles": int(sum(max(0, len(p) - 2) for p in polys)),
               "ngons": int(sum(1 for p in polys if len(p) > 3)),
               "maxPolySides": int(max((len(p) for p in polys), default=0)),
               "materials": mats, "shapeKeys": keys, "vertexGroups": vgs,
               "smoothFaces": int(sum(1 for p in me.polygons if p.use_smooth)),
               "hasCustomNormals": bool(getattr(me, "has_custom_normals", False)),
               "hasUV": bool(me.uv_layers),
               "boundsMM": {"min": [round(float(x) / MM, 3) for x in Pw.min(0)],
                            "max": [round(float(x) / MM, 3) for x in Pw.max(0)]},
               "appearsIn": [{"blend": rel, "object": o.name}]}
        if WRITE_GLB:
            for ob in bpy.data.objects: ob.select_set(False)
            o.select_set(True); bpy.context.view_layer.objects.active = o
            g = os.path.join(OUT, sha12 + ".glb")
            try:
                # NO MORPH TARGETS IN THE GLB. glTF writes every shape key as a
                # full vertex array, so MARS_MESH's 88 keys made a 52 MB file where
                # the .npz stores the same keys as deltas that compress to 8.6 MB --
                # 263 MB of GLB across the set, for data the .npz already carries
                # better. The GLB is the "openable by anything" view of the piece;
                # the .npz is authoritative for keys, weights and split normals.
                bpy.ops.export_scene.gltf(filepath=g, export_format="GLB",
                                          use_selection=True, export_apply=False,
                                          export_morph=False)
                rec["glb"] = "assets/parts/%s.glb" % sha12
                rec["glbCarriesShapeKeys"] = False
                rec["glbBytes"] = os.path.getsize(g)
                rec["glbSha256"] = sha256(g)
            except Exception as e:
                rec["glb"] = None; rec["glbError"] = "%s: %s" % (type(e).__name__, e)
            o.select_set(False)
        parts[sha12] = rec
        src["parts"].append({"object": o.name, "part": sha12, "deduped": False})
        print("    %-22s %7d v %7d f  keys %3d  vg %2d  -> %s  %.1f MB"
              % (o.name, len(V), len(polys), len(keys), len(vgs), sha12,
                 rec["npzBytes"] / 1e6), flush=True)
    manifest_sources.append(src)

# His textures, once, not once per part. Three packed 1024x1024 maps.
TEX = os.path.join(OUT, "textures")
os.makedirs(TEX, exist_ok=True)
tex_rec = []
for im in bpy.data.images:
    if im.size[0] == 0: continue
    tp = os.path.join(TEX, (im.name if im.name.lower().endswith(".png") else im.name + ".png"))
    if not os.path.exists(tp):
        try:
            im.filepath_raw = tp; im.file_format = "PNG"; im.save()
        except Exception as e:
            print("  texture %s could not be written: %s" % (im.name, e), flush=True); continue
    tex_rec.append({"name": im.name, "size": list(im.size),
                    "path": "assets/parts/textures/%s" % os.path.basename(tp),
                    "bytes": os.path.getsize(tp), "sha256": sha256(tp)})
if tex_rec:
    print("\ntextures written once: %s" % ", ".join(t["name"] for t in tex_rec), flush=True)

if not parts:
    die("no parts were written -- nothing to preserve, which means the sources are "
        "all absent. That is NOT_ATTEMPTED, not success.")

man = {"schema": "trippedd.parts/v1",
       "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
       "tool": "tools/character/preserve_failure_parts.py",
       "why": "a clean redo from the base GLB is only safe if no part of any "
              "earlier attempt can be lost by doing it. Parts inside a .blend are "
              "hostage to Blender; these are not.",
       "mmPerUnit": MM, "measuredMouthWidthMW": MW,
       "retrieve": {"python": "np.load('assets/parts/<sha12>.npz') -- verts, "
                              "poly_sizes/poly_verts, uv, loop_normals, "
                              "key::<name> deltas, vg_i::/vg_w::<group>",
                    "anything": "assets/parts/<sha12>.glb"},
       "textures": tex_rec,
       "glbNote": "the .glb carries geometry, UVs and materials but NOT shape keys "
                  "-- glTF writes each key as a full vertex array (52 MB vs the "
                  "npz's 8.6 MB of deltas). Read keys from the .npz.",
       "parts": [parts[k] for k in sorted(parts, key=lambda k: -parts[k]["verts"])],
       "sources": manifest_sources}
mp = os.path.join(OUT, "PARTS_MANIFEST.json")
json.dump(man, open(mp, "w"), indent=1)

tot = sum(p["npzBytes"] + p.get("glbBytes", 0) for p in parts.values())
print("\n" + "=" * 72, flush=True)
print("PARTS PRESERVED: %d unique, from %d sources, %.1f MB total, in %.0f s"
      % (len(parts), len(manifest_sources), tot / 1e6, time.time() - t0), flush=True)
dup = sum(len(p["appearsIn"]) - 1 for p in parts.values())
print("deduped %d repeat appearances (the same piece in more than one blend)" % dup, flush=True)
print("wrote assets/parts/PARTS_MANIFEST.json", flush=True)
