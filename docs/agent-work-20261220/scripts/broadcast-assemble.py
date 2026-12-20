#!/usr/bin/env python3
# Own assembly script: normalize 20 units to 854x480/30fps/AAC48k stereo, concat.
import subprocess, sys
HOME_SRC = "/home/hatch/workspace/repo-inventory/broadcast-rebuild-20261220/work2/src"
TMP_SRC = "/tmp/broadcast-rebuild-20261220/src2"
EP = f"{HOME_SRC}/EP01-THE-WALK-finished-review-FIXED.mp4"
# (file, trim_start or None, trim_end or None, unit_duration)
UNITS = [
    (f"{HOME_SRC}/card-trippedd-network.mp4", None, None, 8.0),
    (EP, 0.0, 205.533, 205.533),
    (f"{HOME_SRC}/card-black-wbrb.mp4", None, None, 6.0),
    (f"{HOME_SRC}/cape-jones-immortal-qombat-promo.mp4", None, None, 19.3),
    (f"{HOME_SRC}/wizard-gang-promo.mp4", None, None, 16.3),
    (f"{HOME_SRC}/card-black-still-stay.mp4", None, None, 5.0),
    (EP, 205.533, 710.467, 504.934),
    (f"{HOME_SRC}/card-well-be-right-back.mp4", None, None, 6.0),
    (f"{TMP_SRC}/damn-shits-wild-promo.mp4", None, None, 17.8),
    (f"{TMP_SRC}/god-molecule-promo.mp4", None, None, 14.0),
    (f"{TMP_SRC}/card-stay-trippedd.mp4", None, None, 6.0),
    (EP, 710.467, 950.5, 239.967),
    (f"{HOME_SRC}/card-black-wbrb.mp4", None, None, 6.0),
    (f"{TMP_SRC}/goodville-segment.mp4", None, None, 15.0),
    (f"{TMP_SRC}/in-the-bushes-promo.mp4", None, None, 17.0),
    (f"{TMP_SRC}/smoke-and-mirrors-promo.mp4", None, None, 16.0),
    (f"{TMP_SRC}/card-black-stay-trippedd.mp4", None, None, 6.0),
    (EP, 971.533, 1265.368, 293.835),
    (f"{TMP_SRC}/the-bastard-promo.mp4", None, None, 13.6),
    (f"{TMP_SRC}/card-black-still-trippedd.mp4", None, None, 5.0),
]
print("units", len(UNITS), "expected total", sum(u[3] for u in UNITS), flush=True)
out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/broadcast-rebuild-20261220/EP01-THE-WALK-broadcast-854x480-small-20261220.mp4"
crf = sys.argv[2] if len(sys.argv) > 2 else "29"
cmd = ["ffmpeg", "-y", "-v", "error", "-stats"]
for f, s, e, d in UNITS:
    cmd += ["-i", f]
filters = []
for i, (f, s, e, d) in enumerate(UNITS):
    vtrim = f"trim=start={s}:end={e},setpts=PTS-STARTPTS," if s is not None else ""
    atrim = f"atrim=start={s}:end={e},asetpts=PTS-STARTPTS," if s is not None else ""
    filters.append(f"[{i}:v]{vtrim}scale=854:480:flags=lanczos,fps=30,setsar=1,format=yuv420p[v{i}]")
    filters.append(f"[{i}:a]{atrim}aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,apad,atrim=0:{d},asetpts=PTS-STARTPTS[a{i}]")
concat_in = "".join(f"[v{i}][a{i}]" for i in range(len(UNITS)))
filters.append(f"{concat_in}concat=n={len(UNITS)}:v=1:a=1[vout][aout]")
cmd += ["-filter_complex", ";".join(filters), "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", crf, "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "96k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", out]
print("running ffmpeg crf", crf, "->", out, flush=True)
r = subprocess.run(cmd)
print("ffmpeg exit", r.returncode, flush=True)
sys.exit(r.returncode)
