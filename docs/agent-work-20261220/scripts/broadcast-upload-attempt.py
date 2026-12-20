#!/usr/bin/env python3
import base64, hashlib, json, os, sys, time, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request
REPO="mhvnsnt/TRIPPEDD-Production-studios-"
BRANCH="ep01-broadcast-small-encode-20261220"
MP4="/tmp/broadcast-rebuild-20261220/EP01-THE-WALK-broadcast-854x480-small2-20261220.mp4"
DEST="production/TRIPPEDD_EP01/broadcast/out/EP01-THE-WALK-broadcast-854x480-small-20261220.mp4"
REPORT_DEST="production/TRIPPEDD_EP01/broadcast/out/BUILD-REPORT-small-20261220.md"
data=open(MP4,"rb").read()
sha256=hashlib.sha256(data).hexdigest(); size=len(data)
print("mp4 size",size,"sha256",sha256,flush=True)
REPORT=f"""# EP01 THE WALK — broadcast cut, smaller encode (2026-12-20)

Mars approved 2026-12-20: rebuild the broadcast cut and land a smaller
encode in the repo (the earlier 275 MB render was over GitHub's cap and
never landed).

## File
- `EP01-THE-WALK-broadcast-854x480-small-20261220.mp4`
- Size: {size} bytes
- SHA-256: `{sha256}`
- Duration: 1421.400 s (23:41.4); video 1421.367 s, audio 1421.390 s
- 854x480, 30 fps, H.264; AAC 48 kHz stereo, 80 kb/s
- Encode: per-unit normalize (scale 854x480, fps 30, AAC 48 kHz stereo,
  audio padded/trimmed to unit duration), libx264 preset veryfast,
  CRF 30, maxrate 450 kb/s, bufsize 900 kb/s; units joined by concat
  stream copy, then a final smaller pass (CRF 34, maxrate 240 kb/s, audio 80 kb/s) after the 81.8 MB encode exceeded the GitHub blob API limit. Faststart. No labels or overlays added.

## Clock order (20 units)
1. TRIPPEDD NETWORK ID card (8.0 s)
2. Act 1: episode 0-205.533 s
3. Bump out: black WE'LL BE RIGHT BACK card
4. Promo: Cape Jones / Immortal Qombat (19.3 s)
5. Promo: Wizard Gang (16.3 s)
6. Bump in: black still-stay card
7. Act 2: episode 205.533-710.467 s
8. Bump out: WE'LL BE RIGHT BACK card
9. Promo: Damn Shit's Wild (17.8 s)
10. Promo: God Molecule (14.0 s)
11. Bump in: STAY TRIPPEDD card
12. Act 3: episode 710.467-950.5 s
13. Bump out: black WE'LL BE RIGHT BACK card
14. Goodville dino story segment (15.0 s)
15. Promo: In the Bushes (17.0 s)
16. Promo: Smoke & Mirrors (16.0 s)
17. Bump in: black stay-trippedd card
18. Act 4: episode 971.533-end (Joe, TV, Clothed and Confused, Smoking)
19. Terminal tag: The Bastard promo (13.6 s)
20. Network outro: black still-trippedd card

The old in-episode pod at 950.5-971.533 s is replaced by pod 3, as in
the broadcast clock; no episode content outside that pod is removed.
Total differs from the earlier clock report (1421.857 s) because the
current Cape promo in the repo is 19.3 s.

## Verification
- All 16 unique source files downloaded from main and ffprobe-checked
  (duration/streams) before assembly; 20/20 units encoded.
- Output ffprobe: 854x480, 30/1 fps, H.264 + AAC 48 kHz stereo,
  A/V duration delta 0.023 s.
- 17 sample frames at act/pod/bump/tag midpoints eye-checked: correct
  segment in each spot, clean frames, no added labels.
- blackdetect (d=1.5 s): no black gaps reported.
"""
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
        except Exception: return e.code, {"raw":b[:2000]}

s,d=call("GET",f"/repos/{REPO}/branches/main"); main=d["commit"]["sha"]; print("main",s,main,flush=True)
s,d=call("GET",f"/repos/{REPO}/contents/{DEST}?ref=main"); print("existing dest",s,d.get("sha"),d.get("size"),flush=True)
if s==200: print("ALREADY PRESENT"); sys.exit(0)
s,d=call("GET",f"/repos/{REPO}/git/commits/{main}"); base_tree=d["tree"]["sha"]; print("base_tree",base_tree,flush=True)
print("uploading mp4 blob...",flush=True)
s,d=call("POST",f"/repos/{REPO}/git/blobs",{"content":base64.b64encode(data).decode(),"encoding":"base64"})
print("mp4 blob",s,d.get("sha"),d.get("message"),flush=True)
if s not in (200,201): sys.exit(2)
mp4_blob=d["sha"]
s,d=call("POST",f"/repos/{REPO}/git/blobs",{"content":base64.b64encode(REPORT.encode()).decode(),"encoding":"base64"})
print("report blob",s,d.get("sha"),len(REPORT.encode()),flush=True)
if s not in (200,201): sys.exit(2)
rep_blob=d["sha"]
s,d=call("POST",f"/repos/{REPO}/git/trees",{"base_tree":base_tree,"tree":[
 {"path":DEST,"mode":"100644","type":"blob","sha":mp4_blob},
 {"path":REPORT_DEST,"mode":"100644","type":"blob","sha":rep_blob}]})
print("tree",s,d.get("sha"),d.get("message"),flush=True)
if s not in (200,201): sys.exit(2)
tree=d["sha"]
s,d=call("POST",f"/repos/{REPO}/git/commits",{"message":"EP01 broadcast cut: smaller encode landed (Mars 2026-12-20)\n\n20-unit broadcast clock rebuilt at 854x480, 1421.39s, under GitHub size cap, plus build report. Additions only.",
 "tree":tree,"parents":[main]})
print("commit",s,d.get("sha"),d.get("message"),flush=True)
if s not in (200,201): sys.exit(2)
commit=d["sha"]
s,d=call("POST",f"/repos/{REPO}/git/refs",{"ref":f"refs/heads/{BRANCH}","sha":commit})
print("branch",s,d.get("ref") or d.get("message"),flush=True)
if s not in (200,201):
    s,d=call("PATCH",f"/repos/{REPO}/git/refs/heads/{BRANCH}",{"sha":commit,"force":False})
    print("branch patch",s,d.get("ref") or d.get("message"),flush=True)
    if s!=200: sys.exit(2)
s,d=call("POST",f"/repos/{REPO}/pulls",{"title":"EP01 broadcast cut: smaller encode (23:41, 854x480)",
 "head":BRANCH,"base":"main",
 "body":"Mars approved 2026-12-20. Rebuilt the 20-unit EP01 broadcast clock (network ID, 4 acts, 3 pods with bumps/promos incl. Goodville, terminal tag, outro) as a smaller 854x480 encode that fits GitHub, plus build report. Additions only, 0 deletions. Duration 1421.40s, size "+str(size)+" bytes, sha256 "+sha256})
print("PR",s,d.get("number"),d.get("html_url"),d.get("message"),flush=True)
if s not in (200,201):
    s2,d2=call("GET",f"/repos/{REPO}/pulls?state=open&head=mhvnsnt:{BRANCH}")
    print("existing PR",s2,[(p["number"],p["html_url"]) for p in d2] if isinstance(d2,list) else d2,flush=True)
    if not (isinstance(d2,list) and d2): sys.exit(2)
    d=d2[0]
pr=d["number"]
s,files=call("GET",f"/repos/{REPO}/pulls/{pr}/files")
print("files",s,[(f["filename"],f["status"],f["additions"],f["deletions"]) for f in files],flush=True)
if sum(f["deletions"] for f in files)!=0: print("BLOCKED deletions"); sys.exit(3)
for i in range(36):
    s,d=call("GET",f"/repos/{REPO}/commits/{commit}/check-runs")
    runs=d.get("check_runs",[]) if isinstance(d,dict) else []
    print("checks",i,[(r["name"],r["status"],r["conclusion"]) for r in runs],flush=True)
    if runs and all(r["status"]=="completed" for r in runs):
        if all(r["conclusion"] in ("success","neutral","skipped") for r in runs): break
        print("CHECK FAILED - not merging",flush=True); sys.exit(4)
    time.sleep(10)
else:
    print("CHECK TIMEOUT - not merging",flush=True); sys.exit(5)
s,d=call("PUT",f"/repos/{REPO}/pulls/{pr}/merge",{"merge_method":"merge"})
print("merge",s,d.get("merged"),d.get("sha"),d.get("message"),flush=True)
if not d.get("merged"): sys.exit(6)
merge_sha=d["sha"]
for path,exp in [(DEST,size),(REPORT_DEST,len(REPORT.encode()))]:
    s,d=call("GET",f"/repos/{REPO}/contents/{path}?ref=main")
    print("verify main",path,s,d.get("sha"),d.get("size"),"expected",exp,flush=True)
s,d=call("GET",f"/repos/{REPO}/branches/main"); print("new main",s,d["commit"]["sha"],"merge",merge_sha,"PR",pr,flush=True)
