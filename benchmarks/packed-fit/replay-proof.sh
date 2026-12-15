#!/usr/bin/env bash
# Replay the proof against this checkout, without the NPZ or Python loader.
set -euo pipefail
cd "$(dirname "$0")"
project="$(cd ../../lean && pwd)"
export ELAN_TOOLCHAIN="$(cat "$project/lean-toolchain")"
unset LEAN_PATH
(cd "$project" && lake build Profiles.ControlFit Artifact.Coverage)
out="$(mktemp -d)"
trap 'rm -rf "$out"' EXIT
export LEAN_PATH="$project/.lake/build/lib/lean:$out"
lean -R . -o "$out/PackedFit.olean" PackedFit.lean
lean -DwarningAsError=true -R . -o "$out/FrameCodec.olean" FrameCodec.lean
leanchecker -v PackedFit FrameCodec
lean --stdin <<'LEAN'
import FrameCodec
#print axioms PackedFit.Codec.frame_roundtrip
#print axioms PackedFit.Codec.encode_injective
#print axioms PackedFit.Codec.check_encode
#print axioms PackedFit.Codec.encoded_ER01
LEAN
