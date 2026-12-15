#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if [[ $(id -u) == 0 ]]; then
    echo "Validation must run as a non-root container user." >&2
    exit 1
fi

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp "$repo_root/tests/c-tools-smoke/main.c" "$work/"
cd "$work"

clang-format --style=LLVM --dry-run --Werror main.c
clang-tidy --warnings-as-errors='*' main.c -- -std=c11
cppcheck --error-exitcode=1 --enable=warning,style,performance,portability main.c
gcc --coverage -O0 -Wall -Wextra -Werror -c main.c -o main.o
gcc --coverage main.o -o coverage-smoke
./coverage-smoke sample
if ./coverage-smoke; then
    echo "Native coverage fixture accepted a missing argument." >&2
    exit 1
fi
gcov main.c
lcov --capture --directory "$work" --output-file coverage.info
lcov --summary coverage.info
genhtml coverage.info --output-directory html
test -s html/index.html
gcovr --root "$work" --json coverage.json --fail-under-line 100
test -s coverage.json
echo "Native C formatting, static analysis, gcov, LCOV/HTML and gcovr coverage passed."
