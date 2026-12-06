# TRIPPEDD Production Studios — working memory (read first, every session)

## OWNER LAW #1 — ROUTE AROUND THE BLOCK. DO NOT HAND IT BACK. (2026-09-11, PERMANENT)

Owner, verbatim: *"make it a rule that you always immediately, every time you run into a block or
something like that, you look for tools or open source to circumvent that blockage or that failure.
Instead of just reporting it back to me... you can report it back to me and then say, Hey, I'm about
to get this to fix it and get around that. Because you're always putting up roadblocks and walls to
our work."*

**A blocker is the start of the work, not the end of it.** When something fails:

1. **Try the next route immediately.** Do not stop and write it up. A download that fails one way is
   not "blocked" until several genuinely different approaches have failed.
2. **Go and find a tool.** `pip install` / `npm install` / clone the upstream project. The answer is
   almost always an open-source package that already solves it. Install it and use it.
3. **Only then report** — and report what you are ABOUT to try next, not that you stopped.
4. Never present a first failure as a limitation of the environment. Measure first; the environment
   has been wrong about far more often than it has been right.

Receipts for why this rule exists:
- "Drive is unreachable" — one wrong gdown flag (`--id`, removed in v5). The correct call downloaded
  61.8 MB in under a second, first try.
- "Chromium cannot use this container's egress" — a hardcoded proxy port. The port is per-session.
- "No browser available" — a hardcoded `chromium/` path when the directory is `chromium-1194/`.
Every one of those was reported as an environmental wall. None of them was.

## PULLING FROM GOOGLE DRIVE — THE CALL THAT WORKS
```bash
./.trippedd_venv/bin/python -m gdown "https://drive.google.com/uc?id=<FILE_ID>" -O <out>
./.trippedd_venv/bin/python -m gdown --folder "https://drive.google.com/drive/folders/<ID>" -O <dir>
```
- `--id` was REMOVED in gdown 5+. Passing it prints a usage error that reads like a network failure.
- The file must be shared "Anyone with the link". A 401 says exactly that; it is a sharing setting,
  not a dead end.
- `--cookies-from-browser` / `--cookies FILE` exist for anything needing a session.

## NEVER CONFLATE "NOT DONE" WITH "DONE AND EMPTY"
The most expensive class of bug in this project, hit four separate times:
- Jobs that ran before tool detection finished reported every analyzer NOT_INSTALLED, skipped them
  all, and logged "Pipeline complete". A clip that was never transcribed looked exactly like a clip
  transcribed and found silent.
- The collision report printed "no speech found" for a clip still ANALYZING.
- A stale server survived a restart; the new build hit EADDRINUSE, printed into a log nobody read,
  and kept running. Every request was answered by the OLD code, so a change that had never executed
  looked like it was working — including the persistence change itself.
**Always separate NOT_ATTEMPTED / ATTEMPTED_AND_EMPTY / SUCCEEDED.** An analyzer that never ran
cannot testify that a clip is silent.

## MEASURE, THEN CHANGE. AND CHECK THE THING YOU TEST IS THE THING THAT RUNS.
- `ps` and the server log before believing an API response.
- A/B any tuning change on REAL footage, and re-test the first condition at the end. If it does not
  reproduce, the experiment measured time, not the variable.
- A test that only passes is not evidence. Break the fix and confirm the test fails. Two tests in
  this repo were vacuous until that was done.

## THE ASR STACK (measured on the owner's real footage, do not re-derive)
- **Model: `Systran/faster-distil-whisper-large-v3`**, not small. 57 → 82 words recovered on a shop
  clip, mean logprob −0.52 → −0.34. ~2x CPU on a GPU-less box, worth it.
- **VAD is ADAPTIVE.** No single threshold is right: sensitive (0.35) recovers twice the speech on a
  quiet clip; strict (0.5) is needed where a weak model hallucinates. Transcribe sensitive, detect
  the repetition signature (same line back-to-back), re-run strict only if it trips.
- **The repetition loop was the MODEL, not the threshold.** distil at 0.35 gives 29 clean segments on
  the clip where small gave 19 with `"This up here."` eight times.
- **hotwords MEASURED WORSE** (73 vs 84 words). Plumbing exists, default off.
- Demucs vocal isolation is the best-scoring option and the most expensive. Available, not default.
- Clips with genuinely no speech exist. With VAD off, Whisper invents *"We're going to take a look at
  some of the things that we've been"* on ambient audio. Those clips are identified VISUALLY.

## THE FOOTAGE IS A DAY, AND THE FILENAMES SAY SO
`VID_20260906_104742101` = 2026-09-06 10:47:42.101. The pipeline treated it as an opaque id for its
whole build, which is why repeat trips to the same store collapsed into one event.
- 19 clips, 23.2 min, across **7.7 hours in 6 sessions**.
- Filenames are LOCAL time; container `creation_time` is UTC and written at recording END. Comparing
  them naively flags a 5-hour "disagreement" on every clip. `calibrateClocks()` derives both facts
  from the shoot (measured UTC-5, end-stamp, residual 1s).

## EP01 CANON IS ENFORCED, NOT DOCUMENTED
`docs/creative/EP01-THE-WALK-CANON.md` is the prose; `src/core/canon/episode01.ts` is the enforceable
copy; `canonCompliance.ts` BLOCKS the render and names the violated constraint. It never repairs —
a checker that quietly reorders the cut back into canon is how a locked decision goes missing.
- Locked order: Cold Open · Motel · Shumafied · Shumafied Letdown · **Luck of the Irish** · Cigars ·
  Bag Sequence · Joe · TV · Clothed and Confused · Smoking.
- **Luck of the Irish shots were recorded OUT OF STORY ORDER.** Shots A and C share one camera setup,
  B is the other angle, so the day runs A, C, B and the ad runs A, B, C. Sorting by recording time
  puts the break in the middle and kills the gag.
- Joe: real event, NEVER filmed, 2D reconstruction, never presented as recovered footage.
- Clothed and Confused: REALISTIC survival-documentary look. **NOT 2D. NOT a Blender 3D cartoon.**

## SOURCE IDENTITY IS IMMUTABLE
The Drive file is NEVER renamed. A display name is a label laid over the original filename, and
`SourceCatalog.view()` states `driveFileRenamed: false` so a label can never be mistaken for
something searchable in Drive. `HUMAN_CONFIRMED` beats every machine guess and no autonomous pass may
overwrite it — that is what makes the owner only have to say a thing once.
```bash
npx tsx scripts/confirm_clips.ts "104742101 = cigar store" "110016345 = walk" "160715990 != joe"
```

## EVIDENCE PERSISTS
Analysis is ~40 minutes of CPU and it IS evidence. `.trippedd_tools/queue.json` is written on every
change (temp file + rename, because a half-written evidence file loads as a clip that looks analysed
and is not) and restored on boot. A job caught mid-flight goes back to QUEUED and says why.

## TOOLING BANKED
- `scripts/evidence_report.ts` — what the footage actually contains, per clip, with SILENT vs LOOP flags
- `scripts/physical_timeline.ts` — the day in recording order, split into sessions by real gaps
- `scripts/collision_report.ts` — which real clips point at the same EP01 segment
- `scripts/confirm_clips.ts` — the owner's shorthand → permanent HUMAN_CONFIRMED mappings
- `scripts/inspect_model.cjs` — what a supplied 3D model IS, measured from the bytes
- `scripts/render_model.cjs` — six rendered views, because every number can be perfect on a model
  that is lying on its back
- `scripts/diagnose_asr.py`, `scripts/ab_vad.py`, `scripts/ab_asr.py` — measure before tuning

## OWNER LAW #2 — PUBLISHED OR IT DOES NOT EXIST. (2026-09-12, PERMANENT)

**If the pixels are not published and retrievable, the evidence does not exist for the
production system.** A frame described in chat is not evidence. A frame in `renders/` is not
evidence — that directory is gitignored, so it is visible to exactly one process on one
container while every other agent and every CI runner sees an empty repository. That is the
same failure as a worker reporting `MARS_CANDIDATES: NONE` while the asset sits on a disk
somewhere.

**The contract, for every render, contact sheet, reference, QC frame, viewport capture,
generated-media output, editorial frame and delivery preview:**

1. The original stays at its real production path. It is never the only copy.
2. A real copy — **actual pixels**, never a screenshot, thumbnail, substitute or description —
   is published into `docs/evidence/<set>/` under its exact production filename.
3. The manifest (`docs/evidence/<set>/index.json`) records, per frame: filename, repo path,
   production path, **sha256**, run id, pose, camera, resolution, aliases, and the source
   asset's own identity and hash.
4. `docs/evidence/` is explicitly un-ignored in `.gitignore`. Keep it that way.
5. A worker that renders outside the repo **publishes before declaring the render available.**
6. "The image is ready" without a retrievable image is `NOT_ATTEMPTED` / `BLOCKED`. Never PASS.
7. No agent is ever made to hunt through temp directories for production evidence.

```bash
# publish (after any render)
./.trippedd_venv/bin/python tools/publish_evidence.py --src renders/_mouth_proof --set mouth
# retrieve (any agent, any model)
docs/evidence/mouth/index.json        # manifest: paths, sha256, QC verdicts
docs/evidence/mouth/README.md         # renders on GitHub: frames + measurements + gate
docs/evidence/mouth/03_WIDE_mouth.png # the pixels themselves
# whole chain, fail-closed, ends in published evidence
bash tools/character/run_mouth_pipeline.sh
```

### TWO GATES. THE PHYSICAL ONE ALONE IS NOT A PASS.
`PASS` requires measurements green **AND** the actual pixels reviewed green.
- **VISUAL_FAIL outranks a passing physical gate.** PENDING is not PASS.
- Receipt: teeth 13.5% / tongue 21.8% / cavity 13.7%, every physical check green, on a frame
  whose crowns still read as separate pegs and whose cavity still showed a hard rim. **A metric
  that cannot express the failure is not evidence that the failure is absent** — the same
  lesson as a severed rig scoring a perfect deformation result because no piece can deform.
- The verdict is recorded against *those* pixels: `--visual PASS|FAIL|PENDING`, with reviewer
  and notes, in `index.json` under `qc.visual`.

## ANATOMY IS SIZED FROM A MEASURED ANCHOR, NEVER A BOUNDING-BOX FRACTION
`MW = 0.1930` is Mars's **measured** inter-commissure width. An adult mouth is ~50 mm across,
so **1 mm = MW/50**, and every piece of oral anatomy is stated in millimetres through it.
- Maxillary central incisor 8.6 × 10.5 mm = **0.172 × 0.210 MW**. The parametric arch it
  replaced gave it 0.056 × 0.120 — a third of the width, which is why they looked like pegs.
- 14 teeth per arch, laid out by **cumulative width** so neighbours meet at a contact point.
  Even angular spacing is what left visible air between every crown.
- Tongue ~45 mm wide × ~18 mm thick = 0.94 × 0.42 MW. Cavity is enlarged **first** so the
  anatomy fits inside it rather than clipping through it.

## A METRIC THAT COUNTS OCCLUSION CANNOT TELL A BLINK FROM AN EYE BEING PULLED OPEN
The blink gate fired rays at the eyeball and counted how many stopped reaching it. For a whole
arc it reported **blink_R 84% ("working") and blink_L 0% ("reported, not claimed")**. Both were
wrong, and the good one was the one being carried as broken:

    blink_L  lid travel toward closure  +0.0199   occlusion   0%
    blink_R  lid travel toward closure  -0.0149   occlusion  84%

`blink_R` was **peeling the right eye open**, and the skin it bunched over the pupil satisfied
"a ray stopped reaching the eyeball" perfectly. Any skin in the path does. **The verdict is now
DIRECTIONAL** — lid travel projected onto the upper→lower axis, as a fraction of that eye's own
measured opening — and occlusion is still reported but is never the verdict.
- Measured at the **LID MARGIN**, not the whole band: skin high on the lid travels less than the
  free edge does, which is anatomy, not weakness. Band-averaging read 0.79 openings (WEAK) for a
  lid whose margin crosses at 1.05.
- After the fix: **blink_L +1.05, blink_R +1.07 openings.** Symmetric, both real.
Same family as the severed rig scoring a perfect deformation result, and the teeth passing every
physical check while reading as separate pegs. **Ask whether the metric can express the failure.**

## THE TWO EYE CONTOURS ARE WOUND OPPOSITE, SO A CROSS PRODUCT FLIPS BETWEEN THEM
That is the cause of the above. `ex = (up[-1] - up[0])` is the direction MediaPipe happened to
walk that contour, and it is **(+0.954, −0.288, +0.085) on the left and (−0.997, −0.051, −0.063)
on the right**. Every axis built from it inverts between eyes, so `-ez * opening` closed one lid
and opened the other. **Pin an axis sign to anatomy, never to traversal order:** ez now points
from the lower lid to the upper lid on both eyes, whatever the winding.

## A MIRRORED FIT MUST RENAME THE SHAPES, NOT JUST SOLVE THE TRANSFORM
ICT-FaceKit's left/right convention is mirrored relative to ours — measured, by fitting both
pairings and keeping the better. The landmark swap made the GEOMETRY correct and left every
`_L`/`_R` **label on the wrong side of his face**: `facs_eyeBlink_L` landed 0.4 lid openings from
Mars's RIGHT lid and 10.0 from his left. All 26 lateralised shapes were affected, and every
fit statistic looked healthy throughout. Shapes are now exported under **the side they land on**.
Caught only because the blink comparison measured each candidate against a named eye.

## A LANDMARK NAME IS NOT A LANDMARK
Multi-PIE walks the jaw contour from the ear (0) round the chin (8) to the other ear (16), so
"the jaw landmark" is seventeen different heights. Pairing Mars's MediaPipe jaw point with index
0/16 put **23% of head height into one residual** and dragged the whole similarity transform.
Do not pick by eye and do not loosen the gate — **express both as a fraction of their own
chin→ear-line rise and read the answer off**: Mars 0.33, ICT 0/16 = 1.00, ICT 4/12 = 0.27.
`facs_donor.py` derives the index that way, so it self-corrects for any future head.
**8.63% mean / 23.38% worst → 2.98% / 6.42%.**

## ONE THRESHOLD, IN THE TARGET'S UNITS
"Did this vertex move?" was asked with a raw epsilon of 1e-4 against a donor whose head is ~25
units tall — four parts per million, i.e. registration noise. It made `PupilDilate_R` look like it
moved skin (0.024% of head height) when all it moves is the eyeball (2.18%), and two tests then
contradicted each other about the same shape. **MOVE_EPS = 0.05% of head height, everywhere.**

## AN UNTRANSFERABLE SHAPE IS OMITTED, NOT BANKED AS ZEROS
A zero-filled entry under a real name is indistinguishable from a transfer that broke. The rig
reads "moved nothing" as fatal — correctly — so a banked zero turns a *recorded exclusion* into a
build failure two tools downstream. The array carries only what transferred; the rest is named
separately with its reason. Same rule as NOT_ATTEMPTED vs ATTEMPTED_AND_EMPTY.

## A GATE WITH ZERO CHECKS REPORTS "0/0 PASS"
`passed == len(checks)` is true when both are zero. Adding a second pose set to `mouth_proof.py`
whose names no gate matched would have printed a clean verified sheet having asserted nothing.
It now **exits** if a set runs no checks. Also: a pose naming a control the rig does not have
renders exactly like REST, so the pose list is validated against the live shape keys first.

## BLENDER -b SWALLOWS THE ARGUMENT TO sys.exit()
A fail-closed refusal exited 1 with **nothing printed at all** and read exactly like a crash —
half an hour went into looking for a segfault that was my own guard firing. `die()` prints the
reason to stdout and flushes before exiting. A guard whose message nobody can see is the
"printed into a log nobody read" failure with extra steps.

## FACS: NAMED SHAPES FOR THE FACE, HIS OWN MEASURED CONTOURS FOR THE EYE APERTURE
Two open-source donors, and neither half is sufficient alone:
- **GNM** (Apache-2.0) has the ANATOMY — 20 muscle territories as per-vertex weights — but its
  383 expression deltas are unnamed PCA components. You cannot ask a PCA component for a smile.
- **ICT-FaceKit** (MIT, `vendor/ict/ict_facs.npz`, 4.6 MB) has the NAMES — 57 FACS/ARKit shapes of
  real light-stage geometry. 55 transferred; `PupilDilate_L/R` recorded as not transferable
  through skin (they move only the eyeball, which is the GNM eye donor's business).
- **The eye aperture is the one place the falloff controls win, and it is measured, not preferred:**
  the correspondence is mean 0.017 / p95 0.032 while the lid opening is 0.025, so the donor is
  coarser than the feature. `facs_eyeBlink` travels 0.08–0.09 openings; Mars's own contour blink
  travels 1.05–1.07. Both are kept and both numbers are recorded.

## OWNER LAW #3 — PULL THE OPEN SOURCE FIRST. BY HAND IS THE EXCEPTION. (2026-09-12, PERMANENT)

Owner, verbatim: *"You keep trying to do it by hand in between. Like, you keep breaking the rules in
between... Make a rule about pulling in open source to help unless I actually ask you to do stuff by
hand or in detail, like surgery."*

**Before writing geometry, rigging, simulation or fitting code: find the project that already does
it and install it.** Hand-rolling is permitted only when the owner asks for it explicitly, or when a
real search has found nothing that fits and that search is reported.

The receipts, all from one session:
- Five turns hand-tuning globe diameter / seat depth / aperture width against a sphere I dropped
  into a prism I cut myself. The knobs are not independent, so every fix broke the last one.
- The actual cause was a **similarity transform**: 7 degrees of freedom for a whole head, off by
  **5.9 mm mean / 15.7 mm worst**. One `pip install` (scipy TPS + trimesh/pycpd/libigl) and a
  non-rigid warp took eye placement error from **4.7 mm to 0.4 mm**, in one pass, for every part.
- Rigify ships a complete eyelid rig. It is in the Blender that is already installed.
- ICT-FaceKit ships eyeball + socket + **eye_occlusion** + lacrimal + **eyelashes** as matched parts.
  I built a sphere instead and then fought see-through lids for hours.

**THE STACK THAT IS ALREADY HERE — USE IT BEFORE WRITING ANYTHING NEW:**
`vendor/ict/` ICT-FaceKit (MIT: FACS, eye assembly, lashes, teeth) · Rigify (in Blender: face, lid,
jaw, tongue rigs) · `vendor/opensource/mpfb2/` MakeHuman · trimesh · rtree · pycpd · libigl · scipy
TPS · MediaPipe · `assets/donor/warp/` the non-rigid fit.

## OWNER LAW #4 — WATCH IT MOVE. A FRAME IS NOT MOTION. (2026-09-12, PERMANENT)

Owner, verbatim: *"you don't even try and use all the tools to actually watch things as they play it
visually. Like, you don't even try and watch actual videos play like a video. You just be trying to
look at frames, and then you lie about what's rendering in the frame."*

- **Anything that MOVES is judged as a SEQUENCE.** A blink, a flare, a talk pass, hair — render the
  motion and step every frame. A single still cannot show whether a lid travels or an outline sits
  still, which is exactly the bug that survived six turns.
- **Never describe a render in words that flatter it.** "Largely gone", "much better", "looks right"
  are banned when a pixel count or the owner's own eyes say otherwise. State the number and show the
  image. He caught me doing this and he was right.
- **When the metric and the picture disagree, the picture wins and the METRIC IS THE BUG.** Receipts:
  occlusion counted a lid peeling an eye OPEN as 84% closed; a 25-ray vertical line scored 0/25 while
  a pale sheet sat beside it; the cut rim satisfied "nothing reaches the globe" without the eye being
  shut. Every one of those passed while the render was visibly wrong.

## OWNER LAW #6 — NEVER HOLD AN ASSET HOSTAGE. PUSH IT. (2026-09-12, PERMANENT)

Owner, verbatim: *"never ever create a blockage or stoppage by holding a geo model or anything or a
scene or a file hostage always push them to the drives we have available... we should never hold
production by holding anything hostage from the other agents... every file image model anything ever
made should be pushed to the repo or the drive or somewhere where everyone every other agent and
every other person that's working on this can see the files and don't have to beg and plead for
them."*

He had to say this twice. The receipt for why:

`assets/source_models/*.glb` was in `.gitignore` under the reasoning "supplied source models are
pulled from Drive by provenance, not committed as blobs". **`MARS_LOD2.glb` is 2 MB.** Every other
agent and every CI runner checked out an empty directory, could not render the real mesh, and spent
days writing preflight gates and PR comments asking for a file that was sitting on one container's
disk the whole time. One of them wrote *"the only thing I still cannot honestly retrieve from GitHub
is the actual hostage GLB binary itself."* That stoppage was ours, and it was a one-line ignore rule.

**THE RULE:**
1. **Every model, scene, rig, texture, render, plate and capture goes to the repo.** GitHub's hard
   limit is 100 MB per file; under that, commit it. `MARS_source.glb` is 61.8 MB and is committed.
2. **Over 100 MB, it goes to Drive and the manifest records the file id**, so the retrieval is one
   documented command and never a request to a human.
3. **"Pulled by provenance" is not a reason to withhold bytes.** Provenance is a record *about* a
   file; it is not a substitute for the file. Ship both.
4. **An ignore rule that hides production input is a production outage.** Treat it as one.
5. This is OWNER LAW #2 (published or it does not exist) applied to inputs as well as outputs. A
   source asset no other agent can read is exactly as absent as an unpublished render.

**AND: WORK ON MAIN. MERGE NON-DESTRUCTIVELY.** Owner: *"this should all be going on the main branch
everything should be made mergeable and a non-destructive way."* Do not leave the real work parked on
a branch behind a PR nobody can merge while other agents rebuild it from scratch. Merge main in,
resolve conflicts by KEEPING BOTH GOOD IDEAS rather than picking a side, and push.

## THE WHOLE EYE SAGA, CLOSED: THE BLINK WAS SQUEEZING HIS CHEEK (2026-09-12)

The owner drew his own eyelid, brow and nostril lines on an orthographic plate of
his face. Reading them back refused, because every stroke sat ~200 px from where
the pipeline said that feature was. **The refusal was right to fire and wrong
about who to blame.** MediaPipe's FaceLandmarker, run directly on the clean plate:

    its eyebrow  ring lands on HIS EYES
    its eyelid   rings land on HIS CHEEKS
    its nose_alar ring lands on HIS UPPER LIP

`canonical_fit.json` was BUILT from those landmarks, so it is not independent
corroboration — it is the same error twice, and it reported a **0.0000 mm
residual while being wrong by up to 38.9 mm**. A perfect thin-plate warp onto
anchors that sit on the wrong features is a perfect fit to the wrong question.

**Then the consequence, measured on the shipped shape keys.** Every blink key
moves tissue that sits **5.8–8.1 mm from the canonical "lid"** and
**33–68 mm from the lid line he drew**. The blinks were never weak, never
asymmetric, never a falloff problem. They were faithfully deforming his CHEEK.
Every hour spent on lid thickness, globe clearance, meet-lines, occlusion rays
and falloff curves was spent on geometry that is not his eyelid.

- His lid aperture, from his own lines: **L 7.08 mm / R 8.24 mm.** The pipeline
  was built on **3.90 / 3.78** — the gap between two contours on his cheek.
- `facs_eyeBlink_R` lands nearest the canonical **L** lid (7.3 mm) — the sides are
  swapped on top of everything else. Moot until it is rebuilt on his lines.

**RULE: A FIT CAN ONLY BE CHECKED AGAINST SOMETHING OUTSIDE ITSELF.**
`validate_face_authority.py` used to interrogate the fit for internal consistency
(do the index sets overlap, is the opening plausible, is the lid far enough from
the brow) and passed it happily while it was 39 mm wrong. It now compares the fit
to the owner's drawn lines by symmetric Hausdorff and FAILS at 55 mm. Proven both
directions: identical input PASSes, real input FAILs. NOT_ATTEMPTED is reported as
itself when he has not marked a plate.

## THE FACE PIPELINE WAS RENDERING THE GAME LOD (2026-09-12)

Owner: *"a bunch of really big, ugly triangles. Like, this is a PS one game."*
He was right, and I had previously called the same blocky patches "texture
artifacts" — they are GEOMETRY.

    MARS_source.glb   1,940,858 tris   median face edge 0.48 mm
    MARS_FACE.glb        55,920 tris   median face edge 2.02 mm, p95 11.66 mm

**4.38% of the source's face triangles**, with single triangles wider than his
eye opening. `tools/models/measure_mesh_quality.py` renders both from the same
camera with specular forced off, so the comparison is of geometry and not of two
shading setups.

**THE FIX IS NOT TO RE-RIG AT HIGH RESOLUTION** — it is Blender's own
SURFACE_DEFORM: the low-res cage keeps the armature, shape keys and every banked
measurement; the full-resolution mesh is bound to it and renders. Four things
block that bind and the modifier only names the next one after the last is fixed:

1. *"Target has edges with more than two polygons"* — 12 non-manifold edges. SPLIT
   them (duplicates verts in place, moves nothing).
2. *"Target contains concave polygons"* — TRIANGULATE. **Order matters:** splitting
   first and triangulating second leaves 3 NEW non-manifold edges, because cutting
   an n-gon can hand two triangles to an edge that already had two faces.
   Triangulate FIRST.
3. *"Target contains invalid polygons"* — and the mesh has no zero-area faces, no
   repeated verts, no zero normals and no loose geometry. Found by ELIMINATION,
   not by reading: **the target's ARMATURE modifier blocks the bind.** Disable the
   target's modifiers, bind, put them back. A bind is taken at rest anyway.
4. `surfacedeform_bind` only FLAGS the bind; `is_bound` stays False until the
   modifier next evaluates. Checking it straight after the operator reads False on
   a bind that is about to succeed, which looks exactly like a refusal.

All of it is done on a COPY, so `MARS_MESH` stays byte-identical and nothing
already measured against it is invalidated. Gates: REST drift max 0.0013 mm, and
the render mesh must actually travel when a real control is driven.

## OWNER LAW #5 — WHAT HE SAYS IS THE OBSERVATION. WHAT THE TOOL SAYS IS A READING. (2026-09-12)

Owner, verbatim: *"You keep saying the blink closed one eye and not the other. I never said that...
What I said the difference between the eyes was is one of them was too low and not on the texture
correctly. You're really not listening to what I'm saying."*

He was right. "Closes one eye and not the other" was **my ray metric's claim**, and I repeated it
back at him for turns while he was describing something else entirely — placement against the
texture. **Never restate an instrument's story as if it were the owner's report.** When he describes
a defect, that description is the specification; the tool's job is to find it, not to argue with it.
And his diagnoses have been right: *"the eyelids are probably not thick enough to cover the eyeball"*
(a zero-thickness shell — correct), *"you're not moving the actual eyelid line"* (correct, and it was
the whole defect).

## COLLISION IS MEASURED NOW, AND THE METRIC WAS WRONG TWICE FIRST (2026-09-13)

Owner: *"so hair can't, like, face through the face ... so the tongue can't face through the
cheeks ... unless we start asking for that"* — glitchy/exaggerated stays available as
`STYLE_OVERRIDE`, which requires a written reason and stays visible in the receipt.

`contact_gate.py` already knew how to JUDGE a contact receipt. **Nothing produced one.**
Two stages now do:
- `tools/character/export_contact_geometry.py` — Blender-side, evaluates the depsgraph per
  frame (armature + shape keys + boolean + cloth cache) and writes world-space verts/tris
  per named part to a `.npz`. No collision maths: Blender ships numpy 1.24/py3.11 and the
  collision stack lives in the venv on numpy 2.x. The `.npz` is **published evidence** — any
  agent re-runs stage 2 with no Blender and no re-bake.
- `tools/character/penetration_measure.py` — libigl generalized winding number + FCL/trimesh.
  Penetration = a vertex of A inside the SOLID of B, depth to B's nearest surface, in his mm.

**THREE DEFINITIONS OF "INSIDE", AND ONLY THE THIRD IS THE QUESTION BEING ASKED:**
1. *Whole closed head solid.* Tongue at REST read **9.73 mm, 113/146 violating** — because
   `MARS_MESH` evaluates to a CLOSED shell whose only boolean is the mouth APERTURE; no
   cavity is subtracted. A correct tongue and a tongue out through the cheek read the same.
   `MARS_CAVITY` **is** the air pocket (146/146 tongue verts inside it, 16.44 mm deep).
   `--carve MARS_MESH=MARS_CAVITY` → **0.0000 mm**. The difference is taken with WINDING
   NUMBERS, not a mesh boolean: a point is in B\C iff inside B and outside every C.
2. *Face sub-surface with a pseudonormal sign.* **145.38 mm, and collision ON scored WORSE
   than OFF.** That surface is open (348 boundary edges), so hair hanging down his BACK had
   its nearest feature on the boundary. **ON worse than OFF is the giveaway that the number
   is about the metric.**
3. *Inside the CLOSED solid AND the nearest surface feature is a SKIN triangle.* igl returns
   the closest face index with the distance, so classification is free, and hair-against-
   static-cap is counted separately as `insideButNearestFeatureOffSubset`. **This one works.**

**PROVEN BOTH DIRECTIONS.** Tongue displaced laterally: 0 mm → PASS, **4 mm → PASS**
(real anatomical slack, the cavity is wider than the tongue), 10 mm → **FAIL, exit 45**.
The 4 mm row is the important one — a gate that fired there could not tell slack from a breach.
Teeth upper 0.5470 mm / 2 verts is a real, small FAIL and is recorded, not rounded away.

### AN OVERLAY PROJECTED ON WORLD AXES IS A LIE THAT LOOKS LIKE EVIDENCE
The first published proof sheet drew its markers with world x/z. His head rests ~32.6°
pitched back and the FRONT camera's right vector measures **(-0.995, 0.055, -0.081)** —
very nearly MINUS world x. Every marker was mirrored left-for-right and sheared vertically,
and it produced a completely plausible picture in which markers appeared to float in space
beside his head. Those "flying hair verts" did not exist. **Rebuild the exact (right, up,
forward) the renderer built its cameras from — `face_plate.head_frame` — never world axes.**

## THE HAIR WAS SAGGING, NOT SWINGING. INTERNAL SPRINGS. (2026-09-13)
Owner, on the rendered sequence: *"it doesn't look like the hair moves or has physics at all."*
Correct, and the gate had already refused it: **drift 56.78 mm vs SWAY 4.20 mm.** 93% of the
"secondary motion" was cloth stretching under its own weight.
- **Raising tension stiffness does not fix it** — that stiffens the SHEET. A dread is a solid
  form, and Blender's cloth ships the thing that models one: `use_internal_springs`, run
  through the volume between opposing faces of a lock.
- stretch 2000 **without** internal springs: drift **87.52 mm**, sway 11.35 → REFUSED.
  With them: drift **1.14 mm**, sway **5.96 mm**. 77x, and sway beats creep 5-to-1 for the
  first time.
- **Face penetration fell with it, 15.15 → 7.25 mm, with no change to the collider.** A lock
  that holds its own form does not collapse inward through his cheek. Measured, not predicted.
- A hypothesis of mine that was WRONG and is worth keeping: cutting the collider back from the
  hair ROOTS removed **0 of 11,311 faces**, because the root→tip gradient was seeded from the
  CROWN — its roots sit on top of his head, nowhere near skin. The shove is where the cap
  **rests on** the scalp (~0 mm from skin), so any collider thickness is an impulse on frame 1.
  That is why 3.5 mm scored 79.78 mm where 2.0 mm scored 21.88.
- **A STILL IS NOT A SEQUENCE.** I sent him one frame twice. Every hair result now ships as a
  GIF (`docs/evidence/hair_motion/hair_{FRONT,SIDE}_motion.gif`).

## EVERY "FRONT" CAMERA WAS BEHIND HIS HEAD (2026-09-13)

Owner, on a blink ladder that showed nothing but dreadlocks: *"that was from behind, not from
in front, dumb camera placement."* He was right, and it was in FOUR tools at once —
`hair_motion.py`, `perform_take.py`, `blink_proof.py`, `render_penetration_proof.py`.

`face_plate.head_frame` documents its own convention on line 39: **"fwd = out of the face"**,
and `Plate.__init__` puts its camera at `centre + fwd * CAM_DIST`. Those are the plates the
owner DREW ON, so that convention is proven correct. Every camera I wrote used `-fwd`.

**Derived from a feature he marked, never from a world axis:**

    dot(direction to nostril_L, fwd) = +0.68
    dot(direction to nostril_R, fwd) = +0.93

So `fwd` points at his face and `-fwd` points out the back of his skull. The hair GIFs sent
earlier in the session are the BACK OF HIS HEAD. The penetration numbers are unaffected —
they are geometric — but every pixel shown was the wrong side.

`head_frame` itself resolves the sign with `if np.dot(fwd, [0, -1, 0]) < 0: fwd = -fwd`, which
is a WORLD-AXIS GUESS sitting underneath the whole pipeline. It happens to be right. The
lesson is the same one as the eye contours winding opposite: **pin an axis to anatomy, and if
you must sanity-check a camera, check it against something he drew.**

## THE BLINK, REBUILT ON HIS OWN LINES (2026-09-13)

The shipped `blink_L`/`blink_R` are not weak or asymmetric. Measured against the lines he drew
they travel **0.00** of the gap they must close and land **68.5 / 65.8 mm** from his eyelid —
his cheek. They are now kept deliberately as REGRESSION FIXTURES; a rebuild that cannot tell
itself apart from them is not a rebuild.

`tools/character/build_linework_blink.py` builds `blink_own_L/R` from
`docs/evidence/linework/linework_3d.json` alone — no MediaPipe, no `canonical_fit.json`.

    blink_own_L  closure +1.01  lands 4.6 mm from his lid  gap 6.92 -> 1.38 mm  PASS
    blink_own_R  closure +1.05  lands 4.5 mm from his lid  gap 6.09 -> 0.99 mm  PASS

Four of my own errors on the way, all caught by measurement and all worth keeping:
1. **Displacement used the vertex's own distance to the lid line**, not the line's travel:
   18.93 mm of travel on a 7.73 mm aperture — two and a half closures.
2. **Projecting onto a single closure axis** threw away the part that actually closes: raising
   overshoot 1.30 → 1.55 pushed travel 1.05 → 1.25 apertures while the LEFT residual gap got
   WORSE, 3.37 → 4.13 mm. A lid sliding PAST the lower margin. His lid line is a curve; one
   axis cannot carry it. `ez` is kept only as the anatomical SIGN CHECK that catches a lid
   being peeled open.
3. **Two beats drove the same key** in `perform_take`, so the later beat's zero wiped the
   earlier beat's peak: BLINK moved 0 verts while BLINK AGAIN — the same two keys — moved 191.
   Identical controls disagreeing inside one take is always a clobber.
4. **Mismatched denominators.** Margin travel divided by the line-to-line aperture scored a lid
   that had closed its gap to 0.99 mm as 0.73 — a FAIL on a closure that happened. The gate
   reads the CLOSURE fraction (travel / the gap those margin verts must close); the gap gate
   itself is unchanged.

## THE EYEBALLS EXISTED AND THEY WERE ON HIS CHEEKS (2026-09-13)

Owner: *"we DID make the eye/eyeball/optic geometry earlier."* Correct — `assets/donor/
gnm_eyes/eye_{L,R}.npz`, 1,926 verts each. **They sat 82 mm from the lid lines he drew**
(55 mm at the nearest vertex), placed through the same MediaPipe fit that put his "eyelids"
on his cheeks. A clearance test against them would have measured a lid against an eyeball
eight centimetres away and reported a beautifully clean result.

`tools/character/place_eyeballs_on_linework.py` re-seats them RIGIDLY — the globe geometry,
radius and axes are untouched; only where it sat was wrong. Centre 82.39 → 6.31 mm (L) and
81.82 → 13.34 mm (R) from his own aperture.

- **The radius is FITTED, not centroid-plus-max-distance.** The assembly carries a corneal
  bulge, so its farthest vertex is not its radius: 15.74 mm by that method against **9.57 mm**
  from a least-squares sphere fit, with the "centre" 3.90 mm off. That error sent the depth
  solve to its 12 mm limit still reporting the lid 1.63 mm inside the globe.
- **Clearance is measured against the SURFACE, direction by direction**, not against the
  fitted sphere (residual p95 ~4 mm — it is not a ball).
- **The two instruments must use the same method or they will contradict each other about one
  rest pose.** `blink_proof` measured with centroid+max and reported the lid 7.57 mm INSIDE a
  globe the placement solve had just put 0.50 mm CLEAR. The giveaway: the OLD blink key, which
  travels 0.00 and moves nothing, reported the same penetration — **a shape that does not move
  cannot cause a collision**, so the collision was already in the neutral pose.
- The dead key now reads **+0.50 mm at every one of the five states**, which is what makes it a
  working fixture for the clearance metric as well as for the blink.

## THE AUTHORITY WAS ON HIS FOREHEAD. THE PAINTED EYE IS THE TRUTH. (2026-09-13)

Owner: *"the blink is happening on the eyebrows and not on the eyes and eyelids."*
He was right, and it inverts what the two sections above this one concluded.

**`docs/evidence/blink_own/ARBITER_linework_vs_painted.png` settles it in one frame.**
Both candidates rendered on his face at once:

- the "eyelid" lines in `linework_3d.json` land on his **FOREHEAD and BROW RIDGE**
- the **PAINTED sclera**, mapped back through his own UVs, lands exactly on his eyes

They are **85 mm apart**, and they are in the same space — the painted centre sits
**0.51 mm** off the mesh surface, the drawn lines 3–5 mm. So this was never a units or
transform mismatch. One ruler was simply on the wrong feature, and every blink number
this session ("3.8 mm from his eyelid") was measured against it.

**THE REVERSAL:** re-measured against the PAINTED eyes, the shipped `blink_L`/`blink_R`
land **2.5–3.4 mm** from his lid, not 68 mm. They were on his eyes all along. The
"blinks deform his cheek" conclusion — and the whole eye saga built on it — rests on a
corrupted authority. *(They are still not usable: rendered, they shatter the eye region
into spikes. But the reason is not the one that was banked.)*

### THE PAINTED OUTLINE IS TRACED AT SOURCE RESOLUTION, NOT FITTED
`tools/character/painted_eye_contour.py`. Three things made the earlier pass inaccurate:
1. **It read the game LOD.** `measure_painted_eyes.py` runs on `MARS_LOD2.glb` and found
   **21 and 15 faces** per eye — enough for a centroid, so the lid had to be SYNTHESISED
   as an ellipse. The source carries 1,940,858 triangles: **2,050 painted vertices**.
2. **A face-majority test throws the rim away.** "Is more than half this face painted"
   discards exactly the boundary faces that ARE the lid margin. Sample per VERTEX.
3. **The outline is walked, not fitted** — the extreme vertex in each of 48 bins along
   the measured fissure axis, so the canthi and his two different eye sizes survive.
Verified in `docs/evidence/blink_own/PAINTED_FLAT_EYES.png`, flat-lit with specular
unlinked so the TEXTURE is what you see.

## THE LID CANNOT BE BUILT OUT OF THREE VERTICES (2026-09-13)

Measured on the animated cage against the painted outline:

    eye L  verts within 2mm:2  3mm:3  5mm:19  8mm:68     painted aperture 6.03 mm
    eye R  verts within 2mm:2  3mm:7  5mm:20  8mm:34     painted aperture 4.63 mm

**Three vertices cannot form an eyelid and no falloff tuning changes that.** This is
the same defect as "a bunch of really big, ugly triangles": the cage is 23,830 verts
where the source is 1,114,516.

**SURFACE_DEFORM DOES NOT FIX IT.** Binding the full-resolution mesh to the cage buys
shading and silhouette; a high-res mesh driven by a 3-vertex lid still has a 3-vertex
lid. The cage needs geometry where the lid is.

`tools/character/densify_eye_region.py` subdivides ONLY faces within 14 mm of the
painted lid lines: **23,830 → 27,739 verts**, within 3 mm of the lid **L 3 → 93,
R 7 → 128**, and the gates that make it safe:
- every ORIGINAL vertex's rest drift is **0.000000 mm** (Blender keeps originals at the
  front of the array; new verts are inserted between them, `smooth=0`)
- all **89 shape key layers** ride through the bmesh subdivision, interpolated
- **the vertex COUNT changed, so everything indexed by vertex id is STALE** and the
  report names it rather than letting it break two tools later:
  `docs/evidence/hair/_valley_CAGE.npy` → `_hairzones.npy` → every hair tool.
  Regenerate in that order: `valley_discriminator.py` then `hair_zones.py`.

## THE SKIN FILLING HIS MOUTH WAS 36 FACES SPANNING THE CREASE (2026-09-13)

Owner: *"it looks like a gooey skin-textured paste of the blue skin and gums and teeth,
but, like, stretched inside of the mouth cavity"* and *"the literal mouth was perfect
yesterday."* Both true. Three separate defects, all measured, `tools/character/split_lip_seam.py`.

**1. THE ORAL ANATOMY WAS SWITCHED OFF.** `MARS_MOUTH_SOCK`, `MARS_TEETH_UPPER`,
`MARS_TEETH_LOWER` and `MARS_TONGUE` all carried `hide_render = True` in the canonical rig.
**AND `scene.ray_cast` IGNORES `hide_render` ENTIRELY** — so the aperture survey reported
`sock 9.9% / teeth 2.2%` of a frame containing zero pixels of either. The control that
settles it: a false-colour render with the skin hidden comes back **100% background**.
Clear it with ChatGPT's `audit_mars_oral_render_visibility.py`, never by hand.

**2. `rig_face.py` CRASHED BEFORE IT SAVED AND IT LOOKED LIKE A CLEAN RUN.**
`blink_closure()`'s early guard returned THREE values where its other return gives five.
Blender `-b` **exits 0 after a script exception**, so the tool printed its whole healthy
report — every shape key, every FACS travel figure, the blink comparison — and wrote
nothing. The face rig could not be rebuilt at all. One line. *Check for a SAVE line, never
an exit code.*

**3. THERE WAS NOTHING TO SPLIT.** Splitting the lip seam opened the CORNERS and left the
centre welded, at 44 crossing edges and again at 98:

    edges crossing the crease in the lip zone                44
    FACES STRADDLING the crease                              36
      their area              median 13.0 mm2   max 52.7 mm2
      their longest edge      median  8.7 mm    max 22.5 mm
    whole-head median face area                            0.59 mm2
    widest stretch of his mouth with NO crossing edge        7.9 mm

A single face **22x the median area** spans from his upper lip to his lower lip, so across
7.9 mm of his mouth there is no edge for `split_edges` to act on. **That face is the blue
skin filling the centre of his open mouth.** So the faces are CUT first with Blender's own
`bisect_plane`, then the seam is split: seam 82 edges spanning 36.8 of his 50.0 mm mouth,
aperture 0.00 -> 44.36 mm mean, teeth 5 -> 72 of 240, **oral anatomy 7.58% -> 15.24% of
frame and his tongue 0.09% -> 2.77%, with REST identical to the pixel.**

### FOUR ERRORS OF MINE ON THE WAY, ALL CAUGHT BY MEASUREMENT
1. **A SPLIT PAIR CANNOT BE TOLD APART BY ITS POSITION.** The two halves sit on top of one
   another, so "is this vertex above the crease" answers the same for both, they get the
   same weights and travel together — **seam gap 0.00 mm at every pose.** Classify by which
   FACES a vertex belongs to: 0.00 -> 21.64 mm. Same family as the eye contours.
2. **A VERTEX LYING EXACTLY ON THE CUT IS ON NEITHER SIDE.** Without that epsilon every
   freshly bisected face read as still straddling and the count went **103 -> 117** on a
   pass that had cut every one correctly. The cut was working; the detector was not.
3. **AFTER A BISECT THERE ARE NO CROSSING EDGES LEFT.** The crease becomes a chain of
   vertices sitting ON it. What must be split is that chain — edges whose two FACES lie on
   opposite sides — and classifying the FACE by its centroid is what makes it epsilon-free,
   because a centroid is never on the crease.
4. **A SECOND CUT PASS MEASURED WORSE: 36 -> 23 -> 28.** One pass.

### DERIVING THE SEAM FROM THE MESH'S OWN CREASE WANDERS — THE MEASURED CONTOUR WINS
94 straddling faces against the contour's 36, and the split built on it recovered LESS of
his mouth (3.92% vs 5.02%). The crease derivation is kept ONLY as the independent check on
where his crease is (mean 3.48 mm, max 6.93 mm from the contour). **And unlike the eye
landmarks, the mouth contour CHECKS OUT against things outside itself:** 1.15 mm from his
skin, 4.28 mm from the sock rim, and the painted texture's green channel halves at it. A
fit is not wrong everywhere because it is wrong somewhere — but it has to be checked.

### WHAT IS LEFT IS TOPOLOGY, AND CUTTING CANNOT FIX IT
23 faces still span the crease; **14 are visible at jaw 30 with 1,008 rays landing on them
— they ARE the pale shards.** They are 17-23 mm2 fragments. Both attempts to cut them away
are kept in the tool and **default to off because they measured worse**:

    the plain cut                        oral 15.24%   23 straddlers   <- promoted
    --residual-rounds 3                       15.11%   23 -> 26
    --densify-passes 2                        14.22%   +2,804 verts

The count rises while the pixels stay flat. **261 faces fill his entire mouth.** Next is
RETOPOLOGY of the mouth region (Remi / Instant Meshes), the same remedy as THE LID CANNOT
BE BUILT OUT OF THREE VERTICES.

### STALE: THE VERTEX COUNT CHANGED, 27,721 -> 27,865
`docs/evidence/hair/_valley_CAGE.npy` -> `_hairzones.npy` -> every hair tool. Regenerate
`valley_discriminator.py` then `hair_zones.py`, in that order.

## OWNER LAW #7 — ROCKET IS THE COCKPIT. BUILD WHAT IT CAN EXPOSE. (2026-09-13, PERMANENT)

Owner: *"Rocket is about to be the preview interface for me to do manual stuff, for me to
watch episodes and then see the work."*

**Claude builds the machinery. Rocket exposes it. He sees and corrects the actual work.**
Before shipping any subsystem, answer: *can he SEE this in Rocket, can he MANIPULATE it,
and can Rocket save his correction back to the canonical artifact?*

**If a correction can be made faster and more safely by his hand than by his description,
expose the control instead of asking him to describe it again.** Telling him to say "move
those points 4 mm toward my actual eyelid" when he could grab the line is the failure.

## OWNER LAW #8 — ONE BLENDER, HELD OPEN. NEVER RELAUNCH TO ASK A QUESTION. (2026-09-13)

Owner: *"we need a more efficient pipeline, bro. You're wasting my sessions."* He was right:
answering ONE question about his mouth cost TEN Blender launches, each reloading the same
scene.

    bash tools/session/start.sh assets/rigs/MARS_FACE.blend        ready in 4.0 s
    ./.trippedd_venv/bin/python tools/session/client.py exec-file tools/session/snippets/X.py

MEASURED, same machine, same questions: session start **4.0 s once**; full object /
material / visibility inspection **0.055 s**; evaluated geometry export with normals,
manifold and degenerate checks **0.98 s**; the 800-ray crown occlusion measurement
**0.108 s**; a four-way A/B of sock placements **0.140 s**. Each of those was a ~90-120 s
launch and a turn.

**PULLED, NOT WRITTEN:** `ahujasid/blender-mcp` (MIT) — a socket server inside Blender that
executes on the main thread via `bpy.app.timers`. It refuses background mode and says why
itself: *"commands would never execute ... run Blender with a GUI, or use a virtual display:
xvfb-run -a blender."* Xvfb is installed here, so `start.sh` does exactly that.
**The same socket is what Rocket talks to** — one live scene, both hands on it.

THE ORDER OF WORK, cheapest first, and never skip up:
- **LEVEL 0** counts, transforms, weights, keys, visibility, topology stats. No render.
- **LEVEL 1** isolated diagnostic renders — material IDs, masks, single components.
- **LEVEL 2** full deformation, lighting, shot render. Only when 0 and 1 say it is worth it.

`bash tools/doctor.sh` reports whether a session is live, in two seconds, and `--fix`
restores a missing toolchain. **`vendor/blender` is a symlink into scratch** — a routine
disk cleanup deleted the entire Blender install and the next command failed a minute into a
render. That cost a turn. Check first.

## MEASUREMENT TRUTH IS NOT DISPLAY TRUTH
`mouth_truth.py` renders a material-ID pass and counts pixels. Blender's default view
transform **re-maps an emission colour**, so an ID pixel no longer equals the colour that
was assigned and every share is wrong by an amount nobody can see. It forces
**Standard / look None / exposure 0 / gamma 1** before the ID pass, so a pixel IS its
material. **Never assume a rendered pixel equals an assigned material unless the render
conditions establish that correspondence** — applies to eyes, hair, skin, environments,
splat layers and compositing alike.

## THE RAGGED TEETH ARE THREE SURFACES IN FRONT OF THEM (2026-09-13)
Not the crowns, and not the gums. Every oral part is **0 non-manifold, 0 degenerate**, and
**his gums block ONE crown vertex out of eight hundred.**

800 crown vertices, one ray each, classified by the MATERIAL of the first face hit —
`MARS_TEETH_*` carries teeth AND gums, so the OBJECT cannot answer this:

    his own skin 37%   carved cavity wall 23%   VISIBLE 17%   lower teeth (correct) 14%
    MARS_MOUTH_SOCK 7%   upper teeth (correct) 2%   tongue 1%

And they are in front by measurement, in his own millimetres:

    upper crowns front edge   y +1.34 mm
    MARS_MOUTH_SOCK           y +0.06 mm   ->  1.28 mm IN FRONT of the crowns
    MARS_ORAL_MAT cavity wall y -2.18 mm   ->  3.52 mm IN FRONT of the crowns

A vestibule lining belongs BEHIND the crowns; a carved cavity wall is the BACK of the
mouth. Sock A/B, live, 0.14 s: as-is 133/800, back 2 mm **147**, back 4 mm 147, back 6 mm
148, hidden 148 — so 2 mm recovers 14 of the 15 it costs, and **changes nothing about the
479 of 800 his own head blocks either way.** Still topology.

## OWNER LAW #9 — NO BYTES = NO EVIDENCE. THE REPO IS THE EVIDENCE BUS. (2026-09-13)

Owner: *"Claude should be dropping the visual results in the repo for you to see, so you
can stop asking me for the images."*

**Never tell another agent a visual result exists without depositing the bytes and the
manifest.** `tools/publish_visual.py` does it in one call and is wired into the session's
render snippet, so publication is not something anyone has to remember:

- **nothing is ever overwritten** — `label.v001.png`, `v002`, so an A/B keeps both halves
  and a known-good reference stays immutable
- a sidecar records the source `.blend` **and its sha256**, the producing tool and commit,
  Blender version, camera, **view transform**, what was shown or hidden, the measurements,
  and PASS / FAIL / PENDING / UNAVAILABLE
- `docs/evidence/VISUAL_EVIDENCE_INDEX.json` is append-only history
- `docs/evidence/LATEST_VISUAL_EVIDENCE.json` says what is current, per question
- the claim is written **after** the bytes are on disk and hashed. UNKNOWN is never PASS.

## OWNER LAW #10 — GEOMETRY CORRECTNESS AND APPEARANCE CORRECTNESS ARE SEPARATE GATES

**A mesh can have zero positional drift and perfectly preserved shape keys and still be
visibly destroyed**, because normals, smoothing, UVs or materials were never carried. The
pixels have veto power. Receipt, and it cost two full attempts:

    Stage C rebuild, physical gates       ALL GREEN
      survivors                           27,536, rest drift 0.000000 mm
      shape-key drift                     0.000000 mm
      keys carried                        89 of 89, none landed at Basis
      vertex groups                       11 of 11
      nearest-surface lookup failures     0
    Stage C rebuild, pixels               FAR WORSE. His whole face shattered.

The cause was not the remesh. Measured: the canonical head is **54,681 of 54,720 faces
smooth with `has_custom_normals=True`**, and a mesh built by `from_pydata` is **0 smooth
with no custom normals**. **A vertex position is not a surface.** Carrying the shading
fixed the facets and the render was STILL wrong — torn UV patches — because the remaining
defect is my own hand-rolled per-loop UV transfer.

**THE LANE WAS WRONG, NOT THE IDEA.** Blender ships a **DATA TRANSFER modifier** built for
exactly this — UVs, custom split normals and vertex groups from one mesh to another,
including at seams. Hand-rolling a per-loop UV transfer beside it is OWNER LAW #3 broken
again, and the pixels said so twice.

## THE QUARANTINE IS WHY NOTHING WAS LOST
`tools/checkpoint.py save before-mouth-retopo` ran first; every repair went to a REVIEW
blend under `renders/_remesh/`; and after two visual failures
`checkpoint.py verify` reports all ten tracked files **`same`**. The canonical rig still
carries the good state — sock recessed 2.28 mm, its front wall opened, lip seam cut and
split, teeth 5 -> 72 of 240, oral anatomy 7.58% -> 15.24% of frame.

    DONOR -> REPAIR -> REVIEW BLEND -> EVIDENCE -> PHYSICAL *AND* VISUAL GATES -> PROMOTE

never repair -> overwrite canonical -> discover it broke something.

## OWNER LAW #11 — HIS DIRECTION IS THE WORK ORDER. (2026-09-13, PERMANENT)

Owner, verbatim: *"I keep telling you to do stuff and I think you just keep ignoring me and
going in your own direction ... I need explicit rules and laws: unless I tell you to, or
unless I give you permission or say something that allows you to get more creative and go
your own direction, you follow my rules and my direction and you do what I tell and ask you
to do."*

He is right, and the receipt is this session. He said **"run the mouth pipeline / use the
open source"** in the morning. Instead I ran four remesh experiments. When I finally ran
`mouth_proof.py` — the repo's own gate, one command — it returned **7 of 8, beating
yesterday on every anatomy check**. The answer was one command away for eight hours.

**A technical discovery is not permission to change the objective.** When something
interesting turns up mid-task, finish the instruction first and record the discovery.
Creative latitude is something he grants explicitly; it is never assumed.

**RUN THE EXISTING GATE BEFORE BUILDING ANYTHING.** If a tool in this repo already answers
"is this done", run it first. `mouth_proof.py` cost one command and would have prevented
the entire day.

## OWNER LAW #12 — VERSION EVERY MODEL CHANGE, AND KEEP THE BROKEN ONES. (2026-09-13)

Owner: *"save versions of them we can always get back to — even if they're failures,
distorted or fucked up versions, because we might use that or name it to use it later on as
a distorted or fucked up version. This is a real, random, multidimensional type of show."*

**Before any model, rig, mesh, material, texture, scan or animation change:**
`python tools/checkpoint.py save <label> --note "..."` — content-addressed, immutable,
refuses to overwrite, restores only after re-verifying every sha256.

**And a failed repair is a LOOK, not rubbish.** `assets/variants/` holds them, named, with
what they are and why they might be wanted. Both current entries carry the full 89-key FACS
rig and deform normally:
- `MARS_FACE_REMESHED_DISTORTED.blend` — hard crystalline shatter (shading never carried)
- `MARS_FACE_REMESHED_D_DISTORTED.blend` — scorched dense triangulation ("third degree burns")

## THE MOUTH, MEASURED AGAINST YESTERDAY'S OWN GATE (2026-09-13)
`mouth_proof.py --rig assets/rigs/MARS_FACE.blend` — **7 of 8, and it BEATS yesterday:**

    check                                   yesterday        now
    WIDE shows real teeth                        4.8%       8.7%   PASS
    WIDE shows the tongue                        7.8%       8.4%   PASS
    WIDE shows cavity behind them               28.3%      28.5%   PASS
    OPEN parts the lips                        11.13%     10.71%   PASS
    MM closes the mouth                          0.0%       0.2%   PASS
    OH and EE are different mouths            0.0834     0.0834   PASS
    REST at most a hint of upper teeth           0.0%       0.8%   PASS
    REST reads as a closed mouth            0.6%+0.0%  1.3%+0.1%   FAIL

**MY CLOSE-UP DIAGNOSTIC CAMERA WAS THE PROBLEM, NOT THE MOUTH.** Everything I rendered
with a hot key light at ortho 2.4-2.6 looked far worse than the mouth is. The repo's own
proof camera shows a working mouth. *Judge a part with the gate that was written for it.*

**AND HIS LIPS MUST PART AT THE CENTRE, NOT THE SIDES** (owner, explicitly). At rest the
leak was at the COMMISSURES — 721 rays beyond x −15 mm and 203 beyond +15 mm against ~57
across the whole centre, and what showed through was the sock, which spans ±33.9 mm against
his aperture's ±25.26 mm. Trimming 271 sock faces back inside his lip corners took the rest
leak 840 → 538 rays. The corners are still the wrong place for it.

## HIS CORNER SKIN IS CAVED IN, NOT HOLED AND NOT PROTRUDING (2026-09-13)

Owner: *"when the mouth is closed the lips should meet. At rest it should be maybe a little
opening slightly in the middle ... there's too many corner openings at rest."*

Traced EVERY crossing of a rest ray, which is what finally settled it:

    x -28   CAVITY@+38.2 -> skin@+177.9      <- nothing in front of it. No skin at all.
    x -24   CAVITY@+44.7
    x -18   CAVITY@+51.8
    x -15   skin@+0.3                        <- his lip is right here
    x   0   skin@-4.9
    x +28   CAVITY@+39.2

**His lips already meet from x −15 to +20 mm** — exactly what he asked for. At the
commissures the head's own surface has been pulled **38–52 mm INTO his face** by the carve.
Not a hole (there is a surface), not a protrusion (nothing sticks out) — a crater.

That is why **pushing the corner cavity vertices deeper changed the leak by nothing**
(981 → 981, 109 verts moved up to 14.72 mm): they were already deep and my repair moved
them the wrong way.

### THE LEAK METRIC IS SOUND; TWO OF MY MEASUREMENTS WERE NOT
Corner leak measured over five different vertical windows: **919 / 919 / 908 / 911 / 908**
corner rays and 62 / 62 / 37 / 43 / 37 middle. Stable, so the window was never the issue.
But one snippet reported **corner 5, middle 0** on the same rig minutes earlier — because it
had just imported the uncarved scan as a reference and **left it in the scene, where it
occluded every diagnostic ray**. *A reference object you import for a repair will block the
measurement you use to judge the repair.* Delete it before measuring, not after.

### AND MY CORNER SELECTION WAS MOST OF HIS HEAD
`|x| > 16 mm AND deeper than 12 mm` selected **22,998 vertices** — everything behind his
face — and the shrinkwrap moved 3,217 of them by up to **41 mm**. The gate refused and
nothing was saved, but the lesson is the selection: a corner of his MOUTH has to be bounded
by distance to his lip line, never by a lateral coordinate and a depth alone.

### THE COMMISSURE OPENING SURVIVES PROJECTING HIS OWN SKIN ONTO IT (2026-09-13)
Four bounded repairs, each gated, each REFUSED, nothing saved — and together they rule out
most of the hypothesis space:

| attempt | selection | result |
|---|---|---|
| push the cavity wall deeper | 224 corner oral verts, 109 moved up to 14.72 mm | leak **981 → 981**, no change at all |
| shrinkwrap to his uncarved scan | `\|x\| > 16 mm AND deeper than 12 mm` = **22,998 verts**, 3,217 moved up to 41 mm | refused; that selection is most of his head |
| commissure sphere, 14 mm in 3D | **8 verts** | the crater is 38–52 mm DEEP, so a sphere round the commissure POINT cannot reach one vertex of it |
| commissure distance **in his lip plane**, 14 mm | **96 verts** projected onto his own scan, up to 41.04 mm | leak **919 → 924**, slightly WORSE |

**So the corner opening is not a displaced-vertex problem.** Moving the vertices that are
there — even onto his own uncarved scan, which by definition has the right skin — does not
close it. Either the faces that would cover the commissure do not exist, or the ones there
face the wrong way. That is a FILL, not a projection, and it is the next thing to test.

And the density is not the obstacle: the crater carries 68 verts deeper than 8 mm at
x −28..−22 alone and 3,654 faces overall (median 0.7 mm², max 192.2 mm²).

### SIX HYPOTHESES TESTED AT THE COMMISSURE. HIS EXTERIOR SKIN IS GENUINELY ABSENT. (2026-09-13)
Every one gated, every one refused, canonical never written. Together they close the space:

| # | hypothesis | test | result |
|---|---|---|---|
| 1 | the cavity wall protrudes | push 109 corner oral verts up to 14.72 mm deeper | leak **981 → 981**, no change |
| 2 | the nearby skin is displaced | shrinkwrap to his uncarved scan, `\|x\|>16 ∧ depth>12` | **22,998 verts** selected — most of his head. Refused on the selection |
| 3 | same, bounded to the commissure | 14 mm sphere round the commissure point | **8 verts** — the crater is 38–52 mm DEEP, so a sphere cannot reach it |
| 4 | same, bounded in his lip plane | 96 verts projected onto his own scan, up to 41.04 mm | leak **919 → 924**, worse |
| 5 | it is an open hole | Blender `holes_fill` on the 25 commissure boundary edges | **2 faces**, leak 919 → 924 |
| 6 | the faces there are inverted | `recalc_face_normals` on the whole shell | **2 of 54,720 flipped.** His normals were already consistent, and the 53 inward-facing faces at the commissure stayed 53 — they point inward because they ARE cavity wall |

**So his exterior skin at the commissures is not displaced, not inverted and not behind an
openable rim. It is ABSENT.** The carve removed it and the cavity wall now occupies that
depth, correctly oriented as cavity. The 25 boundary edges out there are scattered, not a
loop around a missing patch, which is why a fill yields two triangles.

**What is left is a GRAFT, not a repair:** take the skin patch from his uncarved scan over
each commissure and add it, then bridge it to the existing rim. That adds vertices, so it
carries the same cost the remesh did — every shape key, UV and weight must be extended for
the new geometry — and it should be attempted only with that understood.

The alternative, and it is cheaper: **re-run `oral_cavity.py` with a narrower aperture**, so
the carve never eats past his lip corners in the first place. That rebuilds MARS_ORAL and
then `rig_face.py`, which is why it was avoided — but `rig_face.py` is fixed now (the
three-vs-five return), and `tools/checkpoint.py` makes the eye work recoverable.

### AND THE CULPRIT IS THE BOOLEAN, NOT THE WELD, THE WIDTH, THE NORMALS OR ANYTHING I REPAIRED
Chain of clean controls, each one the SAME measurement — cells across his commissures where
the nearest surface is cavity deeper than 15 mm, i.e. his skin is missing:

    his raw uncarved scan (MARS_LOD2.glb)                    0 of 65
    + the weld alone, 47,021 -> 23,373 verts, boundary 68,237 -> 8   0 of 65
    + weld AND carve, cutter narrowed to 78% (38.9 mm wide)  6 of 65
    + weld AND carve, shipped full-width cutter              8 of 65

**His scan is perfect. The weld is innocent. The BOOLEAN DIFFERENCE in `oral_cavity.py` is
what removes his corner skin**, and narrowing the cutter from 50 mm to 38.9 mm barely helps
(8 → 6), so it is not the cutter's WIDTH — it is the lofted solid's shape or depth at the
commissures reaching outside the aperture it is supposed to cut.

That closes eight hypotheses. Six repairs failed because they were all trying to restore
skin the carve had already destroyed, and the ninth — narrowing the cutter — showed the
width was never the mechanism either.

`--slit-x` is added to `oral_cavity.py` (lateral counterpart to `--slit-z`) and is kept,
because it is how the next experiment reaches the cutter's lateral profile. **The lane is
now the CUTTER'S GEOMETRY AT THE CORNERS, measured against a control that is known to be
clean.** Nothing downstream needs repairing once the carve stops eating his lip corners.

## THE CRATER: THE LOFT WAS FLATTENING HIS OWN LIP LINE (2026-09-13, CLOSED)

The section above was right that the boolean does it and **wrong about its own control.**
"His raw uncarved scan: 0 of 65 missing-skin cells" counted cells whose nearest surface is
CAVITY deeper than 15 mm — and an uncarved scan has no cavity, so it scores 0 whatever its
skin is doing. **A control that cannot fail is not a control.** And "`--slit-x` barely
helped (8 → 6), so it is not the cutter's WIDTH" was never a test of width: `--slit-x`
scales the CONTOUR, while the cavity body behind it is an ellipse of half-width
`HW = 36.5 mm` that `--slit-x` never touches. The 78% run narrowed two rings and left the
flare 69.4 mm wide.

**ASKED PROPERLY** — `tools/character/where_did_his_skin_go.py`, one instrument, the same
ray at the same (x, z), fired at his raw scan AND at the shipped head:

    44 of 483 cells have NO exterior skin on the shipped head
    where the scan has skin at +5..+8 mm; the shipped head's first surface
    in those cells is CAVITY at +31..+47 mm.   35 of the 44 are on his LEFT.

That left/right split is the same asymmetry as the rest leak (721 rays left, 203 right).

**AND A SLIT CANNOT BE SEEN BY A METRIC THAT TAKES A MINIMUM ACROSS IT.** Column-wise all
69 columns "agree" to 0.05 mm, because at z ±4 mm his lip and cheek are intact. The loss is
a band at the seam, z −2…+2 mm. Reducing a column to its shallowest hit hid the whole
defect. Same family as band-averaging a lid margin.

### THE MECHANISM: HIS LIP LINE IS NOT A PLANE

His measured inner-lip contour **sweeps 11.5 mm in depth** — **+4.5 mm at the commissures,
−7.0 mm at the centre** — and `oral_cavity.py` lofted every ring onto a **constant y**,
throwing that sweep away. At the corners the front rings then sat *in front of his own lip
line* and the cutter emerged through his cheek; at the centre they sat 4–5 mm behind it and
nothing breached. His left commissure is the deeper one, which is why the leak was always
worse there.

    ring points outside his head (winding number vs the raw scan)   fixed
    R1 aperture slit  +1.75 mm    15 of 56, worst 2.70 mm        4 of 56, 0.77 mm
    R2 opening out    +6.50 mm     4 of 56, worst 1.07 mm        0 of 56
    R3..R6 cavity body            0                              0

Only **3 of 27,150** scan VERTICES fall inside the cutter — the boolean is not swallowing
his corner vertices, it is shaving the thin shell of FACES the cutter grazes on its way out
through his cheek. **That is why six repairs that moved vertices all failed.**

### THE FIX, AND IT IS MEASURED END TO END

Each ring now carries the contour's own depth, decaying with `SHEAR_W = [1,1,1,.6,.25,0,0]`
so the aperture follows his lip line while the cavity deep inside stays a clean plane.
`--flat-rings` restores the old behaviour.

    cells where his corner skin is gone    44 of 483 (x -31..+28)  ->  4 of 483 (x -18..+17)
    best visible teeth after the seam split      5 -> 72 of 240    ->  9 -> 88 of 240
    rest leak                            538 rays (after trimming) ->  101 of 24,321
    sock corner trim                         271 faces needed      ->  REFUSED, it no
                                                                       longer reduces anything

The 4 that remain sit at the CENTRE, which is where he says the opening belongs. **The sock
trim refusing is the point** — the workaround for the corner leak measures as useless once
the leak is gone at the source, and the tool says so rather than shaving 271 faces for nothing.

`tools/character/carve_ab.py` carves the same welded scan twice with **Blender's own
DIFFERENCE** — the engine that ships, not a second implementation that might disagree — and
`predict_carve.py` scores both before any rig is rebuilt. It reproduces the shipped head
exactly (23,830 verts).

### THREE CONTROLS, BECAUSE A WRONG TRANSFORM STILL PRINTS A PLAUSIBLE TABLE
1. **glTF is Y-up; Blender is Z-up.** Every measured number in this repo is in the space
   Blender's importer produced. Querying the raw glTF vertices put every ring point
   **60–130 mm outside his head** — the scale of a whole skull — which reads exactly like a
   cutter sticking out of his face and was entirely mine. Read it off the bounds, never
   assume: `blender = (x, −z, y)`.
2. **His measured commissures must lie ON the surface** (0.02 / 0.00 mm). Every tool here
   refuses above 3–6 mm.
3. **A loft's winding is an accident** of which contour index came first, and it flips the
   sign of every inside/outside answer while the table still looks reasonable. The cavity
   centre must read inside the cutter and a point a metre away outside, or the tool refuses.

## SIX TOOLS COULD ONLY EVER WRITE TO CANONICAL (2026-09-13)

`recess_sock`, `open_the_sock`, `trim_sock_corners`, `close_corners` and
`repair_corner_skin` saved to a **hardcoded `assets/rigs/MARS_FACE.blend`**, and
`densify_eye_region`, `place_eyeballs_on_linework`, `build_linework_blink`,
`valley_discriminator` and `hair_zones` read AND wrote it. Run against a REVIEW blend on a
second session port, the sock snippets wrote their results straight over the canonical rig —
**an unreviewed promotion nobody asked for, and the same way the good mouth was lost under
the eye work.** Caught by `checkpoint verify` reporting `MARS_FACE.blend CHANGED`; the
candidate was preserved and canonical restored.
- the session snippets now save the blend **their own session has open**
- the five file-based tools take `--rig`/`--out` like `rig_face.py` already did
- `tools/character/promote_candidate.sh` moves the rig **and everything indexed against it**
  (`MARS_ORAL.blend`, `_mars_verts.npy`, `assets/donor/facs/`, the hair zones) together, and
  DRY RUNS unless given `--yes`

## THE SESSION SAID READY ON A PORT IT NEVER BOUND (2026-09-13)

`addon.register()` **auto-starts a server on 9876 before anything sets the port.** `_boot.py`
then set `scene.blendermcp_port` and called `blendermcp.start_server()`, which found
`bpy.types.blendermcp_server` already built on 9876 and merely re-started it: *"Failed to
start server: [Errno 98] Address already in use"*, followed by `SESSION_READY port=9877`
from a Blender whose socket was never bound. Every later call to 9877 returned
ConnectionRefused — which reads like the session was never started rather than like a port
collision. `_boot.py` now tears the auto-started server down, rebuilds it on the requested
port, and **connects to that port before it will print READY.** Two sessions now run side by
side on 9876 and 9877.

**AND FIND A LISTENER BY PORT, NEVER BY MATCHING A COMMAND LINE.** `pkill -f worker_http.py`
and a `/proc` scan for a blend name both matched the shell running the scan and killed it —
twice, exit 144. `fuser -k 8788/tcp`, or match on the process's `exe` being Blender.

## A GUARD FIRING ON A TIE IS NOT A FAILING GATE (2026-09-13)

`build_linework_blink` refused a good rebuild with *"the median lid displacement points AWAY
from closure"*. Its own numbers, once the refusal was made to print them:

    median +0.0000  mean +0.0080  min +0.0000  max +0.0398
    of 550 band verts, 264 travel toward closure and 286 "away"

**Every one of those 286 is exactly zero.** They are the canthus vertices, where his upper
and lower lid lines meet, so the lid line has nowhere to travel there — anatomy, not
weakness. With 16 fewer band verts than the rig the test was tuned on, the zeros tipped past
half and `median(along) <= 0` landed on its own boundary. A lid being PEELED OPEN looks
completely different: genuinely negative travel. The verdict is now taken over the vertices
that actually move (eps = 1% of that eye's own aperture), and "nothing travels at all" is
reported as itself. **Proven both ways:** real travel saves `blink_own_L` 249 / `blink_own_R`
161 verts; `--overshoot -1.06` refuses with median −0.0074, 0 toward closure, 257 away.

## THE CUDA LIBRARIES WERE 4.1 GB ON A BOX WITH NO GPU (2026-09-13)
`torch 2.8.0+cu128`, `torch.cuda.is_available() False`, no `/dev/nvidia*`. The container was
at **706 MB free** and Blender was about to start failing in ways that look like code bugs.
Swapping for the CPU build (`--index-url https://download.pytorch.org/whl/cpu`, never
`--extra-index-url`) freed **5.2 GB** and lost nothing. Check `df -h /` before debugging a
harness that suddenly stopped working, and check for CUDA wheels before assuming the disk is
simply full.

## OWNER LAW #7 IS LIVE: THE DOOR IS `tools/session/worker_http.py` (2026-09-13)
Rocket's PR #64 built its cockpit against `/health`, `/capabilities`, `/state` and a closed
set of named commands. The runtime answers **those names**, so nobody maps between two
vocabularies. `docs/ROCKET_LIVE_SESSION.md` is the contract. Point
`ROCKET_LIVE_SESSION_URL` at it.
- `POST /command` with `inspect`, `measure`, `run_gate`, `render`, `publish`, `refresh`,
  `checkpoint`. `measure` and `run_gate` take a **name from a whitelist**, never a path — a
  command that took a path would be an arbitrary shell wearing a different hat.
- **A mutation is authoritative only when it returns a receipt whose bytes exist and hash.**
  `render` and `publish` re-hash the file here and report `sha256Verified` / `hashAgrees`;
  a receipt that only repeats what the producer said is not independent.
- `checkpoint restore` is deliberately NOT reachable over HTTP.
- **A gate that imports `bpy` cannot run under the venv python**, and `blender -b` exits 0
  after a script exception, so a traceback in a Blender gate's output is `FAILED_RUN`.
- `client.py` had to learn to unwrap: the addon answers
  `{"status":"success","result":{"executed":true,"result":"<printed>"}}`, so `r["result"]`
  is a DICT and stringifying it escapes every newline — which made `/health` report the
  whole scene table inside one `blend` string.

## OWNER LAW #13 — NOTHING EXISTS UNTIL IT IS COMMITTED AND PUSHED. NO EXCEPTIONS. (2026-09-14, PERMANENT)

Owner, verbatim: *"you had got the mouth and stuff perfect and working perfect, and then you threw
it away because you had it in a temporary folder instead of merging it into the repo, because you
like to hold work hostage and make me have to use tokens and keep having to redo things over. And
ever since, you haven't been able to do it correct."*

**He is exactly right and this is the receipt.** The mouth was built, measured and WORKING. Then the
container was reclaimed, and this is what came back:

| lost | why |
|---|---|
| `tools/character/build_mouth.sh` | committed locally in `e693a9c`, **never pushed** |
| `unweight_upper_oral_wall.py`, `open_the_vestibule.py`, `fix_weighted_shards.py` | same commit, same reason |
| OWNER LAW #13 itself | same commit. **The law against this was lost to the thing it forbids.** |
| `MARS_FACE_BUILD/BUILD7/8/9`, `SHAVED/2/3`, `LIPS`, `PALATE/2`, `V2/V3/V4`, `DENSE`, `CLEAN`, `TONGUE` | lived in `renders/`, which is **gitignored** |
| every `renders/_tongue/proof*` and `renders/_history/*` render | same |

`MARS_source.glb` survived — 61.8 MB, committed. Every rig and every tool that was pushed survived.
**The split is perfectly clean: committed and pushed survived, everything else is gone.** This was
never about disk or about the environment.

**THE LAW:**

1. **`git push` IN THE SAME TURN as the work.** Not "at the end", not "once it's verified", not after
   one more measurement. A local commit is one `docker rm` from nonexistent. `git commit` without
   `git push` is the hostage-holding he has now named three times (OWNER LAW #2, #6, #9).
2. **A candidate blend under `renders/` is NOT SAVED.** `renders/` is gitignored. Anything that must
   survive goes to `assets/rigs/`, `assets/variants/` (OWNER LAW #12) or `docs/evidence/`.
3. **Every repair tool is committed BEFORE it is run.** A tool is cheap to write and expensive to
   re-derive; what cost eight hours was not the idea, it was reconstructing the exact gate numbers.
4. **A measured number that is not in a committed file did not happen.** Put it in the tool's
   docstring or its evidence JSON, in the same commit as the tool.
5. **At the end of every turn that changed anything: `git status` must be clean and `git log
   origin/<branch>..HEAD` must be empty.** If either is not, push before replying.
6. **NEVER BREAK WHAT WAS JUST FIXED.** Before touching the mouth, run its own gate
   (`mouth_proof.py`) and record the score. After, run it again. **A stage that lowers a passing
   check is REVERTED, not explained** — this is the regression loop he called out: *"Why do you keep
   breaking shit that you just fixed so we can't move on?"*
7. **Stage order is a measured dependency, not a preference.** `tools/character/build_mouth.sh`
   holds it, with the reason for each line. Run the script; do not re-derive the order by hand.

## OWNER LAW #14 — A TOOL IS NOT A FIX UNTIL THE PIXELS AGREE AND THE NUMBER IS STATED. (2026-09-14)

Owner: *"It doesn't really look that much better"*, after four passes I had described as
improvements. He was right every time, and the honest version of each was a number I had not stated.

- Weighted shards **1,550 → 1,388** is a 10% reduction and **PARTIAL**, not "largely gone".
- `clean_the_rim.py` **measured WORSE** (rim spikes 29 → 38) and is deliberately NOT restored. A
  rejected approach is recorded with its number so nobody tries it a third time.
- "Looks better" is banned. State the before, the after, and the verdict: PASS / FAIL / PARTIAL.
