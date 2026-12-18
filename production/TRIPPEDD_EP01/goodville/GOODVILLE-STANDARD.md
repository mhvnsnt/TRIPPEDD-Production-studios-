# Goodville — the standard it cannot fall below (process + gate)

Written 2026-12-18 after the October regression (see GOODVILLE-POSTMORTEM.md).

## The process (how a Goodville cut is made)
1. **One project per segment, edited in place.** `segment-dino-story/` is the template: `timeline.json` (the whole edit), `layers/` (mask-cut pieces), `bg/`, `audio/`, `render.py`, `edit.html`.
2. **Pieces come from the kits and clean-cutouts, never regenerated.** New pieces are *derived* from existing ones by a script (`build_pieces.py`): jaw split, cigarette lift, kit mouths scaled to the head, dino head/torso split. Change the script and re-run it; never redraw by hand and never rebuild the folder.
3. **South Park cutout grammar:** held (stepped) keys, flaps driven by the voice envelope, moves on twos, one arm state on screen at a time, characters cropped by the frame edge rather than ending in mid-air.
4. **Real voice only.** Takes live in `voices/`; a segment copies one into `audio/`. No espeak, no TEMP.
5. `python3 build_pieces.py && python3 render.py && <make proof sheet> && python3 gate.py`
6. **Proof is pixels in the repo:** `proof_contact_sheet.png` (frames 30/60/120/230/249/250/252/266/272/284/300/330) and `proof_checkerboard_edges.png`. A "verified" claim without these is not verified.

## The gate (`segment-dino-story/gate.py`, exit 1 on any FAIL)
| Check | Why it exists |
|---|---|
| no placeholder voice, voice not silent | espeak TEMP voices shipped |
| cutout alpha on every character piece | rectangle crops patched with rectangle masks |
| one arm state per frame, every frame covered | arm states were confused |
| lip flap wired | the head talked with a frozen mouth |
| punch anticipation + smear, dino head detaches | postmortem steps 4-5 were never done |
| render length/audio, render newer than timeline | "verified ✓" on a render that never ran |
| proof sheet newer than render | proof from an older cut |

The gate was proven both ways on 2026-12-18. The real segment passes 19/19. A copy with a TEMP voice, no lip flap and no anticipation fails 5 checks.

**Any new Goodville segment copies `gate.py` and adds its own checks. Raising the bar adds a check; nothing removes one.**
