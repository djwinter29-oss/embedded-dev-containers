#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
output_dir=${1:-/tmp/zephyr-validation}
mkdir -p "$output_dir"
output_dir=$(cd -- "$output_dir" && pwd)

if [[ $(id -u) == 0 ]]; then
    echo "Validation must run as a non-root container user." >&2
    exit 1
fi

west --version
cmake --version
ninja --version
python --version
test "$(cat "$ZEPHYR_SDK_INSTALL_DIR/sdk_version")" = "1.0.1"
for toolchain in arm-zephyr-eabi riscv64-zephyr-elf x86_64-zephyr-elf \
    xtensa-espressif_esp32_zephyr-elf xtensa-espressif_esp32s2_zephyr-elf \
    xtensa-espressif_esp32s3_zephyr-elf; do
    "$ZEPHYR_SDK_INSTALL_DIR/gnu/$toolchain/bin/$toolchain-gcc" --version
    "$ZEPHYR_SDK_INSTALL_DIR/gnu/$toolchain/bin/$toolchain-gcov" --version
done
esptool version
python -m pip check
bash "$repo_root/scripts/validate-python.sh"
bash "$repo_root/scripts/validate-c-tools.sh"

jobs=${VALIDATION_JOBS:-2}
export CMAKE_BUILD_PARALLEL_LEVEL="$jobs"
west build -p always -b native_sim/native/64 \
    "$ZEPHYR_BASE/samples/hello_world" -d "$output_dir/hello-native"
status=0
# Hello World idles after printing; timeout is its expected shutdown path.
timeout 10 "$output_dir/hello-native/zephyr/zephyr.exe" > "$output_dir/hello-native.log" 2>&1 || status=$?
cat "$output_dir/hello-native.log"
if [[ "$status" != 0 && "$status" != 124 ]]; then
    exit "$status"
fi
grep -F "Hello World!" "$output_dir/hello-native.log"

for board in qemu_cortex_m3 qemu_riscv32; do
    west build -p always -b "$board" "$ZEPHYR_BASE/samples/hello_world" \
        -d "$output_dir/hello-$board"
done

# Espressif targets build against the bundled hal_espressif module (Xtensa and RISC-V).
for board in esp32_devkitc/esp32/procpu esp32s2_devkitc/esp32s2 \
    esp32s3_devkitc/esp32s3/procpu esp32c3_devkitm; do
    west build -p always -b "$board" "$ZEPHYR_BASE/samples/hello_world" \
        -d "$output_dir/hello-${board//\//_}"
    test -s "$output_dir/hello-${board//\//_}/zephyr/zephyr.bin"
done

python "$ZEPHYR_BASE/scripts/twister" \
    -T "$repo_root/tests/zephyr-smoke" \
    -p native_sim/native/64 -p qemu_cortex_m3/ti_lm3s6965 \
    --inline-logs --integration --jobs "$jobs" \
    --outdir "$output_dir/twister-out"

# Twister can succeed with skipped configurations; require actual executed cases.
python - "$output_dir/twister-out/twister.json" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as report:
    suites = json.load(report)["testsuites"]
expected = {"native_sim/native/64", "qemu_cortex_m3/ti_lm3s6965"}
passed = {
    suite["platform"]
    for suite in suites
    if suite["status"] == "passed"
    and len(suite.get("testcases", [])) >= 2
    and all(case["status"] == "passed" for case in suite["testcases"])
}
if passed != expected:
    raise SystemExit(f"Expected executed Ztest/FFF tests on {expected}, got {passed}")
print("Ztest/FFF execution verified on native_sim and QEMU.")
PY
