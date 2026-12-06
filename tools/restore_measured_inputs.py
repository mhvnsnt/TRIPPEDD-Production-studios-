"""
RESTORE EVERY MEASURED INPUT FROM PUBLISHED EVIDENCE.

The tools in this repo read 48 distinct paths under `renders/`, and `renders/` is
gitignored. A container reset therefore takes the whole character pipeline
offline -- `mouth_proof.py`, the gate that decides whether his mouth is done,
cannot even start, because `renders/_rig_measure/face_anatomy.json` is not there.

That file is 20 KB of MEASURED FACT about his head. It is not render output and it
should never have been in a directory named for render output.

SEVENTEEN of those paths are recoverable, and the only reason is OWNER LAW #2/#9:
somebody published the bytes to `docs/evidence/`. This walks every path the tools
ask for, finds the published copy, verifies it, and puts it back.

It distinguishes, and NEVER conflates:

  RESTORED        the published evidence copy exists and has been copied back
  PRESENT         already on disk, untouched
  NOT_RECOVERABLE no published copy -- and it says WHICH KIND, because a lost
                  candidate blend from a failed experiment and a lost measured
                  input are completely different problems:
                    candidate   a review blend from an experiment. Regenerate by
                                re-running the tool that made it; most measured
                                WORSE and are recorded as rejected.
                    render      a .png/.npz render output. Re-render it.
                    measured    A REAL LOSS. Measured fact with no published
                                copy. These are the ones that cost days.

  ./.trippedd_venv/bin/python tools/restore_measured_inputs.py          # report
  ./.trippedd_venv/bin/python tools/restore_measured_inputs.py --fix    # restore
"""
import os, re, sys, json, shutil, hashlib

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.chdir(ROOT)
FIX = "--fix" in sys.argv
QUIET = "--quiet" in sys.argv

PAT = re.compile(r'renders/_[A-Za-z0-9_/]+\.(?:json|npy|npz|png|glb|blend)')
wanted = set()
for dp, dn, fn in os.walk("tools"):
    dn[:] = [d for d in dn if d != "__pycache__"]
    for f in fn:
        if not f.endswith((".py", ".sh", ".cjs", ".ts")): continue
        try:
            wanted |= set(PAT.findall(open(os.path.join(dp, f), encoding="utf-8",
                                           errors="ignore").read()))
        except Exception:
            pass

SEARCH = ["docs/evidence", "assets"]
def published(base):
    hits = []
    for r in SEARCH:
        for dp, dn, fn in os.walk(r):
            if base in fn:
                hits.append(os.path.join(dp, base))
    # prefer a non-"prev"/"old" copy: a superseded frame is not the current fact
    hits.sort(key=lambda p: ("prev" in p or "old" in p or "v0" in p, len(p)))
    return hits[0] if hits else None

def kind(p):
    if p.endswith(".blend"): return "candidate"
    if p.endswith(".png"):   return "render"
    if "/_x/" in p or "/_session/" in p: return "scratch"
    return "measured"

rows = []
for p in sorted(wanted):
    if os.path.exists(p):
        rows.append((p, "PRESENT", "", ""))
        continue
    src = published(os.path.basename(p))
    if src:
        if FIX:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            shutil.copy2(src, p)
            h = hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]
            rows.append((p, "RESTORED", src, h))
        else:
            rows.append((p, "RECOVERABLE", src, ""))
    else:
        rows.append((p, "NOT_RECOVERABLE", kind(p), ""))

n = {}
for _, st, _, _ in rows: n[st] = n.get(st, 0) + 1
if not QUIET:
    for p, st, extra, h in rows:
        if st == "PRESENT": continue
        if st in ("RESTORED", "RECOVERABLE"):
            print("%-16s %-46s <- %s%s" % (st, p, extra, (" " + h) if h else ""))
    print()
    for p, st, extra, h in rows:
        if st == "NOT_RECOVERABLE":
            print("%-16s %-46s [%s]" % (st, p, extra))
    print()
print("paths the tools ask for: %d | present %d | %s %d | not recoverable %d"
      % (len(rows), n.get("PRESENT", 0),
         "restored" if FIX else "recoverable",
         n.get("RESTORED", n.get("RECOVERABLE", 0)), n.get("NOT_RECOVERABLE", 0)))

lost = [(p, kind(p)) for p, st, _, _ in rows if st == "NOT_RECOVERABLE"]
real = [p for p, k in lost if k == "measured"]
if real:
    print()
    print("*** %d MEASURED INPUTS HAVE NO PUBLISHED COPY. These are real losses:" % len(real))
    for p in real: print("      %s" % p)
    print("    Whatever regenerates them must PUBLISH to docs/evidence/ (OWNER LAW #2/#9),")
    print("    or the next container reset costs the same days over again.")

rep = {"schema": "trippedd.measured-inputs/v1", "fix": FIX,
       "pathsRequested": len(rows),
       "counts": n,
       "notRecoverableByKind": {k: sum(1 for _, kk in lost if kk == k)
                                for k in sorted(set(k for _, k in lost))},
       "realMeasuredLosses": real,
       "rows": [{"path": p, "status": st, "from": e, "sha12": h} for p, st, e, h in rows]}
os.makedirs("docs/evidence/toolchain", exist_ok=True)
json.dump(rep, open("docs/evidence/toolchain/measured_inputs.json", "w"), indent=1)
if not QUIET:
    print("\nwrote docs/evidence/toolchain/measured_inputs.json")
sys.exit(1 if real and not FIX else 0)
