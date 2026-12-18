# Promo standard (TRIPPEDD network promos for our other shows)

Owner, 2026-12-18 (verbatim, in `docs/production-conversations/2026/2026-12/2026-12-14-finish-the-walk.md`):
promos for Wizard Gang, Damn Shit's Wild, God Molecule, In the Bushes, Smoke & Mirrors, The Bastard,
and a Cape Jones promo **in place of Concrete Dragon**: "Cape Jones going into the Western Heart world
... his episode against Pantera."

## How a promo is made
1. Find the show's real material in our repos (never invent footage). `sources/SOURCES.md` lists where each came from.
   Material that lived only in another repo is copied into `sources/<show>/` so every agent can rebuild (OWNER LAW #6).
2. Write `promos/<show>.json`: shots (video, still push-in, handmade flipbook, mid card), audio bed, title + tag.
3. `python3 build_promo.py promos/<show>.json` → `out/<show>-promo.mp4` + `out/<show>-promo-sheet.png`.
   Each shot becomes its own 1280x720 30 fps clip; hard cuts; white two-frame flash where marked;
   TRIPPEDD bug over everything; black network end card (title / tag / TRIPPEDD); audio normalised to -24 LUFS.
4. `python3 gate_promos.py` must print `GATE PASS`. Watch the whole promo as a sequence (OWNER LAW #4), not one still.

## Show laws the promos keep
| show | law |
|---|---|
| Cape Jones | Immortal Qombat picture comes from the Western Heart game, never the clay chain proof. **Never put Western Heart, Alisa or Tekken on screen.** |
| Damn Shit's Wild | the animatic's TEMP VO is never used; picture only, with a licensed bed |
| Smoke & Mirrors | voiceless, first person, dark |
| In the Bushes | keep it handmade: his own drawings, held, no polish |
| The Bastard | if Bannon can say it without talking, he should: no dialogue |

## The gate (`gate_promos.py`, 15 checks per promo)
sources all in the repo · no /tmp sources · no forbidden name on screen · no TEMP/TTS/placeholder audio ·
CC-BY music carries a credit (written to CREDITS.md) · has an audio bed · render newer than spec and builder ·
12–20 s · 1280x720 30 fps · audio present · -24 LUFS ±2 · true peak ≤ -1 dBTP ·
nothing frozen over 1 s before the end card · ends on the black card · proof sheet newer than render.

Proven both ways: all 7 PASS; a spec with "WESTERN HEART" in the title, the TEMP animatic as music and a
missing source FAILS 4 checks and exits 1. **Raising the bar only adds checks.**

## Honest state of each promo (2026-12-18)
- Wizard Gang, Damn Shit's Wild: cut from real episode / animatic picture. Ready.
- Cape Jones: Cape's 2D show (dance, hallway parody), the Immortal Qombat title, and Pantera's real Western Heart
  game fights. **Cape and Pantera are never in one shot yet**: the paired fight needs Cape on his 3D fight rig with
  his moveset (open in cape-jones `docs/SHOW-PRODUCTION-STATUS.md` §3b). When that exists, swap it in.
- God Molecule: Mars's face performance renders. Ready as a teaser.
- Smoke & Mirrors: the game's own reference frames, cropped out of phone screenshots (`sources/smoke-and-mirrors/crop_refs.py`).
- In the Bushes: his own character drawings; Mr. Gold's six drawings play as a flipbook. No cut existed in any repo (searched main repo, list of every repo with "bush": none).
- The Bastard: **no Bastard footage exists anywhere** (searched the-bastard repo: docs only; Bannon-game: wrestling-ring proofs, wrong tone).
  Built from the existing terminal-tag art (`scripts/build-bastard-tag-2d.ts` SVG) with a made-here storm. A first-appearance teaser, not a cut of footage.
