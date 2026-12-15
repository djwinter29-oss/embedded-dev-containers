#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if [[ $(id -u) == 0 ]]; then
    echo "Validation must run as a non-root container user." >&2
    exit 1
fi

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"

python3 --version
python3 -m pip check
node --version
ruff check --no-cache "$repo_root/tests/python-smoke"
ruff format --check --no-cache "$repo_root/tests/python-smoke"
mypy --strict --cache-dir "$work/mypy" "$repo_root/tests/python-smoke/typing_smoke.py"
pyright --pythonpath "$(command -v python3)" "$repo_root/tests/python-smoke/typing_smoke.py"
pytest -q --timeout=30 -p no:cacheprovider \
    --rootdir "$repo_root/tests/python-smoke" \
    --cov=typing_smoke --cov-report=term \
    --cov-report="json:$work/python-coverage.json" \
    "$repo_root/tests/python-smoke"
test -s "$work/python-coverage.json"
echo "Python analysis, coverage, HTTP, YAML, HID bindings, editable packaging and headless Chromium passed."
