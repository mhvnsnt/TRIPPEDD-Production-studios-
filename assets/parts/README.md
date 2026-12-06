# MARS — every part of every attempt, as an individual piece

Owner: *"Start over from base glb but preserve all parts from the failures as individual pieces so
we can get a clean redo off of the original glb."*

**A clean redo is only safe if nothing can be lost by doing it.** Before this directory existed,
every part of his head lived only *inside* a `.blend` — so retrieving one tooth, the tongue, or one
failed variant's shattered skin meant opening a 14–32 MB scene in Blender, and no other agent and no
CI runner could do it at all. That is OWNER LAW #6 one level below the file: the **file** was
published, the **parts** were not.

## Retrieve a part — numpy alone, no Blender

```python
import json, numpy as np
m = json.load(open("assets/parts/PARTS_MANIFEST.json"))
d = np.load("assets/parts/2fd22a600bb3.npz")      # the canonical face

d["verts"]                 # (N,3) float32, Blender space
d["poly_sizes"], d["poly_verts"]   # polygons, N-GONS PRESERVED (not triangulated)
d["poly_material"], d["smooth"]    # material index and shading flag per face
d["uv"], d["loop_normals"]         # PER LOOP — a vertex position is not a surface
d["key::blink_own_L"]      # (N,3) delta from the basis, per shape key
d["vg_i::jaw"], d["vg_w::jaw"]     # sparse vertex group (indices, weights)
```

Or open `assets/parts/<sha12>.glb` in anything.

**The `.glb` does NOT carry shape keys.** glTF writes each key as a full vertex array, which made
MARS_MESH a 52 MB file where the `.npz` stores the same 88 keys as deltas compressing to 8.6 MB —
263 MB across the set for data the `.npz` already carries better. The `.npz` is authoritative for
keys, weights and split normals; the `.glb` is the openable view. Textures are written **once**, to
`textures/`, not once per part.

## What is here

24 unique parts from 7 sources, **55 MB**, with 18 repeat appearances deduped — `MARS_TEETH_UPPER`
is byte-identical across five blends and is stored once, with the manifest recording all five places
it appears. Every part's `npzSha256` is verified against the bytes on disk; all 24 pass.

| source | what it is |
|---|---|
| `rigs/MARS_FACE.blend` | **canonical.** 88 keys, carved cavity, split lip seam, recessed sock, gum line. Mouth gate 7 of 8 |
| `rigs/MARS_ORAL.blend` | the **known-good oral donor** — `MARS_ORAL_KNOWN_GOOD_RECOVERY.json` forbids rebuilding it from memory |
| `rigs/MARS_rigged.blend` | the earlier whole-head rig, with separate gum and cutter objects |
| `variants/…CONTOUR_DEPTH_CANDIDATE` | the **sheared carve** — corner skin loss 44 of 483 cells → 4 of 483 |
| `variants/…REMESHED_DISTORTED` | failed repair kept as a **look**: crystalline shatter |
| `variants/…REMESHED_D_DISTORTED` | failed repair kept as a **look**: scorched dense triangulation |
| `variants/…socktrim_WRONG_TARGET` | the sock trim that targeted the wrong thing. Kept as the receipt |

A failed repair is a LOOK, not rubbish (OWNER LAW #12). Both distorted variants carry the full FACS
rig and deform normally.

## The manifest answers questions without opening anything

`PARTS_MANIFEST.json` records, per part: sha256, verts, polygons, **n-gon count and max polygon
sides**, materials, every shape key (and which ones **move nothing**, recorded by name rather than
banked as zeros), every vertex group with its vertex count, smooth-face count, whether custom split
normals and UVs are present, bounds in his own millimetres, and every `(blend, object)` it came
from with that blend's own sha256.

So, for example, the three blink candidates on the canonical face, measured straight off the part:

    blink_own_L        moves    274 verts   max travel 12.36 mm
    blink_L            moves  1,841 verts   max travel 25.39 mm
    facs_eyeBlink_L    moves 11,298 verts   max travel  7.19 mm

Regenerate with:

```bash
vendor/blender/blender -b --factory-startup -P tools/character/preserve_failure_parts.py
```

It opens every source read-only and **refuses to save a `.blend` at all.**
