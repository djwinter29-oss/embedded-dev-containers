#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if [[ $(id -u) == 0 ]]; then
    echo "Validation must run as a non-root container user." >&2
    exit 1
fi

gcc --version
g++ --version
cmake --version
ninja --version
arm-none-eabi-gcc --version
ceedling version
bundle check
python3 --version
python3 -m pip check
ruff check --no-cache "$repo_root/tests/python-smoke"
pytest -q --timeout=10 -p no:cacheprovider \
    --rootdir "$repo_root/tests/python-smoke" "$repo_root/tests/python-smoke"

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp -R "$repo_root/tests/embedded-c-smoke/." "$work/"
cd "$work"
ceedling test:all
g++ -std=c++17 -Wall -Wextra -Werror cpp_smoke.cpp -o cpp-smoke
./cpp-smoke
arm-none-eabi-gcc -mcpu=cortex-m3 -mthumb -ffreestanding -Wall -Wextra -Werror \
    -Isrc -c src/control.c -o control-arm.o
test -s control-arm.o
echo "Ceedling/Unity/CMock, native C++ execution, Arm compilation and Python tool validation passed."
