#!/usr/bin/env python3
"""Gate for the EP01 broadcast assembly. Exits 1 on any FAIL.

Checks the clock (structure), the inputs (in the repo, promos gated), and the
render (length, sync, no episode content lost, no black gaps, tag at the end).
Loudness of the episode is REPORTED, not gated: the mix/master pass is held
until the owner calls it (2026-12-18).
"""
import hashlib, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "../../.."))
FORBIDDEN = ["western heart", "alisa", "tekken", "concrete dragon"]


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def dur(p, stream=None):
    args = ["ffprobe", "-v", "error"]
    if stream:
        args += ["-select_streams", stream, "-show_entries", "stream=duration"]
    else:
        args += ["-show_entries", "format=duration"]
    return float(sh(args + ["-of", "csv=p=0", p]).stdout.strip().split("\n")[0])


def main():
    spec = json.load(open(os.path.join(HERE, "clock.json")))
    rep = json.load(open(os.path.join(HERE, "build_report.json")))
    out = os.path.join(HERE, rep["output"])
    units, checks = spec["units"], []

    def chk(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": str(detail)})

    kinds = [u["kind"] for u in units]
    chk("opens on a network ID", kinds[0] == "ID", kinds[0])
    chk("ends on terminal tag then network outro", kinds[-2:] == ["TAG", "ID"], kinds[-2:])
    pods = sorted({u["pod"] for u in units if u.get("pod")})
    chk("at least 3 break pods", len(pods) >= 3, pods)
    for p in pods:
        k = [u["kind"] for u in units if u.get("pod") == p]
        d = sum(x["dur"] for x in rep["units"] if x.get("pod") == p)
        chk(f"pod {p}: out-bump, 1+ promos, return bump", k[0] == "BUMP_OUT" and k[-1] == "BUMP_IN" and "PROMO" in k, k)
        chk(f"pod {p}: 30-75 s", 30 <= d <= 75, f"{d:.2f}s")
    promo_ids = [u["promo_id"] for u in units if u.get("promo_id")]
    chk("no promo airs twice", len(promo_ids) == len(set(promo_ids)), promo_ids)
    # inputs
    missing, outside = [], []
    for u in units:
        p = os.path.normpath(os.path.join(HERE, u.get("src", spec["episode"])))
        if not os.path.exists(p): missing.append(p)
        if not p.startswith(REPO): outside.append(p)
    chk("every unit source exists", not missing, missing)
    chk("every unit source is in the repo", not outside, outside)
    gates = json.load(open(os.path.join(HERE, "../breaks/gate_report.json")))
    ungated = []
    for u in units:
        if u.get("promo_id"):
            if u.get("gate"):
                g = json.load(open(os.path.join(HERE, u["gate"])))
                if not g.get("pass"): ungated.append(u["promo_id"])
            elif not gates.get(u["promo_id"], {}).get("pass"):
                ungated.append(u["promo_id"])
    chk("every promo passed its own gate", not ungated, ungated)
    text = re.sub(r"[-_]", " ", json.dumps(spec).lower())
    chk("no forbidden name in the clock", not [f for f in FORBIDDEN if f in text], "")
    # acts: contiguous, cover the whole episode except the removed old pod
    acts = [u for u in units if u["kind"] == "ACT"]
    ep_dur = rep["episode_source_duration"]
    spans = [(a["from"], a["to"] if a["to"] is not None else ep_dur) for a in acts]
    spans += [(r[0], r[1]) for r in spec.get("removed_from_episode", [])]
    spans.sort()
    gaps = [(round(spans[i][1], 3), round(spans[i + 1][0], 3)) for i in range(len(spans) - 1)
            if abs(spans[i + 1][0] - spans[i][1]) > 0.05]
    chk("acts + removed old pod cover the whole episode, no gaps/overlaps",
        not gaps and spans[0][0] == 0 and abs(spans[-1][1] - ep_dur) < 0.05, gaps)
    act_secs = [round(b - a, 1) for a, b in [(a["from"], a["to"] if a["to"] is not None else ep_dur) for a in acts]]
    chk("every act at least 120 s", min(act_secs) >= 120, act_secs)
    # render
    chk("render exists", os.path.exists(out), out)
    for x in rep["units"]:
        if abs(x["dur"] - x["expected"]) > 0.1:
            chk(f"unit {x['i']} length", False, f"{x['dur']} vs {x['expected']}")
    total = sum(x["dur"] for x in rep["units"])
    d = dur(out)
    chk("render length = sum of units", abs(d - total) < 0.3, f"{d:.2f} vs {total:.2f}")
    expect_ep = ep_dur - sum(r[1] - r[0] for r in spec.get("removed_from_episode", []))
    got_ep = sum(x["dur"] for x in rep["units"] if x["kind"] == "ACT")
    chk("no episode content lost", abs(got_ep - expect_ep) < 0.3, f"{got_ep:.2f} vs {expect_ep:.2f}")
    v, a = dur(out, "v:0"), dur(out, "a:0")
    chk("A/V in sync (< 0.1 s)", abs(v - a) < 0.1, f"v {v:.3f} a {a:.3f}")
    bd = sh(["ffmpeg", "-hide_banner", "-i", out, "-vf", "blackdetect=d=1.5:pic_th=0.995", "-an", "-f", "null", "-"]).stderr
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", bd)
    chk("no black gap over 1.5 s", not blacks, blacks[:5])
    # provenance by content hash, never file times (a git checkout rewrites every mtime)
    sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
    chk("render is the one the report describes (sha256)", rep.get("sha256") == sha(out), rep.get("output"))
    chk("render built from this clock and builder (sha256)",
        rep.get("clock_sha256") == sha(os.path.join(HERE, "clock.json"))
        and rep.get("builder_sha256") == sha(os.path.join(HERE, "build_broadcast.py")), "")
    stale = [x["src"] for x in rep["units"]
             if x.get("src_sha256") != sha(os.path.normpath(os.path.join(HERE, x["src"])))]
    chk("every unit built from its current source file (sha256)", not stale, stale[:5])
    ok = all(c["pass"] for c in checks)
    json.dump({"pass": ok, "episode_integrated_lufs_unmastered": rep["episode_integrated_lufs_unmastered"],
               "checks": checks}, open(os.path.join(HERE, "gate_report.json"), "w"), indent=1)
    for c in checks:
        print(("PASS " if c["pass"] else "FAIL ") + c["check"] + ("" if c["pass"] else f"  [{c['detail']}]"))
    print(f"GATE {'PASS' if ok else 'FAIL'} {sum(c['pass'] for c in checks)}/{len(checks)}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
