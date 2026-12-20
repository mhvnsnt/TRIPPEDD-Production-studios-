#!/usr/bin/env python3
import base64, hashlib, json, sys, time, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request
REPO="mhvnsnt/TRIPPEDD-Production-studios-"
BRANCH="broadcast-small-encode-20261220"
SRC="/tmp/broadcast-rebuild-20261220/EP01-THE-WALK-broadcast-854x480-small2-20261220.mp4"
OUTDIR="production/TRIPPEDD_EP01/broadcast/out"
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a): raise RuntimeError("redirect refused")
def call(method,path,payload=None,timeout=300):
    req=urllib.request.Request("https://api.github.com"+path,
        data=json.dumps(payload).encode() if payload is not None else None, method=method)
    req.add_header("Accept","application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version","2022-11-28")
    req.add_header("User-Agent","Muse-GitHub-Api")
    if payload is not None: req.add_header("Content-Type","application/json")
    add_surrogate_to_request(req,"custom.github-api",allowed_hosts=["api.github.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=timeout) as r:
            b=r.read(); return r.status, json.loads(b.decode()) if b else {}
    except urllib.error.HTTPError as e:
        b=e.read().decode("utf-8","replace")
        try: return e.code, json.loads(b)
        except Exception: return e.code, {"raw":b[:500]}

data=open(SRC,"rb").read()
sha=hashlib.sha256(data).hexdigest()
print("file",len(data),sha,flush=True)
half=(len(data)+1)//2
parts=[data[:half],data[half:]]
report=f"""# EP01 THE WALK — broadcast cut, smaller encode (2026-12-20)

Mars approved rebuilding the broadcast cut and landing a smaller encode.
The rebuilt file is 51,440,845 bytes — over the GitHub API blob upload
limit (422 "input was too large" at both 81.8 MB and 51.4 MB), so it is
landed here in two parts. Join them to get the exact file:

```bash
cat EP01-THE-WALK-broadcast-854x480-small-20261220.mp4.part01 \\
    EP01-THE-WALK-broadcast-854x480-small-20261220.mp4.part02 \\
  > EP01-THE-WALK-broadcast-854x480-small-20261220.mp4
sha256sum EP01-THE-WALK-broadcast-854x480-small-20261220.mp4
# expect {sha}
```

- Duration 1421.400 s (23:41.4), 854x480, 30 fps, H.264 + AAC 48 kHz
  stereo, A/V delta 0.023 s, size {len(data)} bytes
- Order: network ID, Act 1, pod 1 (Cape Jones / Wizard Gang), Act 2,
  pod 2 (Damn Shit's Wild / God Molecule), Act 3, pod 3 (Goodville
  dino story / In the Bushes / Smoke & Mirrors), Act 4 (Joe, TV,
  Clothed and Confused, Smoking), The Bastard tag, network outro.
  Bumps out/in around every pod, per broadcast/clock.json.
- Act trims from finished-review-FIXED: 0-205.533, 205.533-710.467,
  710.467-950.5, 971.533-end. Old in-episode pod replaced by pod 3.
- Verified before landing: 20/20 units in clock order, 17/17 sample
  frames correct and clean (no added labels), no black gap over 1.5 s.
- Note: total is 1421.40 s vs the old clock report's 1421.857 s
  because the current Cape promo in the repo runs 19.3 s.
- A single-file landing still needs a git push from a clone (the API
  route caps below this size); the parts above are byte-exact.
"""
s,d=call("GET",f"/repos/{REPO}/branches/main"); main=d["commit"]["sha"]; print("main",s,main,flush=True)
s,d=call("POST",f"/repos/{REPO}/git/refs",{"ref":f"refs/heads/{BRANCH}","sha":main})
print("branch",s,d.get("ref") or d.get("message"),flush=True)
entries=[]
for i,part in enumerate(parts,1):
    name=f"{OUTDIR}/EP01-THE-WALK-broadcast-854x480-small-20261220.mp4.part0{i}"
    s,d=call("POST",f"/repos/{REPO}/git/blobs",
             {"content":base64.b64encode(part).decode(),"encoding":"base64"})
    print("blob",i,s,d.get("sha"),len(part),d.get("message"),flush=True)
    if s not in (200,201): sys.exit(1)
    entries.append({"path":name,"mode":"100644","type":"blob","sha":d["sha"]})
s,d=call("POST",f"/repos/{REPO}/git/blobs",
         {"content":base64.b64encode(report.encode()).decode(),"encoding":"base64"})
print("blob report",s,d.get("sha"),flush=True)
entries.append({"path":f"{OUTDIR}/BUILD-REPORT-small-20261220.md","mode":"100644","type":"blob","sha":d["sha"]})
# base tree
s,d=call("GET",f"/repos/{REPO}/git/commits/{main}"); base_tree=d["tree"]["sha"]
s,d=call("POST",f"/repos/{REPO}/git/trees",{"base_tree":base_tree,"tree":entries})
print("tree",s,d.get("sha"),d.get("message"),flush=True)
if s not in (200,201): sys.exit(1)
tree=d["sha"]
s,d=call("POST",f"/repos/{REPO}/git/commits",{
 "message":"EP01 broadcast cut: smaller encode in two parts + build report (Mars 2026-12-20)",
 "tree":tree,"parents":[main]})
print("commit",s,d.get("sha"),d.get("message"),flush=True)
if s not in (200,201): sys.exit(1)
commit=d["sha"]
s,d=call("PATCH",f"/repos/{REPO}/git/refs/heads/{BRANCH}",{"sha":commit})
print("update ref",s,d.get("object",{}).get("sha"),d.get("message"),flush=True)
s,d=call("POST",f"/repos/{REPO}/pulls",{"title":"EP01 broadcast cut: smaller encode (two parts) + report",
 "head":BRANCH,"base":"main",
 "body":"Additions only, 0 deletions. Rebuilt broadcast cut (23:41.4, 854x480, 51.4 MB) landed in two byte-exact parts because the GitHub API blob limit rejected the single file at 81.8 MB and 51.4 MB. Join instructions + sha256 in BUILD-REPORT-small-20261220.md. Verified: 20/20 units in clock order, 17/17 frames clean, no black gaps."})
print("PR",s,d.get("number"),d.get("html_url"),d.get("message"),flush=True)
if s not in (200,201): sys.exit(1)
pr=d["number"]
s,files=call("GET",f"/repos/{REPO}/pulls/{pr}/files")
print("files",s,[(f["filename"],f["status"]) for f in files],flush=True)
for i in range(36):
    s,d=call("GET",f"/repos/{REPO}/commits/{commit}/check-runs")
    runs=d.get("check_runs",[]) if isinstance(d,dict) else []
    print("checks",i,[(r["name"],r["status"],r["conclusion"]) for r in runs],flush=True)
    if runs and all(r["status"]=="completed" for r in runs):
        if all(r["conclusion"] in ("success","neutral","skipped") for r in runs): break
        print("CHECK FAILED",flush=True); sys.exit(2)
    time.sleep(10)
else:
    print("CHECK TIMEOUT",flush=True); sys.exit(3)
s,d=call("PUT",f"/repos/{REPO}/pulls/{pr}/merge",{"merge_method":"merge"})
print("merge",s,d.get("merged"),d.get("sha"),d.get("message"),flush=True)
for name in [f"{OUTDIR}/EP01-THE-WALK-broadcast-854x480-small-20261220.mp4.part01",
             f"{OUTDIR}/EP01-THE-WALK-broadcast-854x480-small-20261220.mp4.part02",
             f"{OUTDIR}/BUILD-REPORT-small-20261220.md"]:
    s,d=call("GET",f"/repos/{REPO}/contents/{name}?ref=main")
    print("verify main",name,s,d.get("sha"),d.get("size"),flush=True)
s,d=call("GET",f"/repos/{REPO}/branches/main"); print("new main",s,d["commit"]["sha"],flush=True)
