#!/usr/bin/env python3
"""Assemble the EP01 broadcast version from clock.json.

Every unit (network ID, act, bump, promo, tag) is re-encoded to identical
parameters, then joined with the ffmpeg concat demuxer + stream copy, the same
method as the finished cut. Episode audio is NOT loudness-normalised here: the
mix/master pass is deliberately not run yet (owner, 2026-12-18). Inserted units
are already -24 LUFS. The measured episode loudness is written to the report so
the master pass has a number to start from.

Usage: python3 build_broadcast.py [clock.json] [--res 854x480]
"""
import hashlib, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        sys.exit("FAILED: " + " ".join(cmd) + "\n" + p.stderr[-2000:])
    return p


def dur(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "csv=p=0", path]).stdout.strip())


def main():
    args = sys.argv[1:]
    spec_path = os.path.join(HERE, args[0] if args and not args[0].startswith("--") else "clock.json")
    spec = json.load(open(spec_path))
    w, h, fps = spec["w"], spec["h"], spec["fps"]
    if "--res" in args:
        w, h = map(int, args[args.index("--res") + 1].split("x"))
    ep = os.path.normpath(os.path.join(HERE, spec["episode"]))
    ep_dur = dur(ep)
    work = os.path.join(HERE, "work")
    os.makedirs(work, exist_ok=True)
    vf = (f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
          f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps={fps},format=yuv420p")
    enc = ["-c:v", "libx264", "-preset", "medium", "-crf", "27", "-pix_fmt", "yuv420p",
           "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    pieces, log, t = [], [], 0.0
    for i, u in enumerate(spec["units"]):
        out = os.path.join(work, f"{i:02d}_{u['kind']}.mp4")
        if u["kind"] == "ACT":
            a, b = u["from"], u["to"] if u["to"] is not None else ep_dur
            # -ss/-t BEFORE -i: they bind to the episode input. (A -t after -i binds to
            # the NEXT input, the silent audio, and the act then runs to the end of the
            # episode. That bug produced a 55-minute first build on 2026-12-18.)
            inp = ["-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", ep]
            want = b - a
            src = spec["episode"]
        else:
            src = u["src"]
            inp = ["-i", os.path.normpath(os.path.join(HERE, src))]
            want = dur(os.path.normpath(os.path.join(HERE, src)))
        # every unit gets an audio track (silent if the source has none)
        cmd = ["ffmpeg", "-v", "error", "-y", *inp,
               "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
               "-filter_complex", f"[0:v]{vf}[v];[0:a][1:a]amix=inputs=2:duration=longest:normalize=0[a]",
               "-map", "[v]", "-map", "[a]", "-t", f"{want:.3f}", *enc, out]
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode:  # source with no audio stream
            cmd = ["ffmpeg", "-v", "error", "-y", *inp,
                   "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                   "-filter_complex", f"[0:v]{vf}[v]", "-map", "[v]", "-map", "1:a",
                   "-t", f"{want:.3f}", *enc, out]
            run(cmd)
        d = dur(out)
        if abs(d - want) > 0.1:
            sys.exit(f"unit {i} {u['kind']} came out {d:.3f}s, expected {want:.3f}s")
        log.append({"i": i, "kind": u["kind"], "src": src,
                    "src_sha256": hashlib.sha256(open(os.path.normpath(os.path.join(HERE, src)), "rb").read()).hexdigest(),
                    "expected": round(want, 3), "pod": u.get("pod"),
                    "label": u.get("label", u.get("promo_id", "")),
                    "start": round(t, 3), "dur": round(d, 3)})
        print(f"{i:02d} {u['kind']:9s} {t:8.2f} +{d:7.2f}  {log[-1]['label'] or src}")
        t += d
        pieces.append(out)
    lst = os.path.join(work, "concat.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in pieces)
    final = os.path.join(HERE, "out", f"{spec['id']}-{w}x{h}.mp4")
    os.makedirs(os.path.dirname(final), exist_ok=True)
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
         "-c", "copy", "-movflags", "+faststart", final])
    # loudness of the episode as-is, for the master pass (not applied)
    lufs = run(["ffmpeg", "-hide_banner", "-i", ep, "-af", "ebur128", "-f", "null", "-"]).stderr
    ep_lufs = [l for l in lufs.splitlines() if l.strip().startswith("I:")][-1].split()[1]
    sha = hashlib.sha256(open(final, "rb").read()).hexdigest()
    rep = {"output": os.path.relpath(final, HERE), "sha256": sha, "duration": round(dur(final), 3),
           "episode_source_duration": round(ep_dur, 3), "episode_integrated_lufs_unmastered": float(ep_lufs),
           "clock_sha256": hashlib.sha256(open(os.path.join(HERE, "clock.json"), "rb").read()).hexdigest(),
           "builder_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
           "units": log}
    json.dump(rep, open(os.path.join(HERE, "build_report.json"), "w"), indent=1)
    print(f"ok {rep['output']} {rep['duration']}s {sha[:12]} episode {ep_lufs} LUFS (unmastered)")


if __name__ == "__main__":
    main()
