#!/bin/bash
# Networked source-level verification. The ordinary Cargo check stays offline.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
if [[ "$(uname -sm)" != 'Darwin arm64' ]]; then
    echo 'This bootstrap is pinned to Apple Silicon. See README.md for manual replay.' >&2
    exit 2
fi
if [[ -z "${WORKFLOW_SCRATCH_DIR:-}" && -x "$HOME/.local/bin/workflow-lifecycle" ]]; then
    exec "$HOME/.local/bin/workflow-lifecycle" run --purpose "Extract and prove Rust cam timing" -- "$here/verify-extraction.sh"
fi
umask 077
export PATH="$HOME/.elan/bin:$PATH"
toolroot=$(rustc --print sysroot)
command -v lake >/dev/null
scratch=$(mktemp -d "${WORKFLOW_SCRATCH_DIR:-${TMPDIR:-/tmp}}/timing.XXXXXXXX")
# A lifecycle lease owns everything in its scratch, including compiler downloads.
if [[ -z "${WORKFLOW_SCRATCH_DIR:-}" ]]; then
    trap 'cd / && rm -rf -- "$scratch"' EXIT
fi
cd "$scratch"
unset RUSTUP_TOOLCHAIN ELAN_TOOLCHAIN CARGO_TARGET_DIR LEAN_PATH
export HOME="$PWD" RUSTUP_HOME="$PWD/.rustup" CARGO_HOME="$PWD/.cargo" ELAN_HOME="$PWD/.elan"
export XDG_CACHE_HOME="$PWD/.cache" HAX_CACHE_DIR="$PWD/cache" PATH="$PWD:$PATH"
curl --retry 2 --max-time 90 -fLsS -o h.tar.zst \
    https://github.com/pereq-dev/hax/releases/download/cargo-hax-v0.5.0/cargo-hax-aarch64-apple-darwin.tar.zst
echo 'e6bbfd54c32de83638ac3570cc7eeb5cbb64ab07bbff0b27e634e6c010a67101  h.tar.zst' | shasum -a 256 -c -
tar -xf h.tar.zst
rustup set auto-self-update disable
rustup toolchain link installed "$toolroot"
rustup default installed
mkdir timing
cp -R "$here/timing/Cargo.toml" "$here/timing/src" timing/
cd timing
cargo hax tools show
cargo hax tools install
cargo hax into lean
cd proofs/lean
cmp CamTiming/Extraction/Funs.lean "$here/extracted/Funs.lean"
test "$(cat lean-toolchain)" = 'leanprover/lean4:v4.35.0'
cp "$here/extracted/lake-manifest.json" lake-manifest.json
lake exe cache get
lake build
cmp lake-manifest.json "$here/extracted/lake-manifest.json"
lake env lean -DwarningAsError=true "$here/TimingProof.lean" | tee "$scratch/axioms.log"
for theorem in advance_exact duration_invariant overlap_exact; do
    grep -Fxq "'cam_timing.$theorem' depends on axioms: [propext, Classical.choice, Quot.sound]" "$scratch/axioms.log"
done
cd "$here"
shasum -a 256 -c extracted/verified.sha256
