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
gdb-multiarch --version
openocd --version
st-flash --version
st-info --version
st-util --version
rustc --version
ceedling version
pytest --version
bash "$repo_root/scripts/validate-python.sh"
bash "$repo_root/scripts/validate-c-tools.sh"

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

# Bare-metal C for Cortex-M4F (F4) and Cortex-M7 (H7).
for cpu in "cortex-m4 -mfpu=fpv4-sp-d16" "cortex-m7 -mfpu=fpv5-d16"; do
    read -r name fpu <<<"$cpu"
    arm-none-eabi-gcc -mcpu="$name" "$fpu" -mfloat-abi=hard -mthumb -Wall -Wextra -Werror \
        -nostartfiles -T "$repo_root/tests/stm32-smoke/link.ld" \
        "$repo_root/tests/stm32-smoke/main.c" -o "$work/$name.elf"
    arm-none-eabi-size "$work/$name.elf"
done

# Rust for Cortex-M0+, M3, M4F/M7 and M33.
cp -R "$repo_root/tests/embedded-rust-smoke/." "$work/rust"
for target in thumbv6m-none-eabi thumbv7m-none-eabi thumbv7em-none-eabihf thumbv8m.main-none-eabihf; do
    cargo build --manifest-path "$work/rust/Cargo.toml" --target "$target" --locked
done

cp -R "$repo_root/tests/embedded-c-smoke/." "$work/ceedling"
(cd "$work/ceedling" && ceedling test:all)
pytest -q -p no:cacheprovider --rootdir "$repo_root/tests/stm32-smoke" "$repo_root/tests/stm32-smoke/tests"

echo "STM32 toolchain, ST-LINK/OpenOCD tools, Rust, Ceedling and pytest validation passed."
