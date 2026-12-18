#!/bin/bash
# Pull the God Molecule Tripo statues (Mars head, Kevin) from the God Molecule repo into $1.
# Kevin ships meshopt-compressed, which Blender 4.0's glTF importer cannot read, so it is
# decoded with gltf-transform + meshoptimizer (npm; see decode_meshopt.mjs).
set -e; OUT=${1:-/home/claude/gm}; mkdir -p "$OUT"
R=https://github.com/mhvnsnt/god-molecule-show-studio
TMP=$(mktemp -d); git clone -q --filter=blob:none --no-checkout --depth 1 $R "$TMP/gm"
git -C "$TMP/gm" show HEAD:tools/character/Marshead_Tripo_63779a1f.glb > "$OUT/marshead.glb"
git -C "$TMP/gm" show HEAD:assets/characters/kevin/source/kevin_tripo_A1.glb > "$OUT/kevin.glb"
node "$(dirname "$0")/decode_meshopt.mjs" "$OUT/kevin.glb" "$OUT/kevin_plain.glb"
sha256sum "$OUT"/*.glb
