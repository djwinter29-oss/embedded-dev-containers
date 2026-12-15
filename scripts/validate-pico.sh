#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if [[ $(id -u) == 0 ]]; then
    echo "Validation must run as a non-root container user." >&2
    exit 1
fi

cmake --version
ninja --version
arm-none-eabi-gcc --version
arm-none-eabi-gcov --version
picotool version
openocd --version
rustc --version
cargo --version
ceedling version
pytest --version
test -f "$PICO_SDK_PATH/pico_sdk_init.cmake"
bash "$repo_root/scripts/validate-python.sh"
bash "$repo_root/scripts/validate-c-tools.sh"

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

# C builds for RP2040 and both RP2350 architectures.
cp -R "$repo_root/tests/pico-smoke/." "$work/pico"
for config in "pico rp2040" "pico2 rp2350-arm-s"; do
    read -r board platform <<<"$config"
    cmake -S "$work/pico" -B "$work/build-$board" -G Ninja \
        -DPICO_BOARD="$board" -DPICO_PLATFORM="$platform"
    cmake --build "$work/build-$board"
    test -s "$work/build-$board/pico_smoke.uf2"
    picotool info "$work/build-$board/pico_smoke.uf2"
done

# Rust builds for RP2040 and RP2350.
cp -R "$repo_root/tests/embedded-rust-smoke/." "$work/rust"
for target in thumbv6m-none-eabi thumbv8m.main-none-eabihf riscv32imac-unknown-none-elf; do
    cargo build --manifest-path "$work/rust/Cargo.toml" --target "$target" --locked
done

# Ceedling unit tests and pytest functional-test tooling.
cp -R "$repo_root/tests/embedded-c-smoke/." "$work/ceedling"
(cd "$work/ceedling" && ceedling test:all)
pytest -q -p no:cacheprovider --rootdir "$work/pico" "$work/pico/tests"

echo "Pico SDK (RP2040/RP2350), Rust, Ceedling and pytest validation passed."
