# EP01 THE WALK — broadcast cut, smaller encode (2026-12-20)

Mars approved rebuilding the broadcast cut and landing a smaller encode.
The rebuilt file is 51,440,845 bytes — over the GitHub API blob upload
limit (422 "input was too large" at both 81.8 MB and 51.4 MB), so it is
landed here in two parts. Join them to get the exact file:

```bash
cat EP01-THE-WALK-broadcast-854x480-small-20261220.mp4.part01 \
    EP01-THE-WALK-broadcast-854x480-small-20261220.mp4.part02 \
  > EP01-THE-WALK-broadcast-854x480-small-20261220.mp4
sha256sum EP01-THE-WALK-broadcast-854x480-small-20261220.mp4
# expect d583766576bcb5b7b1393b6962f122583eacac5251d958a0085901ecb8100715
```

- Duration 1421.400 s (23:41.4), 854x480, 30 fps, H.264 + AAC 48 kHz
  stereo, A/V delta 0.023 s, size 51440845 bytes
- Order: network ID, Act 1, pod 1 (Cape Jones / Wizard Gang), Act 2,
  pod 2 (Damn Shit's Wild / God Molecule), Act 3, pod 3 (Goodville
  dino story / In the Bushes / Smoke & Mirrors), Act 4 (Joe, TV,
  Clothed and Confused, Smoking), The Bastard tag, network outro.
  Bumps out/in around every pod, per broadcast/clock.json.
- Act trims from finished-review-FIXED: 0-205.533, 205.533-710.467,
  710.467-950.5, 971.533-end. Old in-episode pod replaced by pod 3.
- Verified before landing: 20/20 units in clock order, 17/17 sample
  frames correct and clean (no added labels), no black gap over 1.5 s.
- Note: total is 1421.40 s vs the old clock report's 1421.857 s
  because the current Cape promo in the repo runs 19.3 s.
- A single-file landing still needs a git push from a clone (the API
  route caps below this size); the parts above are byte-exact.
