#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if [[ $(id -u) == 0 ]]; then
    echo "Validation must run as a non-root container user." >&2
    exit 1
fi

bash "$repo_root/scripts/validate-python.sh"
bash "$repo_root/scripts/validate-c-tools.sh"

# ESP-IDF's exporter is not nounset-safe.
set +u
# shellcheck disable=SC1091
source "$IDF_PATH/export.sh" >/dev/null
set -u
idf.py --version
cmake --version
ninja --version
esptool.py version
xtensa-esp32s3-elf-gcc --version
xtensa-esp32s3-elf-gcov --version
riscv32-esp-elf-gcc --version
riscv32-esp-elf-gcov --version
openocd --version
rustc --version
cargo +esp --version
ceedling version
pytest --version

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

cp -R "$repo_root/tests/esp-idf-smoke/." "$work/idf"
for target in esp32 esp32s3 esp32c3; do
    idf.py -C "$work/idf" -B "$work/build-$target" -DSDKCONFIG="$work/sdkconfig-$target" -DIDF_TARGET="$target" build
    test -s "$work/build-$target/esp_idf_smoke.bin"
done

# Rust: Xtensa (espup toolchain) and RISC-V (stable).
cp -R "$repo_root/tests/embedded-rust-smoke/." "$work/rust"
for target in xtensa-esp32-none-elf xtensa-esp32s3-none-elf; do
    cargo +esp build --manifest-path "$work/rust/Cargo.toml" --target "$target" \
        -Zbuild-std=core --locked
done
cargo build --manifest-path "$work/rust/Cargo.toml" --target riscv32imc-unknown-none-elf --locked

cp -R "$repo_root/tests/embedded-c-smoke/." "$work/ceedling"
(cd "$work/ceedling" && ceedling test:all)
pytest -q -p no:cacheprovider --rootdir "$repo_root/tests/esp-idf-smoke" "$repo_root/tests/esp-idf-smoke/tests"

echo "ESP-IDF, Rust (Xtensa/RISC-V), Ceedling and pytest validation passed."
