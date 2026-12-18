# Segment: Dangly's dino story (15s) — layered, editable, voice synced

This is ONE project. Edit it in place. Do not rebuild it from scratch.

```
segment-dino-story/
  timeline.json   ← the whole edit: video layers (piece, frames, x/y/scale/rot) + audio tracks
  layers/         ← mask-cut character pieces (from ../clean-cutouts), one PNG per piece
  bg/             ← background plates
  audio/          ← Dangly voice (range A drunk, 16-bit copy of voices/dangly/dangly_range_A_drunk.wav)
  render.py       ← timeline.json → out/segment.mp4 (python3 + Pillow + ffmpeg)
  edit.html       ← phone-friendly editor: scrub frames, drag layers with a finger, change scale/frame ranges, play with voice, save timeline.json
  out/segment.mp4 ← current render (15.000s, 1280×720, 24fps, voice + 2 hits)
```

**On mobile:** open `edit.html` from GitHub Pages / any static host, or run `python3 -m http.server` in this folder on the box and open it on the phone. Save → upload `timeline.json` with the GitHub app → `python3 render.py`.

## Frame types (fixes "the frames were never right")
| Type | Frames | Pieces |
|---|---|---|
| FACE | 0–215 | `oldhead_head.png` over the GOODVILLE sign. The head wobbles on the voice (South Park Canadian nod) with a stepped push-in. |
| BEER_HOLD | 216–247, 281–311 | `amos-jr/body_full.png` (the folded arm holds the BEER can in front of the torso). No punch arm is on screen. |
| PUNCH | 248–280 | `torso_no_arm.png` + head patch from `body_full.png` (kills the ghost double-eyes) + `arm_punch.png` flipped, attached at the viewer-left shoulder, fist + can into the dino head. The dino gets knocked back on frame 252. |
| END | 312–359 | end card |

Only one arm state is ever on screen, so the beer-hold arm and the punch arm never double up.

## Voice
`voice_dangly` starts at 0.30s and runs about 6.9s across the FACE shot. To recast (Tyneshia's read, or range B or C), drop the file in `audio/`, change `src`, and keep `start_s`. The hits are at 10.42s and 11.08s, on the punch frames.

## Proof
- `proof_contact_sheet.png`: frames 30, 120, 230, 252, 270 and 330 from the render.
- `proof_BEFORE_old_punch_frames.png`: the old smart_frames_fixed f0250 and dino_punch_final. Look for the hard torso cut, the ghost face and the smears.
- `proof_punch_attached.png`: the punch arm attached at the shoulder.

## Round 2026-12-18 (finished per the postmortem, edited in place)
- **Lip flap:** `build_pieces.py` splits the jaw. It inpaints the painted mouth and cigarette off `oldhead_head.png` and lifts the cigarette into its own piece. Then the voice envelope picks closed (his own painted mouth), ooh, open or yell (kit `old-head/mouth_*`, scaled to this head). The cigarette rides the lower lip, so it never blinks out.
- **Dangly framing:** his jacket now runs off the bottom of frame. Before, it ended mid-frame on a hard edge.
- **Dino:** the tail was floating loose. It is now attached behind his back. The head is cut at the neck: the first punch (252) knocks him back, and the second (266) pops the head off in an arc that ends off screen by 300.
- **Punch:** wind-up 248-249, a smear on 250 and contact 251-252. The second wind-up runs 262-264, with a smear on 265 and contact on 266.
- **Gate:** `gate.py` must print `GATE PASS` before anyone says this segment is done. It fails on a placeholder voice, rectangle crops, doubled arm states, a missing lip flap, a missing anticipation or smear, a missing head pop, a stale render or a stale proof sheet. It was checked both ways: a regressed copy of the timeline fails 5 checks.
- Proof: `proof_contact_sheet.png` (frames 30-330) and `proof_checkerboard_edges.png` (every piece on a checkerboard).

## Known gaps (honest)
- The voice take is `dangly_range_A_drunk`, used as the default. It is still not machine-transcribed.
- The old-head BODY is still not used (its source is a ghost image). The FACE shot is head-and-shoulders only, which fits the shot.
- The inpainted jaw has a faint dark smudge where the cigarette crossed the jacket edge. You only see it while the mouth is open, under the cigarette.
