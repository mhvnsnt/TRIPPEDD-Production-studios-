# The target frame, under a name no publish can rotate

`TARGET_20260912_8of8_03_WIDE_mouth.png` is the 2026-09-12 frame that scored **8 of 8** physical
checks — the one the owner photographed and sent back, with a clean lip opening, a smooth maroon
cavity, no shards, no sheet and no torn rim.

**It is kept under this fixed name because `03_WIDE_mouth.png` is a ROTATING slot.** Every
`publish_evidence.py` run moves the current frames to `prev/` and writes new ones into the plain
names, which is correct behaviour and why nothing is ever lost — but it means a document that cites
`docs/evidence/mouth/03_WIDE_mouth.png` as "the target" silently starts citing the newest render
instead. That happened on 2026-12-06: today's 7-of-8 render took the slot.

    sha256 d7d712dc…   TARGET_20260912_8of8_03_WIDE_mouth.png   the 8-of-8 target
    sha256 aa4dc99d…   03_WIDE_mouth.png                        2026-12-06, 7 of 8

The target's only defect was peg-like teeth, which have since been fixed — so **do not revert to
it.** Owner, verbatim:

> *"it didn't have any gums. It didn't have any mouth sock… the teeth shapes weren't realistic… But
> you see the mouth opening was perfect, and there was no shards from the inner skin or the tears or
> triangles, none of that. That's the shit you need to fix, but you need to fix it **ON TOP OF OUR
> BETTER WORK**."*

Keep the gums, the sock, the improved teeth and the sheared carve. Fix the opening and the shards.
A known-good reference stays immutable; that is this file's whole job.
