# MARS — ORAL ASSEMBLY HANDOFF
## The industry-standard method, every measured number, and every approach that failed

**Audience:** any agent or artist picking up MARS's mouth — Claude, ChatGPT, Grok, Rocket, a human.
**Status:** authoritative. Supersedes anything said in chat.
**Why this document exists:** the mouth was built, measured and working, and was then lost because
it lived in a shell history and a gitignored `renders/` directory. Reconstructing it cost a full
day. See OWNER LAW #13. **This file is the remedy. Do not re-derive what is written here.**

---

## 0. READ THIS FIRST — THE FIVE THINGS THAT WASTE A DAY

1. **Run `mouth_proof.py` BEFORE you build anything.** It is the arbiter. On 2026-09-13 it returned
   **7 of 8, beating the previous day on every anatomy check**, after eight hours of remesh
   experiments that were never asked for. The answer was one command away the whole time.
2. **`blender -b` exits 0 after a Python exception.** Never trust the exit code. **Grep the output
   for a `saved`/`wrote …blend` line.** `rig_face.py` once printed its entire healthy report —
   every shape key, every FACS travel figure — and wrote nothing, because it raised after the last
   print. One line: an early guard returned 3 values where the other return gives 5.
3. **`vendor/blender` is a symlink into scratch and disappears with the container.**
   `bash tools/doctor.sh --fix` restores the toolchain. Check before blaming code.
4. **MARS is canonically a FLOATING HEAD.** Neon-blue skin, violet dreadlocks, glowing forehead
   sigil, solid white eyes *on purpose*. Never a humanoid with a body rig.
5. **Pull the open source first (OWNER LAW #3).** Blender ships SURFACE_DEFORM, DATA TRANSFER,
   `bisect_plane`, `beautify_fill`, `dissolve_degenerate`, `vertex_group_smooth`, Rigify. ICT-FaceKit
   is in `vendor/ict/`. Hand-rolling beside them has lost two full attempts.

---

## 1. WHAT THE ASSEMBLY IS

| object | verts | shape keys | role | safe to cut faces? |
|---|---|---|---|---|
| `MARS_MESH` | 61,095 | **89** | his head: skin + the carved cavity wall (`MARS_ORAL_MAT` slot) | **NO** — 89 keys are absolute positions |
| `MARS_MOUTH_SOCK` | 406 | 0 | vestibule lining (between lip and teeth) | yes |
| `MARS_TEETH_UPPER` | 1,440 | 0 | crowns **and gums** share this object | yes |
| `MARS_TEETH_LOWER` | 1,440 | 0 | same | yes |
| `MARS_TONGUE` | 933 | **32** | tongue | **NO** |
| `MARS_CAVITY` | — | — | the air pocket. **Not** a mesh boolean of the head | n/a |

**`MARS_TEETH_*` carries crowns AND gums in one object, so the OBJECT cannot answer "is a crown
visible". Classify by MATERIAL.** This cost a wrong diagnosis once.

**Anatomy is sized from a measured anchor, never a bounding-box fraction.** `MW = 0.1930` is his
measured inter-commissure width; an adult mouth is ~50 mm, so **1 mm = MW/50**. Every number in this
document is in those millimetres. A maxillary central incisor is 8.6 × 10.5 mm = 0.172 × 0.210 MW.
The parametric arch that preceded it gave 0.056 × 0.120 — a third of the width, which is why the
teeth read as pegs.

---

## 2. THE BUILD — ONE COMMAND

```bash
bash tools/doctor.sh --fix                       # toolchain. vendor/blender lives in scratch.
bash tools/character/build_mouth.sh              # from the canonical rig
bash tools/character/build_mouth.sh --from-glb   # full clean redo from MARS_source.glb
bash tools/character/build_mouth.sh --dry-run    # print the plan
```

Every stage checkpoints first (OWNER LAW #12) and gates. **A stage that refuses STOPS the build.**
It is never skipped. The script works on `renders/_mouth_build/MARS_FACE_BUILD.blend` and **never
writes the canonical rig** — promotion is a separate, deliberate step.

### WHY THE ORDER IS THE ORDER — each line is a measured dependency

| # | stage | why it must be here |
|---|---|---|
| 0 | weld + carve | `oral_cavity.py` rebuilds `MARS_ORAL`; `rig_face.py` re-derives every weight from it |
| 1 | rig_face | weights must exist before anything measures deformation |
| 2 | lip seam | **CUT before SPLIT.** One face 22× the median area spans his upper to his lower lip; across 7.9 mm of his mouth there is *no edge* for `split_edges` to act on. `bisect_plane` first |
| 3 | palate weights | unweighting the palate changes which faces stretch, so a shard count taken before it measures the wrong rig |
| 4 | vestibule | the sock must come off the crowns before crown exposure can be measured |
| 5 | densify rim | **TRIANGULATE FIRST.** `subdivide_edges` adds verts along an n-gon's *edges* and leaves its AREA invariant |
| 6–7 | relax + beautify rim | boundary smoothing, then edge rotation. Neither moves a vertex off the surface |
| 8 | weighted shards | weight smoothing, after all geometry is final |
| 9–10 | gum line, tongue | dental dressing, last |
| 11–12 | **mouth_proof + mouth_truth** | the arbiter. Not a formality |

---

## 3. EVERY DEFECT, ITS CAUSE, AND ITS MEASURED FIX

### 3.1 The grey sheet hanging in the middle of his open mouth
**Owner:** *"the thing stretching in the middle of the mouth over the tongue matched the gray inner
walls of the mouth. So that means it's the inside of the mouth skin being stretched."* Correct.

Grey = `MARS_ORAL_MAT`, the carved inner-mouth wall — a material slot on `MARS_MESH`. Those vertices
carried **jaw weight**, so his palate was dragged from the roof of his mouth down to his lower teeth
every time it opened. **His palate is not part of his jaw.**

`tools/character/unweight_upper_oral_wall.py` — weight repair only, nothing cut, nothing moved at rest.

    upper wall (palate) travel   p90 3.60 -> 1.30 mm    max 41.79 -> 4.99 mm
    lower wall travel            43.82 mm, unchanged (his mouth still opens)
    2,541 vertices freed         rest drift 0.000000 mm

> **GATE LESSON, third instance in this repo.** The first version gated on the **MEDIAN** travel over
> 30,420 vertices — **0.00 before and after**, because most of his palate never moved. It refused a
> working repair. The defect is entirely in the TAIL. **Ask whether the metric can express the
> failure.** (Siblings: occlusion counting a lid peeling an eye *open* as 84% closed; teeth passing
> every physical check while reading as separate pegs; band-averaging a lid margin.)

### 3.2 The blade/shard hanging across the mouth
**Not a modelling error — a sampling error.** Linear blend skinning is exact **only at vertices**. A
large triangle chords straight across the true deformed surface. A **68 mm²** cavity triangle read as
a blade. The carved cavity wall had **377 giant faces**.

`densify_mouth_rim.py --include-cavity --rim-by-face --triangulate-region --max-face-mm2 25 --region-mm 18`

    n-gons in region            152 -> 0
    faces over 25 mm2            27 -> 0
    worst face             136.68 -> 2.87 mm2
    cavity median           20.04 -> 0.06 mm2
    neighbour angle p90      39.0 -> 5.2 deg
    rest drift                   0.000000 mm      shape keys 89 of 89

### 3.3 My own densify pass CREATED the shards
First run: **n-gons 210 (max 15 sides) → 1,666 (max 51 sides).** `subdivide_edges` with grid fill
produces n-gons. `use_grid_fill=True` on freshly triangulated geometry **segfaults Blender**.

Two further errors on the same tool, both worth knowing:
- Face 19813 survived **three passes and +214,408 vertices at exactly 136.68 mm²** — a 15-sided
  n-gon. `subdivide_edges` never splits one. **Triangulate first.**
- Per-pass triangulation keyed on `keep` missed the n-gons the pass itself made (152 → **15,650**).
  New vertices carry indices not in `keep`. **Select by region distance, not by an index set.**

### 3.4 The top-lip flap
**338 of 342 vertices carried jaw weight 1.000 next to neighbours at 0.000.** The seam was properly
split; the weights across it were a cliff. `vertex_group_smooth` is the tool.

### 3.5 The torn lip rim
The rim is **ONE clean loop**: 1,478 degree-2 vertices, 4 endpoints, turn median 0.0°, **p99 151.6°,
max 171.1° — 124 spikes over 60°.** A handful of vertices, not a bad loop.

`relax_lip_rim.py`: **124 → 14 spikes**, p90 42.1 → 15.2°, median vertex moved 0.116 mm, nothing cut.

### 3.6 The sock curtain
    upper crowns front edge   y +1.34 mm
    MARS_MOUTH_SOCK           y +0.06 mm   ->  1.28 mm IN FRONT of the crowns
    MARS_ORAL_MAT cavity wall y -2.18 mm   ->  3.52 mm IN FRONT of the crowns

A vestibule lining belongs **behind** the crowns. `open_the_vestibule.py` removes only the faces
hanging in front of a crown: **143 of 406 faces, sock occlusion 11.1% → 0.9%.** The lining is kept —
a deleted sock reads as a hole into his skull.

### 3.7 The gum line / "baby teeth growing out of the gums"
`set_gum_line.py` slides the gingival margin along the arch's occlusal axis, weighted so the margin
travels and the root end anchors.

    lower crown exposure   44% -> 65%        upper   38% -> 63%
    pure-crown vertices moved: 0             tallest crown 10.81 mm (limit 11.5 = "that is a fang")

**He never asked for a donor swap.** *"I never said to swap the donors or to swap the teeth or to
swap the gums. I said to do some edits."* Edit the geometry that is there.

### 3.8 Weighted shards, everywhere — not just at the opening
**Owner:** *"All the weighted shards are an issue, not just at the opening. They're all throughout
the mouth."* This forced a definition change and it is the single most important idea in this file:

> **A WEIGHTED SHARD IS A DEFORMATION DEFECT, NOT A REST DEFECT.** A face that is *fine at rest* and
> is stretched into a spike by the deformation, because its vertices carry weights that disagree.
> **Counting rest slivers cannot see one. Cutting cannot fix one** — both halves inherit the torn
> weights.

Measured as aspect ratio (longest edge / shortest) at rest **and** at jaw 31°, across the whole oral
region. `fix_weighted_shards.py`:

    weighted shards (aspect > 8 under deformation)   1,550 -> 1,388      PARTIAL
    rest drift 0.000000 mm                           shape keys 89 of 89

**That is 10% and it is not a fix.** Recorded as PARTIAL (OWNER LAW #14). The remainder is topology.

---

## 4. WHAT IS LEFT, AND WHY CUTTING CANNOT FIX IT

**261 faces fill his entire mouth.** 23 faces still span the lip crease; **14 are visible at jaw 30°
with 1,008 rays landing on them — they ARE the pale shards.** They are 17–23 mm² fragments.

Both attempts to cut them away are in the tool and **default to OFF because they measured worse:**

| attempt | oral share of frame | straddling faces |
|---|---|---|
| the plain cut | **15.24%** | 23 — **promoted** |
| `--residual-rounds 3` | 15.11% | 23 → 26 |
| `--densify-passes 2` | 14.22% | +2,804 verts, no pixel gain |

The count rises while the pixels stay flat. Same conclusion as **THE LID CANNOT BE BUILT OUT OF
THREE VERTICES** (his animated cage has 2–3 vertices within 3 mm of a 6.03 mm painted eye aperture).

**The remedy is RETOPOLOGY of the mouth region, not more cutting.** Candidates, in order:
1. **Blender's own Quadriflow / Remesh** on an isolated mouth region, then **DATA TRANSFER** (not a
   hand-rolled per-loop copy) for UVs, custom split normals and vertex groups.
2. **Instant Meshes** / **Remi** for a field-aligned quad region.
3. Bind the full-resolution `MARS_source.glb` to the cage with **SURFACE_DEFORM** for render
   (`MARS_source.glb` 1,940,858 tris, median edge 0.48 mm vs the LOD's 55,920 tris, median 2.02 mm,
   p95 11.66 mm — the "PS1 game" triangles the owner saw are GEOMETRY, not texture).

> **SURFACE_DEFORM BUYS SHADING AND SILHOUETTE, NOT ARTICULATION.** A high-res mesh driven by a
> 3-vertex lid still has a 3-vertex lid. The cage needs geometry where the feature is.

### The four things that block a SURFACE_DEFORM bind, in the order the modifier reveals them
1. *"Target has edges with more than two polygons"* — 12 non-manifold edges. SPLIT them.
2. *"Target contains concave polygons"* — TRIANGULATE. **Order matters:** split-then-triangulate
   leaves 3 NEW non-manifold edges. **Triangulate FIRST.**
3. *"Target contains invalid polygons"* — found by ELIMINATION: **the target's ARMATURE modifier
   blocks the bind.** Disable the target's modifiers, bind, put them back. A bind is taken at rest.
4. `surfacedeform_bind` only FLAGS the bind. `is_bound` stays False until the modifier next
   evaluates — checking it immediately reads False on a bind that is about to succeed.

---

## 5. REJECTED APPROACHES — DO NOT TRY THESE AGAIN

| approach | measured result |
|---|---|
| `clean_the_rim.py` (`dissolve_degenerate` on the rim) | rim spikes **29 → 38, WORSE.** Deliberately not restored |
| trim the sock corners for the rest leak | **REFUSED** once the carve was fixed — it no longer reduces anything. 271 faces for nothing |
| push the corner cavity wall deeper | leak **981 → 981.** No change at all; 109 verts moved up to 14.72 mm |
| shrinkwrap corners to the uncarved scan, `\|x\|>16 ∧ depth>12` | selected **22,998 verts** = most of his head. Refused on the selection |
| commissure sphere, 14 mm in 3D | **8 verts.** The crater is 38–52 mm deep; a sphere cannot reach it |
| commissure distance in the lip plane, 14 mm | 96 verts projected onto his own scan; leak **919 → 924, worse** |
| `holes_fill` on the 25 commissure boundary edges | **2 faces.** They are scattered, not a loop |
| `recalc_face_normals` | **2 of 54,720 flipped.** Normals were already consistent |
| a second bisect pass | straddlers **36 → 23 → 28.** One pass |
| derive the seam from the mesh's own crease | **94** straddling faces vs the measured contour's 36, and recovered LESS mouth (3.92% vs 5.02%) |
| swap the tooth/gum donor | **he never asked for it.** Edit what is there |
| `hotwords` in ASR (unrelated, same lesson) | measured WORSE, 73 vs 84 words |

**Eight hypotheses at the commissure all failed because they were restoring skin the carve had
already destroyed.** The real cause: `oral_cavity.py` lofted every ring onto a **constant y**, while
his inner-lip contour **sweeps 11.5 mm in depth** (+4.5 mm at the commissures, −7.0 mm at the
centre). At the corners the front rings sat *in front of his own lip line* and the cutter emerged
through his cheek. Fixed by shearing each ring onto the contour's own depth
(`SHEAR_W = [1,1,1,.6,.25,0,0]`):

    cells where his corner skin is gone   44 of 483 -> 4 of 483 (and the 4 are at the CENTRE,
                                                      which is where he says the opening belongs)
    best visible teeth                    5 -> 72  becomes  9 -> 88 of 240
    rest leak                             538 rays -> 101 of 24,321

---

## 6. THE TARGET, AND THE ANCHOR TO BUILD ON

**`docs/evidence/mouth/TARGET_20260912_8of8_03_WIDE_mouth.png`** — 2026-09-12 01:01, **8 of 8 physical checks**. This is
the frame the owner photographed and sent back. Clean lip opening, smooth maroon cavity, **no shards,
no sheet, no torn rim.** Its only defect is peg-like teeth, which have since been fixed.

**`03_WIDE_mouth.png` IS A ROTATING SLOT, NOT A NAME FOR THE TARGET.** Every
`publish_evidence.py` run moves the current frames to `prev/` and writes the new ones into the plain
names. That is correct — it is why nothing is ever lost — but it means a document citing
`docs/evidence/mouth/03_WIDE_mouth.png` as "the target" silently starts citing the newest render.
That happened on 2026-12-06. The target is pinned at
`docs/evidence/mouth/TARGET_20260912_8of8_03_WIDE_mouth.png` (sha256 `d7d712dc…`); see
`docs/evidence/mouth/TARGET_README.md`. **A known-good reference must be immutable.**

**CRITICAL — do NOT revert to it.** Owner, verbatim:

> *"it didn't have any gums. It didn't have any mouth sock… the teeth shapes weren't realistic… But
> you see the mouth opening was perfect, and there was no shards from the inner skin or the tears or
> triangles, none of that. That's the shit you need to fix, but you need to fix it **ON TOP OF OUR
> BETTER WORK**."*

So: keep the gums, the sock, the improved teeth, the sheared carve. Fix the opening and the shards.

**The recovery rule, `docs/evidence/MARS_ORAL_KNOWN_GOOD_RECOVERY.json`** — prohibited actions:
whole-face oral regeneration · synthetic radial skin jaw deformation · height-cutoff skin
deformation · replacement tooth grid · replacement sphere/cube cavity · silent overwrite of the
known-good donor.

### The gate's current score — `mouth_proof.py --rig assets/rigs/MARS_FACE.blend` → 7 of 8

| check | 09-12 | 09-13 | |
|---|---|---|---|
| WIDE shows real teeth | 4.8% | **8.7%** | PASS |
| WIDE shows the tongue | 7.8% | **8.4%** | PASS |
| WIDE shows cavity behind them | 28.3% | **28.5%** | PASS |
| OPEN parts the lips | 11.13% | 10.71% | PASS |
| MM closes the mouth | 0.0% | 0.2% | PASS |
| OH and EE are different mouths | 0.0834 | 0.0834 | PASS |
| REST at most a hint of upper teeth | 0.0% | 0.8% | PASS |
| REST reads as a closed mouth | 0.6%+0.0% | 1.3%+0.1% | **FAIL** |

**His lips must part at the CENTRE, not the sides** (owner, explicitly). His lips already meet from
x −15 to +20 mm. The remaining rest leak is 4 cells, at the centre.

---

## 7. MEASUREMENT RULES THAT ARE NOT OPTIONAL

1. **A gate with zero checks reports "0/0 PASS".** `passed == len(checks)` is true when both are
   zero. `mouth_proof.py` now **exits** if a set runs no checks. A pose naming a control the rig does
   not have renders exactly like REST, so the pose list is validated against the live shape keys.
2. **A rendered pixel is not an assigned material** unless the render conditions establish it.
   Blender's default view transform re-maps an emission colour. Force **Standard / look None /
   exposure 0 / gamma 1** before any material-ID pass.
3. **`scene.ray_cast` IGNORES `hide_render` entirely.** An aperture survey once reported
   `sock 9.9% / teeth 2.2%` of a frame containing **zero pixels** of either. The control that settles
   it: a false-colour render with the skin hidden comes back 100% background.
4. **A reference object imported for a repair blocks the measurement that judges the repair.** One
   snippet reported corner leak 5 / middle 0 on a rig that measured 919 / 62 minutes earlier, because
   it left the uncarved scan in the scene. Delete it *before* measuring.
5. **Rebuild the renderer's own (right, up, forward) — never world axes.** His head rests ~32.6°
   pitched back and the FRONT camera's right vector is **(−0.995, 0.055, −0.081)**. A world-axis
   overlay mirrored every marker and invented "flying hair verts" that did not exist.
   `face_plate.head_frame`, whose convention is **"fwd = out of the face"** (verified against a
   feature he drew: `dot(to nostril_L, fwd) = +0.68`, `nostril_R = +0.93`).
6. **One threshold, in the target's units.** `MOVE_EPS = 0.05% of head height`. A raw 1e-4 epsilon on
   a 25-unit head is four parts per million — registration noise — and made two tests contradict each
   other about the same shape.
7. **float32 ULP at his scale ≈ 2.6e-6 mm.** A shape-key tolerance finer than that is a broken gate,
   not a strict one. `SK_TOL_MM = 1e-3`.
8. **A guard firing on a TIE is not a failing gate.** `median(along) <= 0` refused a good blink
   rebuild where 286 of 550 band vertices were **exactly zero** — the canthus vertices, where the lid
   lines meet and the lid has nowhere to travel. Take the verdict over the vertices that move.
9. **A fit can only be checked against something OUTSIDE itself.** `canonical_fit.json` reported a
   **0.0000 mm residual while being wrong by up to 38.9 mm**, because it was built from the same
   landmarks it was validated against.
10. **NOT_ATTEMPTED ≠ ATTEMPTED_AND_EMPTY ≠ SUCCEEDED.** An analyzer that never ran cannot testify
    that a clip is silent. The most expensive bug class in this project, hit four times.
11. **Watch it MOVE (OWNER LAW #4).** Anything that moves is judged as a SEQUENCE. A still cannot
    show whether a lid travels or an outline sits still — exactly the bug that survived six turns.
12. **When the metric and the picture disagree, the picture wins and the METRIC IS THE BUG.**

---

## 8. SESSION DISCIPLINE — ONE BLENDER, HELD OPEN

Answering ONE question about his mouth once cost **TEN Blender launches**.

```bash
bash tools/session/start.sh assets/rigs/MARS_FACE.blend     # ready in 4.0 s
./.trippedd_venv/bin/python tools/session/client.py exec-file tools/session/snippets/X.py
bash tools/doctor.sh                                        # is a session live? 2 s
```

Measured on the same machine: session start **4.0 s once**; full object/material/visibility
inspection **0.055 s**; evaluated geometry export with normals + manifold + degenerate checks
**0.98 s**; an 800-ray crown occlusion measurement **0.108 s**; a four-way A/B of sock placements
**0.140 s**. Each of those was a ~90–120 s launch and a turn.

**ORDER OF WORK, cheapest first, never skip up:**
- **LEVEL 0** counts, transforms, weights, keys, visibility, topology stats. No render.
- **LEVEL 1** isolated diagnostic renders — material IDs, masks, single components.
- **LEVEL 2** full deformation, lighting, shot render. Only when 0 and 1 say it is worth it.

**Find a listener by PORT, never by matching a command line.** `pkill -f worker_http.py` and a
`/proc` scan both matched the shell running the scan and killed it — twice, exit 144.
Use `fuser -k 8788/tcp`, or match on the process's `exe` being Blender.

**Judge a part with the gate written for it.** Everything rendered with a hot key light at ortho
2.4–2.6 looked far worse than the mouth is. The repo's own proof camera showed a working mouth.

---

## 9. QUARANTINE, VERSIONING, PROMOTION

```
DONOR -> REPAIR -> REVIEW BLEND -> EVIDENCE -> PHYSICAL *AND* VISUAL GATES -> PROMOTE
```
never `repair -> overwrite canonical -> discover it broke something`.

```bash
python tools/checkpoint.py save <label> --note "..."   # content-addressed, immutable, refuses overwrite
python tools/checkpoint.py verify                      # re-hashes every tracked file
bash tools/character/promote_candidate.sh --candidate <blend> --yes
```

`promote_candidate.sh` moves the rig **and everything indexed against it** together
(`MARS_ORAL.blend`, `_mars_verts.npy`, `assets/donor/facs/`, the hair zones) and **dry-runs unless
given `--yes`**.

**A failed repair is a LOOK, not rubbish (OWNER LAW #12).** `assets/variants/` holds them, named,
with what they are and why they might be wanted — both current entries carry the full 89-key FACS rig
and deform normally:
- `MARS_FACE_REMESHED_DISTORTED.blend` — hard crystalline shatter (shading never carried)
- `MARS_FACE_REMESHED_D_DISTORTED.blend` — scorched dense triangulation ("third degree burns")
- `MARS_FACE_socktrim_WRONG_TARGET.blend` — the sock trim that targeted the wrong thing

**SIX TOOLS COULD ONLY EVER WRITE TO CANONICAL** and one of them overwrote the good mouth under the
eye work. `recess_sock`, `open_the_sock`, `trim_sock_corners`, `close_corners`, `repair_corner_skin`
saved to a **hardcoded** `assets/rigs/MARS_FACE.blend`. They now take `--rig`/`--out`. **Any new tool
takes `--rig`/`--out` or it is not finished.**

> **GEOMETRY CORRECTNESS AND APPEARANCE CORRECTNESS ARE SEPARATE GATES (OWNER LAW #10).** A mesh can
> have zero positional drift, 89 of 89 shape keys, 11 of 11 vertex groups, zero lookup failures —
> **and still be visibly destroyed.** The canonical head is 54,681 of 54,720 faces smooth with
> `has_custom_normals=True`; a mesh built by `from_pydata` is **0 smooth with no custom normals**.
> **A vertex position is not a surface.** Carry shading and UVs with Blender's **DATA TRANSFER**
> modifier — hand-rolling a per-loop UV transfer beside it failed the pixels twice.

---

## 10. PUBLISH — NO BYTES, NO EVIDENCE

```bash
./.trippedd_venv/bin/python tools/publish_evidence.py --src renders/_mouth_proof --set mouth
python tools/publish_visual.py ...        # nothing is overwritten: label.v001.png, v002, ...
```
- `docs/evidence/<set>/index.json` — per frame: filename, repo path, production path, **sha256**,
  run id, pose, camera, resolution, aliases, source asset identity and hash
- `docs/evidence/VISUAL_EVIDENCE_INDEX.json` — append-only history
- `docs/evidence/LATEST_VISUAL_EVIDENCE.json` — what is current, per question
- **PASS requires measurements green AND the actual pixels reviewed green.** VISUAL_FAIL outranks a
  passing physical gate. PENDING is not PASS. UNKNOWN is never PASS.

**Then commit and push, in the same turn (OWNER LAW #13).** A candidate in `renders/` is a candidate
nobody else can see. That is exactly how the working mouth was lost.

---

## 11. THE OWNER'S LAWS, IN ONE PLACE

| # | law |
|---|---|
| 1 | Route around the block. Do not hand it back |
| 2 | Published or it does not exist |
| 3 | Pull the open source first. By hand is the exception |
| 4 | Watch it move. A frame is not motion |
| 5 | What he says is the observation. What the tool says is a reading |
| 6 | Never hold an asset hostage. Push it. **Work on main, merge non-destructively** |
| 7 | Rocket is the cockpit. Build what it can expose |
| 8 | One Blender, held open. Never relaunch to ask a question |
| 9 | No bytes = no evidence. The repo is the evidence bus |
| 10 | Geometry correctness and appearance correctness are separate gates |
| 11 | **His direction is the work order.** A technical discovery is not permission to change the objective |
| 12 | Version every model change, and keep the broken ones |
| 13 | **Nothing exists until it is committed AND PUSHED** |
| 14 | A tool is not a fix until the pixels agree and the number is stated |

**OWNER LAW #11, the receipt:** he said *"run the mouth pipeline / use the open source"* in the
morning. Four remesh experiments happened instead. When `mouth_proof.py` was finally run — the repo's
own gate, **one command** — it returned **7 of 8, beating the previous day on every anatomy check.**
The answer was one command away for eight hours.

**RUN THE EXISTING GATE BEFORE BUILDING ANYTHING.**
