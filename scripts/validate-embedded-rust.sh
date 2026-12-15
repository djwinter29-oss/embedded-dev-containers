#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if [[ $(id -u) == 0 ]]; then
    echo "Validation must run as a non-root container user." >&2
    exit 1
fi

rustc --version
cargo --version
rustup target list --installed
cargo clippy --version
cargo fmt --version
python3 --version
python3 -m pip check
ruff check --no-cache "$repo_root/tests/python-smoke"
pytest -q --timeout=10 -p no:cacheprovider \
    --rootdir "$repo_root/tests/python-smoke" "$repo_root/tests/python-smoke"

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp -R "$repo_root/tests/embedded-rust-smoke/." "$work/"
cd "$work"
cargo fmt --all -- --check
cargo test --locked --offline
cargo clippy --locked --offline --all-targets -- -D warnings
for target in thumbv6m-none-eabi thumbv7m-none-eabi thumbv7em-none-eabihf riscv32imac-unknown-none-elf; do
    cargo build --locked --offline --release --target "$target"
    test -s "target/$target/release/libcontainer_smoke.rlib"
done
echo "Rust host tests, Clippy, formatting, no_std cross-target builds and Python tool validation passed."
