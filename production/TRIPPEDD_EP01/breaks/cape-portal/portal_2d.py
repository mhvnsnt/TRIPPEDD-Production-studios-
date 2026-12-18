#!/usr/bin/env python3
"""CAPE JONES — the TV portal, 2D half (owner 2026-12-18 17:07 UTC):
"when they're in the world, before he flies into the TV, he's his 2D rig ... then when he
flies into the TV, he becomes the 3D ... like a transformation, like the Timmy Turner goes real".

Story source: western-heart docs/story/TV-PORTAL.md (portal_01_couch, portal_02_pull_in).
Everything drawn here is HIS 2D art, nothing generated, nothing 3D:
- Cape: the 2D rig of record, cape-jones `cape-jones-rig/sliced/` assembled by
  `production/2d-parking-lot/clean-rig-cut/render_clean_rig_cut.py:figure()`, which enforces
  `cape-jones-rig/2D-RIG-LAYER-ORDER.md` (cape back, legs, arms, pelvis, collar BEHIND torso, torso,
  belt, forearms/hands, neck, head). This script only feeds it poses; it never re-orders layers.
- Room: `cape-jones-rig/canonical-main-room-10-angles-20261101/canonical-main-room-approved-2d-20261101.png`.
- The CRT shows the Western Heart game itself (a frame of the Pantera fight proof), never the clay chain.

Usage: python3 portal_2d.py --cj <cape-jones checkout> --room <room png> --game <game mp4> --out <dir>
Poses on twos (12 drawings a second), 24 fps, 1280x720.
"""
import argparse, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

ap = argparse.ArgumentParser()
ap.add_argument("--cj", required=True); ap.add_argument("--room", required=True)
ap.add_argument("--game", required=True); ap.add_argument("--game-t", type=float, default=1.0)
ap.add_argument("--out", required=True); ap.add_argument("--only", default="")
A = ap.parse_args()
sys.path.insert(0, os.path.join(A.cj, "production", "2d-parking-lot", "clean-rig-cut"))
sys.argv = [sys.argv[0]]
import render_clean_rig_cut as R          # the 2D rig of record (layer order enforced inside figure())

W, H, FPS, NF = 1280, 720, 24, 96
K = W / 2048.0                                       # room plate is 2048x1152
room = Image.open(A.room).convert("RGBA").resize((W, H), Image.LANCZOS)
# CRT screen quad, measured on the plate (TL, TR, BR, BL), full-res px
QUAD = [(322, 655), (477, 637), (492, 752), (330, 770)]
Q = [(x * K, y * K) for x, y in QUAD]
TV_C = (sum(p[0] for p in Q) / 4, sum(p[1] for p in Q) / 4)
FEET = (760, 650)          # where his feet stand (plate px at 1280): mid floor, right of the TV
FIG_H = 300                # head-top to feet on the plate
FIG_TOP, FIG_FEET = 251, 1306   # measured alpha bbox of the rest figure on its 1100x1500 canvas


def smooth(t):
    t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)


def track(keys, f):
    if f <= keys[0][0]: return keys[0][1]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f <= f1: return v0 + (v1 - v0) * smooth((f - f0) / (f1 - f0))
    return keys[-1][1]


def game_frame():
    tmp = os.path.join(A.out, "_game.png")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(A.game_t), "-i", A.game,
                    "-frames:v", "1", tmp], check=True)
    return Image.open(tmp).convert("RGBA")


GAME = None


def screen_layer(f, glow):
    """The game on his CRT: perspective-mapped into the measured screen quad, scanlines, glow."""
    g = GAME.resize((320, 240), Image.LANCZOS)
    a = np.array(g).astype(np.float32)
    a[1::2, :, :3] *= 0.72                                                # scanlines
    flick = 1.0 + 0.08 * math.sin(f * 2.3) + 0.05 * math.sin(f * 7.1)
    a[..., :3] = np.clip(a[..., :3] * flick * (1 + 1.4 * glow) + 255 * glow * 0.6, 0, 255)
    g = Image.fromarray(a.astype(np.uint8))
    # map the 320x240 image onto the quad (PIL wants the inverse: output quad -> input)
    import numpy.linalg as la
    src = [(0, 0), (320, 0), (320, 240), (0, 240)]
    M = []; B = []
    for (x, y), (u, v) in zip(Q, src):
        M += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]; B += [u, v]
    coef = la.solve(np.array(M), np.array(B))
    lay = g.transform((W, H), Image.PERSPECTIVE, tuple(coef), Image.BICUBIC)
    mask = Image.new("L", (W, H), 0); ImageDraw.Draw(mask).polygon(Q, fill=255)
    lay.putalpha(ImageChops.multiply(lay.getchannel("A"), mask))
    return lay


def pose(f):
    """Story on twos: stands watching (1-28), crouches (28-40), springs up arms high (40-50),
    then flies (50-) with the cape streaming; legs together, arms forward."""
    br = 2.0 * math.sin(2 * math.pi * f / 46.0)
    crouch = track([(1, 0), (28, 0), (38, 1), (42, 1), (46, 0)], f)
    up = track([(1, 0), (40, 0), (48, 1)], f)
    p = dict(breath=br + 34 * crouch, eyes="white", mouth=None,
             upper_L=-6 + (-156) * up, fore_L=10 - 20 * up, upper_R=7 + 153 * up, fore_R=-9 + 19 * up,
             thigh_L=-14 * crouch, shin_L=24 * crouch, thigh_R=14 * crouch, shin_R=-24 * crouch,
             cape_sweep=0.02 * math.sin(f / 4.0), cape_flare=0.06 + 0.35 * up,
             cape_lift=0.05 + 0.35 * up - 0.25 * track([(1, 0), (50, 0), (58, 1)], f))
    if f >= 50:                                           # streaming in flight
        p["cape_sweep"] = 0.10 * math.sin(f / 2.2)
        p["cape_flare"] = 0.25 + 0.08 * math.sin(f / 3.0)
    p["head_x"] = track([(1, 0), (10, -7), (28, -7)], f)  # he looks toward the TV
    return p


def figure_on_plate(f):
    fig = R.figure(pose(f))
    fig = fig.crop((180, 120, 920, 1420))                 # canvas window around the body + raised arms
    top, feet = FIG_TOP - 120, FIG_FEET - 120
    k0 = FIG_H / (feet - top)
    fly = track([(1, 0), (50, 0), (84, 1)], f)            # 0 on the floor, 1 inside the screen
    hop = track([(1, 0), (40, 0), (50, 1)], f)
    # rotate to horizontal (head leading toward the TV, screen-left) as he takes off
    ang = 78 * track([(1, 0), (48, 0), (60, 1)], f)
    k = k0 * (1 - 0.94 * fly ** 1.6)                      # shrinks into the screen
    fg = fig.resize((max(1, int(fig.size[0] * k)), max(1, int(fig.size[1] * k))), Image.LANCZOS)
    fg = fg.rotate(ang, expand=True, resample=Image.BICUBIC)
    # path: feet -> a lift above the floor -> arc into the screen centre
    sx, sy = FEET[0], FEET[1] - FIG_H / 2
    lift = (sx - 30, sy - 120)
    t = fly
    bx = (1 - t) ** 2 * sx + 2 * (1 - t) * t * lift[0] + t * t * TV_C[0]
    by = (1 - t) ** 2 * (sy - 70 * hop) + 2 * (1 - t) * t * lift[1] + t * t * TV_C[1]
    return fg, (bx - fg.size[0] / 2, by - fg.size[1] / 2), fly


def render(f):
    glow = track([(1, 0.05), (30, 0.25), (50, 0.5), (80, 0.8), (88, 3.0)], f)
    frame = room.copy()
    # CRT light spilling on the wall and floor
    spill = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(spill).ellipse((TV_C[0] - 260, TV_C[1] - 200, TV_C[0] + 260, TV_C[1] + 200),
                                  fill=(150, 170, 255, int(min(255, 70 * glow))))
    frame.alpha_composite(spill.filter(ImageFilter.GaussianBlur(70)))
    frame.alpha_composite(screen_layer(f, min(glow, 1.2)))
    fg, (x, y), fly = figure_on_plate(f)
    if fly > 0.02:                                        # afterglow trail (cape-jones teleportation afterglow look)
        for i, back in enumerate((6, 4, 2)):
            g2, (x2, y2), _ = figure_on_plate(max(1, f - back))
            ghost = np.array(g2).astype(np.float32)
            ghost[..., :3] = ghost[..., :3] * 0.3 + np.array([190, 120, 255]) * 0.7
            ghost[..., 3] *= 0.22 * (i + 1) / 3
            frame.alpha_composite(Image.fromarray(ghost.astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)),
                                  (int(x2), int(y2)))
    if fly < 0.985:
        frame.alpha_composite(fg, (int(x), int(y)))
    # contact shadow while he stands
    if fly < 0.05:
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((FEET[0] - 70, FEET[1] - 10, FEET[0] + 70, FEET[1] + 12), fill=(40, 10, 50, 90))
        frame.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    # the pull: white CRT bloom swallows the frame at the end
    wf = track([(1, 0), (82, 0), (92, 1)], f)
    if wf > 0:
        bloom = Image.new("RGBA", (W, H), (235, 240, 255, int(255 * wf)))
        frame.alpha_composite(bloom)
    return frame.convert("RGB")


def main():
    global GAME
    os.makedirs(A.out, exist_ok=True)
    GAME = game_frame()
    frames = [int(x) for x in A.only.split(",")] if A.only else range(1, NF + 1)
    for f in frames:
        draw = f - (f - 1) % 2                            # on twos
        render(draw).save(os.path.join(A.out, "portal2d_%04d.png" % f))
    print("PORTAL_2D", len(list(frames)), "frames ->", A.out)


if __name__ == "__main__":
    main()
