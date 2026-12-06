#!/usr/bin/env bash
# THE MOUTH, ONE COMMAND, FAIL-CLOSED, IN ORDER.
#
# OWNER LAW #13 exists because of this file not existing. Every stage below was
# built, measured and WORKING, and then lost because it lived in a shell history
# and a gitignored renders/ directory instead of in a committed script.
#
# WHY THE ORDER IS THE ORDER -- each line is a measured dependency, not a style:
#
#   1 TRIANGULATE before anything subdivides. subdivide_edges adds vertices along
#     an n-gon's EDGES and leaves its AREA invariant. Face 19813 survived three
#     densify passes and +214,408 vertices at exactly 136.68 mm2 because it was a
#     15-sided n-gon. (And use_grid_fill=True on fresh triangles SEGFAULTS.)
#   2 CARVE before rigging. oral_cavity.py rebuilds MARS_ORAL, and rig_face.py
#     re-derives every weight from it.
#   3 CUT the lip seam before splitting it. A single face 22x the median area
#     spans his upper lip to his lower lip; across 7.9 mm of his mouth there is
#     no edge for split_edges to act on. bisect_plane first.
#   4 WEIGHTS before geometry cleanup. Unweighting the palate changes which faces
#     are stretched, so a shard count taken before it is measuring the wrong rig.
#   5 GEOMETRY before the gate. mouth_proof.py is the arbiter, not a formality.
#
# Every stage CHECKPOINTS first and every stage GATES. A stage that refuses stops
# the build -- it does not get skipped and it does not write.
#
#   bash tools/character/build_mouth.sh                    # from the canonical rig
#   bash tools/character/build_mouth.sh --from-glb         # full redo from MARS_source.glb
#   bash tools/character/build_mouth.sh --stage 4          # resume at a stage
#   bash tools/character/build_mouth.sh --dry-run          # print the plan only
set -uo pipefail
cd "$(dirname "$0")/../.."
ROOT="$PWD"
BL="${BLENDER:-vendor/blender/blender}"
PY="${VENVPY:-./.trippedd_venv/bin/python}"

CANON="assets/rigs/MARS_FACE.blend"
WORK="renders/_mouth_build/MARS_FACE_BUILD.blend"
FROM_GLB=0; START=1; DRY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --from-glb) FROM_GLB=1 ;;
    --stage) START="$2"; shift ;;
    --dry-run) DRY=1 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac; shift
done

# vendor/blender is a SYMLINK INTO SCRATCH. A routine disk cleanup has deleted the
# whole install and the next command failed a minute into a render. Check first.
if [ ! -x "$BL" ]; then
  echo "*** vendor/blender is missing or not executable. Run: bash tools/doctor.sh --fix" >&2
  exit 3
fi
mkdir -p "$(dirname "$WORK")" docs/evidence/mouth_build

LOG="docs/evidence/mouth_build/build_$(date -u +%Y%m%dT%H%M%SZ).log"
say() { printf '\n=== %s\n' "$*" | tee -a "$LOG"; }

stage() {   # stage <n> <name> <command...>
  local n="$1"; shift; local name="$1"; shift
  if [ "$n" -lt "$START" ]; then printf '--- stage %s %-28s SKIPPED (resuming at %s)\n' "$n" "$name" "$START" | tee -a "$LOG"; return 0; fi
  say "stage $n  $name"
  if [ "$DRY" = 1 ]; then printf '    would run: %s\n' "$*" | tee -a "$LOG"; return 0; fi
  # CHECKPOINT BEFORE, EVERY STAGE. OWNER LAW #12.
  "$PY" tools/checkpoint.py save "mouth-build-s${n}-${name}" \
       --note "build_mouth.sh stage $n before $name" >>"$LOG" 2>&1 || true
  local out; out="$("$@" 2>&1)"; local rc=$?
  printf '%s\n' "$out" | tee -a "$LOG"
  # blender -b EXITS 0 AFTER A SCRIPT EXCEPTION. Never trust the exit code.
  if printf '%s' "$out" | grep -qE 'Traceback \(most recent call last\)'; then
    echo "*** stage $n ($name) raised an exception. STOPPING." | tee -a "$LOG"; exit 10
  fi
  if printf '%s' "$out" | grep -q '\*\*\* REFUSED'; then
    echo "*** stage $n ($name) REFUSED its own gate. STOPPING -- not skipping." | tee -a "$LOG"; exit 11
  fi
  if [ $rc -ne 0 ]; then
    echo "*** stage $n ($name) exited $rc. STOPPING." | tee -a "$LOG"; exit $rc
  fi
  # A SAVE LINE, NOT AN EXIT CODE. rig_face.py once printed a whole healthy report
  # and wrote nothing, because it crashed after the last print and before the save.
  case "$name" in
    proof|measure) : ;;
    *) printf '%s' "$out" | grep -qE '^(saved |wrote .*\.blend)' \
         || { echo "*** stage $n ($name) printed no SAVE line. It wrote nothing." | tee -a "$LOG"; exit 12; } ;;
  esac
  printf '    stage %s %s OK\n' "$n" "$name" | tee -a "$LOG"
}

say "MOUTH BUILD  $(date -u +%FT%TZ)   from-glb=$FROM_GLB  start=$START  dry=$DRY"
say "log: $LOG"

if [ "$FROM_GLB" = 1 ]; then
  # THE CLEAN REDO. assets/source_models/MARS_source.glb is 61,846,048 bytes and
  # IS COMMITTED (OWNER LAW #6). His raw scan is perfect -- measured: 0 of 65
  # missing-skin cells. Everything wrong with his mouth was added downstream.
  stage 0 weld_and_carve "$BL" -b -P tools/character/oral_cavity.py -- \
      --glb assets/source_models/MARS_source.glb --out assets/rigs/MARS_ORAL.blend
  stage 1 rig_face "$BL" -b -P tools/character/rig_face.py -- \
      --oral assets/rigs/MARS_ORAL.blend --out "$WORK"
else
  cp -f "$CANON" "$WORK"
  echo "working copy: $WORK  (canonical $CANON is NEVER written by this script)" | tee -a "$LOG"
fi

# ---- the mouth itself -------------------------------------------------------
stage 2 lip_seam        "$BL" -b -P tools/character/split_lip_seam.py -- --rig "$WORK" --out "$WORK"
stage 3 palate_weights  "$BL" -b -P tools/character/unweight_upper_oral_wall.py -- --rig "$WORK" --out "$WORK"
stage 4 vestibule       "$BL" -b -P tools/character/open_the_vestibule.py -- --rig "$WORK" --out "$WORK"
stage 5 densify_rim     "$BL" -b -P tools/character/densify_mouth_rim.py -- --rig "$WORK" --out "$WORK" \
                            --include-cavity --rim-by-face --triangulate-region --max-face-mm2 25 --region-mm 18
stage 6 relax_rim        "$BL" -b -P tools/character/relax_lip_rim.py -- --rig "$WORK" --out "$WORK"
stage 7 beautify_rim     "$BL" -b -P tools/character/beautify_lip_rim.py -- --rig "$WORK" --out "$WORK"
stage 8 weighted_shards  "$BL" -b -P tools/character/fix_weighted_shards.py -- --rig "$WORK" --out "$WORK"
stage 9 gum_line         "$BL" -b -P tools/character/set_gum_line.py -- --rig "$WORK" --out "$WORK"
stage 10 seat_tongue     "$BL" -b -P tools/character/seat_tongue.py -- --rig "$WORK" --out "$WORK"

# ---- THE ARBITER. Run the gate that was written for it (OWNER LAW #11). -----
stage 11 proof   "$BL" -b -P tools/character/mouth_proof.py -- --rig "$WORK" --set mouth
stage 12 measure "$BL" -b -P tools/character/mouth_truth.py -- --rig "$WORK"

say "PUBLISH -- no bytes, no evidence (OWNER LAW #2 / #9)"
if [ "$DRY" != 1 ]; then
  "$PY" tools/publish_evidence.py --src renders/_mouth_proof --set mouth 2>&1 | tee -a "$LOG" || true
fi

cat <<'EOF' | tee -a "$LOG"

=== THE BUILD IS NOT DONE UNTIL IT IS PROMOTED AND PUSHED.
    A candidate in renders/ is a candidate nobody else can see. That is exactly
    how the working mouth was lost once already.

      bash tools/character/promote_candidate.sh --candidate renders/_mouth_build/MARS_FACE_BUILD.blend --yes
      git add -A && git commit -m "mouth: <what the gate measured>" && git push

    VISUAL_FAIL OUTRANKS A PASSING PHYSICAL GATE. Two gates, not one.
EOF
