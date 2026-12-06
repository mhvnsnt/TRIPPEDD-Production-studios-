#!/usr/bin/env bash
# TWO SECONDS, NOT A TURN.
#
# Blender lives behind a symlink into a scratch directory, so a routine cleanup
# can delete the whole toolchain and the next command fails with
# "No such file or directory" a minute into a render. That cost a session turn.
# The disk filling does the same thing and reports itself as "Page crashed".
# Both are one check each.
#
#   bash tools/doctor.sh          # report
#   bash tools/doctor.sh --fix    # and repair what can be repaired
set -uo pipefail
cd "$(dirname "$0")/.."
FIX=0; [ "${1:-}" = "--fix" ] && FIX=1
BAD=0
say() { printf '%-34s %s\n' "$1" "$2"; }

AVAIL=$(df -BM --output=avail / | tail -1 | tr -dc '0-9')
if [ "$AVAIL" -lt 2000 ]; then
  say "disk free" "${AVAIL}M  LOW -- Blender and pip both fail here, and Chromium reports it as a page crash"
  BAD=1
else
  say "disk free" "${AVAIL}M"
fi

if [ -x vendor/blender/blender ]; then
  say "blender" "$(vendor/blender/blender --version 2>/dev/null | head -1)"
else
  say "blender" "MISSING (vendor/blender -> $(readlink vendor/blender 2>/dev/null || echo 'no link'))"
  BAD=1
  if [ "$FIX" = 1 ]; then
    echo "  fixing: bash tools/provision_render_tools.sh"
    bash tools/provision_render_tools.sh >/dev/null 2>&1 \
      && say "blender" "restored: $(vendor/blender/blender --version | head -1)"
  fi
fi

if [ -x vendor/blender/blender ]; then
  if [ -e /usr/lib/x86_64-linux-gnu/libEGL.so.1 ]; then
    say "blender render (EEVEE)" "libEGL present"
  else
    # The binary runs and --version works; it ABORTS at the first render. That is
    # a different failure from "blender is missing" and it reads like a bad build.
    say "blender render (EEVEE)" "WILL ABORT -- no libEGL.so.1: apt-get update && apt-get install -y libegl1"
    BAD=1
  fi
fi

[ -x vendor/rhubarb/rhubarb ] && say "rhubarb" "present" || say "rhubarb" "MISSING (viseme timing only)"

PY=./.trippedd_venv/bin/python
if [ -x "$PY" ]; then
  PYOUT="$("$PY" - <<'PYEOF' 2>/dev/null
import importlib, sys
need = {"numpy": "arrays", "scipy": "TPS warp", "igl": "winding numbers / signed distance",
        "trimesh": "mesh io", "pycpd": "non-rigid fit", "PIL": "pixel counting",
        "mediapipe": "landmarks"}
for m, why in need.items():
    try:
        importlib.import_module(m); print("%-34s ok   (%s)" % ("py:" + m, why))
    except Exception:
        print("%-34s MISSING  (%s)" % ("py:" + m, why))

# PYMESHLAB IS TESTED BY CALLING THE FILTER, NOT BY IMPORTING THE MODULE.
# Its plugins are Qt shared objects loaded at import time. Without libOpenGL.so.0
# (apt libopengl0, and apt-get update is required first or the package "does not
# exist") libfilter_meshing.so fails to load and meshing_isotropic_explicit_remeshing
# DOES NOT EXIST -- while `import pymeshlab` succeeds and this script printed
# "py:pymeshlab ok  TOOLCHAIN OK" over a dead retopology engine.
# NOT_ATTEMPTED vs ATTEMPTED_AND_EMPTY vs SUCCEEDED, in the health check itself.
try:
    import pymeshlab, numpy as _np, io as _io, contextlib as _cl
    _v = _np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]], float)
    _f = _np.array([[0,1,2],[0,2,3],[4,6,5],[4,7,6],[0,4,5],[0,5,1],[1,5,6],[1,6,2],
                    [2,6,7],[2,7,3],[3,7,4],[3,4,0]], _np.int32)
    _ms = pymeshlab.MeshSet(); _ms.add_mesh(pymeshlab.Mesh(_v, _f), "probe")
    _n0 = _ms.current_mesh().vertex_number()
    with _cl.redirect_stderr(_io.StringIO()):
        _ms.apply_filter("meshing_isotropic_explicit_remeshing",
                         targetlen=pymeshlab.PercentageValue(8.0), iterations=3)
    _n1 = _ms.current_mesh().vertex_number()
    if _n1 <= _n0:
        print("%-34s BROKEN   (remesh did not refine: %d -> %d verts)" % ("py:pymeshlab", _n0, _n1))
    else:
        print("%-34s ok   (REMESHING verified: %d -> %d verts on a probe cube)"
              % ("py:pymeshlab", _n0, _n1))
except ImportError:
    print("%-34s MISSING  (REMESHING + repair (mouth/eye topology))" % "py:pymeshlab")
except Exception as e:
    print("%-34s BROKEN   (%s) -- needs libOpenGL.so.0:" % ("py:pymeshlab", type(e).__name__))
    print("%-34s          apt-get update && apt-get install -y libopengl0" % "")
PYEOF
)"
  printf '%s\n' "$PYOUT"
  # the verdict must be able to express what the probes found
  if printf '%s' "$PYOUT" | grep -qE 'MISSING|BROKEN'; then BAD=1; fi
else
  say "venv" "MISSING .trippedd_venv"; BAD=1
  if [ "$FIX" = 1 ]; then
    echo "  fixing: python3 -m venv .trippedd_venv + the measured stack"
    python3 -m venv .trippedd_venv >/dev/null 2>&1
    ./.trippedd_venv/bin/pip -q install --upgrade pip >/dev/null 2>&1
    # pymeshlab's plugins need libOpenGL.so.0, which is NOT in the image and whose
    # apt package reads as "Unable to locate" until apt-get update has run.
    # libopengl0  pymeshlab's Qt plugins (without it the remeshing filter is absent)
    # libegl1/libgl1 Blender's EEVEE -- without libEGL.so.1 blender ABORTS with
    #              "Couldn't open libEGL.so.1", which reads like a broken build
    # None of these are in the image, and apt reports them as "Unable to locate
    # package" until apt-get update has run -- which is why they looked absent
    # rather than merely unfetched.
    (apt-get update -qq && apt-get install -y -qq libopengl0 libegl1 libgl1 \
        libglx-mesa0 libxi6 libxxf86vm1 libxfixes3 libxrender1 libsm6) >/dev/null 2>&1
    ./.trippedd_venv/bin/pip -q install --no-cache-dir numpy scipy trimesh pillow \
        libigl pycpd rtree pymeshlab mediapipe >/dev/null 2>&1
    [ -x "$PY" ] && say "venv" "restored: $("$PY" --version 2>&1)"
  fi
fi

# 70 TOOLS READ renders/_rig_measure/mouth_anatomy.json AND renders/ IS GITIGNORED.
# A container reset took the entire mouth toolchain offline over one 8 KB file.
# The published evidence copy survived (OWNER LAW #2/#9) and is now the durable
# source; the path is also explicitly un-ignored so it is committed from here on.
if [ ! -e renders/_rig_measure/mouth_anatomy.json ] \
   && [ -e docs/evidence/linework/mouth_anatomy.json ]; then
  mkdir -p renders/_rig_measure
  cp docs/evidence/linework/mouth_anatomy.json renders/_rig_measure/mouth_anatomy.json
  say "mouth_anatomy.json" "restored from docs/evidence/linework/ (the durable copy)"
fi

# 48 PATHS UNDER renders/ ARE READ BY TOOLS AND renders/ IS GITIGNORED. 19 of them
# are recoverable from published evidence; mouth_proof.py -- the gate that decides
# whether his mouth is done -- cannot even START without face_anatomy.json.
if [ -x "$PY" ]; then
  MI="$("$PY" tools/restore_measured_inputs.py $([ "$FIX" = 1 ] && echo --fix) --quiet 2>&1 | tail -2)"
  printf '  %s\n' "$MI"
fi

for p in vendor/ict/ict_facs.npz assets/donor/gnm_oral/mouth_sock.npz \
         renders/_rig_measure/mouth_anatomy.json assets/rigs/MARS_FACE.blend \
         assets/source_models/MARS_source.glb; do
  [ -e "$p" ] && say "$(basename "$p")" "present" || { say "$(basename "$p")" "MISSING"; BAD=1; }
done

if ./.trippedd_venv/bin/python tools/session/client.py ping >/dev/null 2>&1; then
  say "blender session" "LIVE on ${TRIPPEDD_SESSION_PORT:-9876} -- use it, do not launch Blender"
else
  say "blender session" "not running (bash tools/session/start.sh <blend>)"
fi

echo
# A VERDICT NOBODY CAN ACT ON IS NOT A VERDICT. This printed "TOOLCHAIN INCOMPLETE"
# and exited 0, so `bash tools/doctor.sh || exit` passed over a dead toolchain --
# the same shape as a gate with zero checks reporting "0/0 PASS", and as
# `blender -b` exiting 0 after a script exception.
if [ "$BAD" = 0 ]; then
  echo "TOOLCHAIN OK"
  exit 0
fi
echo "TOOLCHAIN INCOMPLETE -- rerun with --fix, or read the lines above"
exit 1
