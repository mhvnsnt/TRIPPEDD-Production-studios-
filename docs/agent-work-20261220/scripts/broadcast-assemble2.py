#!/usr/bin/env python3
import os, subprocess, sys
HOME_SRC="/home/hatch/workspace/repo-inventory/broadcast-rebuild-20261220/work2/src"
TMP_SRC="/tmp/broadcast-rebuild-20261220/src2"
EP=f"{HOME_SRC}/EP01-THE-WALK-finished-review-FIXED.mp4"
UNITS=[
 (f"{HOME_SRC}/card-trippedd-network.mp4",None,8.0),
 (EP,0.0,205.533),
 (f"{HOME_SRC}/card-black-wbrb.mp4",None,6.0),
 (f"{HOME_SRC}/cape-jones-immortal-qombat-promo.mp4",None,19.3),
 (f"{HOME_SRC}/wizard-gang-promo.mp4",None,16.3),
 (f"{HOME_SRC}/card-black-still-stay.mp4",None,5.0),
 (EP,205.533,504.934),
 (f"{HOME_SRC}/card-well-be-right-back.mp4",None,6.0),
 (f"{TMP_SRC}/damn-shits-wild-promo.mp4",None,17.8),
 (f"{TMP_SRC}/god-molecule-promo.mp4",None,14.0),
 (f"{TMP_SRC}/card-stay-trippedd.mp4",None,6.0),
 (EP,710.467,239.967),
 (f"{HOME_SRC}/card-black-wbrb.mp4",None,6.0),
 (f"{TMP_SRC}/goodville-segment.mp4",None,15.0),
 (f"{TMP_SRC}/in-the-bushes-promo.mp4",None,17.0),
 (f"{TMP_SRC}/smoke-and-mirrors-promo.mp4",None,16.0),
 (f"{TMP_SRC}/card-black-stay-trippedd.mp4",None,6.0),
 (EP,971.533,293.835),
 (f"{TMP_SRC}/the-bastard-promo.mp4",None,13.6),
 (f"{TMP_SRC}/card-black-still-trippedd.mp4",None,5.0),
]
SEG="/tmp/broadcast-rebuild-20261220/segs"
os.makedirs(SEG,exist_ok=True)
print("units",len(UNITS),"total",sum(u[2] for u in UNITS),flush=True)
for i,(f,ss,dur) in enumerate(UNITS):
    out=f"{SEG}/unit{i:02d}.mp4"
    if os.path.exists(out) and os.path.getsize(out)>10000:
        print(i,"exists",os.path.getsize(out),flush=True); continue
    cmd=["ffmpeg","-y","-v","error"]
    if ss is not None: cmd+=["-ss",str(ss)]
    cmd+=["-t",str(dur),"-i",f,
      "-vf","scale=854:480:flags=bilinear,fps=30,setsar=1,format=yuv420p",
      "-af",f"aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,apad,atrim=0:{dur}",
      "-c:v","libx264","-preset","veryfast","-crf","30","-maxrate","450k","-bufsize","900k",
      "-c:a","aac","-b:a","96k","-ar","48000","-ac","2","-video_track_timescale","30000",out]
    print(i,os.path.basename(f),ss,dur,flush=True)
    r=subprocess.run(cmd)
    print(i,"exit",r.returncode,os.path.getsize(out) if os.path.exists(out) else 0,flush=True)
    if r.returncode: sys.exit(r.returncode)
with open(f"{SEG}/list.txt","w") as fh:
    for i in range(len(UNITS)): fh.write(f"file 'unit{i:02d}.mp4'\n")
out="/tmp/broadcast-rebuild-20261220/EP01-THE-WALK-broadcast-854x480-small-20261220.mp4"
r=subprocess.run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",f"{SEG}/list.txt","-c","copy","-movflags","+faststart",out])
print("concat exit",r.returncode,os.path.getsize(out) if os.path.exists(out) else 0,flush=True)
sys.exit(r.returncode)
