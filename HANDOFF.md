# HANDOFF — TRIPPEDD-Production-studios-

**Last updated: 2026-11-22 (America/New_York).**
**Repo:** `mhvnsnt/TRIPPEDD-Production-studios-` (PUBLIC, ~6.9 GB), default branch `main`.
**Purpose of this file:** any agent that picks up work here reads this FIRST, then the linked docs. It states what we've done, where we're at, and what we're working toward — so the owner can say "go to this repo, pick up the work" and you just know. Update this file in the same PR whenever the state changes (add, don't delete).

## 1. What this repo is

TRIPPEDD Production Studios — the production home repo for the owner's show TRIPPEDD. It holds production work, pipeline tools, the Toon Boom recovery material (`toonboom-re/`), the AI body-replacement tooling (`ai-body-replace/`), docs, and the industry EPS renders. TRIPPEDD is the owner's show; this repo is where its production lives. Big repo (~6.9 GB) — work in the repo, stage big files via releases, never stage multi-GB workdirs on local disk.

## 2. Where we're at

### DONE
- **Wizard Gang Phase 3 pipeline work (2026-11-15):** Phase 3(i) wizard-rig-proof pack wiring doc + pack index (#310); Phase 3a docs — publish QC gate + page visuals pointers (#311); Phase 3(a)2 — Cape Jones pipeline scripts adapted to Wizard Gang (#312).
- **Working method statement (2026-10-27):** `WORKING-METHOD.md` landed.
- **Anti-clobber laws (2026-10-17):** in `AGENTS.md` (owner law, after the DXMMII 54k-file wipe).
- **Releases:** `ep01-v2-2026-10-15` — EP01 THE WALK v2 (LOTI splice), DRAFT; `wg-small-files-20261017`; `industry-eps-renders-2026-10-30` — Industry EPS renders: Cow & Chicken, Dexter's Lab, KND, Teen Titans.

### IN PROGRESS
- **Open PRs:** #271 (add full Johnny Bravo production files to animation-study); #272 (docs: land render-orientation method + tpose render tools); #273 and #274 (anti-clobber law — the same law filed twice); #313 (PRE-MADE PARTS FIRST rule to `AGENTS.md`). Next step: land or close these, starting with the duplicate-law pair.
- **Wizard Gang Phase 3 thread** is the live work — Cape Jones pipeline scripts adapted to Wizard Gang, QC gate docs landed.

### BLOCKED
- Nothing hard-blocked. The duplicate anti-clobber PRs (#273 vs #274) need a pick, not more work.

## 3. What we're working toward

TRIPPEDD EP01 finished and shipping, and the studio pipeline feeding Wizard Gang and the other shows. Bar for done: shots land with media proof; pipeline scripts are reused across shows, never rebuilt per show; the EP01 v2 cut (THE WALK) moves from DRAFT release to a finished, owner-approved cut.

## 4. Standing rules that apply here

- **Branch → PR → merge, always.** Never push to main directly. Add-only, zero-conflict PRs, no force pushes.
- **Checkpoint-and-save law:** CHECKPOINT.md first, update after every step; the repo is the save; resume, never restart.
- **No-temp-storage law:** nothing in /tmp or any wipeable location, ever. Everything goes straight into the repo or a durable folder the second it exists.
- **Real-source-only:** every part comes from the actual source code and files, wired up fully. No hand-tooled lookalikes, no fake panels.
- **Pre-made parts first:** use existing parts/kits before building anything new (rule landing via PR #313).
- **Anti-clobber / no-data-loss:** never wipe or overwrite another lane's work.
- **No-gaps / solve-it law:** a gap or block is never the end of the work — route-switch until it's done or every reasonable route is exhausted with exact errors recorded.

## 5. Key files and paths

| What | Where |
|---|---|
| Agent rules (read first) | `AGENTS.md`, `WORKING-METHOD.md` |
| Production work | `production/` |
| Tools | `tools/` |
| Docs | `docs/` |
| Toon Boom recovery | `toonboom-re/` |
| AI body replacement | `ai-body-replace/` |
| Releases | `ep01-v2-2026-10-15` (EP01 THE WALK v2, DRAFT), `industry-eps-renders-2026-10-30`, `wg-small-files-20261017` |

## 6. Open decisions needing the owner

- **#273 vs #274:** the same anti-clobber law filed twice — which one lands. A lead can pick.
- **#271 Johnny Bravo production files:** scope of what lands in animation-study — his call if the scope grows past the PR.
- **EP01 v2 DRAFT release:** when THE WALK v2 is finished and owner-approved, not before.

## 7. How to pick up

1. Read this HANDOFF.md first, then `AGENTS.md` and `WORKING-METHOD.md`.
2. Check the five open PRs (#271, #272, #273, #274, #313) before starting anything.
3. Resume from the stated next step — never restart, never re-derive finished work.
4. Land work branch → PR → merge, add-only. Stage finished work to the repo as it lands; big files go via releases, never as local-disk staging.
5. Update this HANDOFF.md in the same PR when the state changes. Verify with your own eyes before claiming anything done.

<!-- STANDING-RULES-2026-12-16 -->
## Standing rules (owner, 2026-12-16 — correct by default, never make him repeat these)

- 2D IS 2D, 3D IS 3D LAW (user, 2026-12-16): across all show/cartoon/anime repos, 2D and 3D versions stay separate unless he merges them. Some shows are 2D-only, some 3D-only, some (e.g. Cape Jones) have both. 2D means real 2D animation: drawings, Grease Pencil rigs, generated images/frames and video made the 2D way. 3D means real 3D models/rigs animated the 3D way. Never present 3D from a flat angle or 2.5D as the 2D version, and never present 2D/2.5D as the 3D version. Higgsfield/Kling 4.5/Wan/GPT-6.3 Astra (reel 2026-12-16) get researched, pulled in and wired into all show/cartoon/anime repos under this law: generated video is a 2D-route tool (panels/frames to shots, Grease Pencil cleanup/rigs) and, for 3D shows, previz/reference/inserts only; final 3D stays real 3D rigs in Godot/Blender.

- FINISH FIRST LAW (user, 2026-12-16, all games/shows/everything): agents keep building pipelines, tests, inventories and fixes around the work instead of finishing anything; an animator/studio would have finished Episode 1 by now, AI is supposed to help not hinder, and he has nothing finished to show. From now on every project drives ONE locked-scope finished thing first (rough cut episode, playable match/build) with draft-first proof he can watch/play, polish after. No new pipeline/inventory/perfection lane may jump ahead of the finishable deliverable; reports lead with the finished/watchable/playable thing or exactly what blocks it.

- READY BEFORE CREDITS (user, 2026-12-16): never spend generation credits/money until everything is ready first (script locked, model sheets, start/end frames, prompts, voice, edit timeline) and shown to him; jumping the gun and spending to do it wrong is the failure he keeps catching. Prefer free top-level routes that do as good or better (open weights, daily free tiers) before paid credits.

- ACCOUNTS/TOOLS WIRED INTO REPOS (user, 2026-12-16): everything that can go into show/game work (tools, accounts he authorises, credit routes, top industry-standard method) gets wired directly inside the repos as a non-secret registry/pipeline pack, so he never has to repeat "go get this, go use this, find the best way" to agents again. He has Google AI Pro Flow credits, including a second Google account Marquise Whitaker Gmail account with way more Flow/Veo credits; Higgsfield free account holds 10 welcome credits untouched. No passwords/credential values in repos, ever; saved logins stay in Secure Vault, agent clicks Google/account/Continue.

- CORRECT BY DEFAULT (user, 2026-12-16): work should be done so correct that all he has to do is come in with new ideas. He should not still be repeating something said three months ago a hundred times a day. Every standing rule is applied without being re-asked, checked against the repos/memory/registry before acting and before reporting; if he has to repeat a rule, that is an agent failure to record and fix permanently, not a new instruction.

Tools/accounts registry: docs/higgsfield-anime-pipeline/TOOLS_AND_ACCOUNTS.md in show repos (Flow Pro primary incl. Marquise Whitaker Gmail Pro pool, Higgsfield free 10cr held). Anti-slop: locked model sheets, storyboard start/end frames, Frames-to-Video + Ingredients, one action per short shot, draft-select-retake, Grease Pencil cleanup, edit/sound/captions; never one-prompt text-to-video as finished shot.
<!-- /STANDING-RULES-2026-12-16 -->

## 2026-12-18: network promos (EP01 breaks)
`production/TRIPPEDD_EP01/breaks/`: `python3 build_promo.py promos/*.json` then `python3 gate_promos.py` (must say GATE PASS).
Seven promos (Wizard Gang, Damn Shit's Wild, Cape Jones / Immortal Qombat in the Concrete Dragon slot, God Molecule,
Smoke & Mirrors, In the Bushes, The Bastard). Read `PROMO-STANDARD.md` for the laws and honest state of each.
Next: place them into the EP01 break clock with out-bump/return cards; Cape+Pantera in one shot once Cape's fight rig exists.

## 2026-12-18 (evening): break clock + In the Bushes found
**Owner's standing rule, 17:10 UTC:** document everything every turn (his words and ours verbatim, every
step, tool and % progress) and merge cleanly to main so any agent can resume. Verbatim log:
`docs/production-conversations/2026/2026-12/2026-12-14-finish-the-walk.md`.

- **Broadcast version of EP01:** `production/TRIPPEDD_EP01/broadcast/` (read its README). `python3 build_broadcast.py`
  then `python3 gate_broadcast.py` (must say GATE PASS). 23:38 with network ID, 4 acts, 3 pods, Bastard tag, ID.
- **In the Bushes:** Tynesha's (author `teezzyyp`, *inferred* to be her) opening pipeline lived only on branch
  `in-bushes-opening-assets`; it is now on main under `show/in-the-bushes/`. One indent fix let it render:
  `production/IN_THE_BUSHES/EP01/segments/in-the-bushes-ep01-origin-opening-v2.mp4` (37 s, no audio).
  Her own validators still fail (v4 sequence id mismatch; pose interpolation test) — fix them, don't weaken them.
  Her CI workflow is parked as `show/in-the-bushes/tools/in-the-bushes-render.workflow.yml.txt` until they pass.
- **Gates use sha256, not mtimes.** Every promo has `out/<id>-promo.build.json`; rebuild a promo after touching its
  spec or `build_promo.py`, then rebuild the broadcast (its report hashes every unit source).
- **Next, in order:** Cape 2D (world) → flies into TV → 3D vs Pantera, with a full-skeleton cloth-cape fight rig;
  Smoke & Mirrors and God Molecule real-time atmosphere footage (no HUD); fresh Bastard cuts from repo art; trip
  effects; Cape inserts in transitions; Joe motion; network ID + Block Burner/font ads; colour/sound/master tooling
  wired but not run. Smoke & Mirrors *game* work lives in the owner's smoke-and-mirrors channel, not here.
