#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

# Git Bash and Unix shells both work with their own local virtual environments.
for candidate in .venv/Scripts/python.exe .venv/bin/python; do
    if [[ -x "$candidate" ]]; then
        exec "$candidate" scripts/launch.py "$@"
    fi
done

for candidate in python3.13 python3.12 python3.11 python3 python; do
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; assert sys.version_info >= (3,11)' 2>/dev/null; then
        exec "$candidate" scripts/launch.py "$@"
    fi
done

# Windows Python installations can exist even if PATH points to an old Python.
if command -v cygpath >/dev/null 2>&1 && [[ -n "${LOCALAPPDATA:-}" ]]; then
    localappdata=$(cygpath -u "$LOCALAPPDATA")
    for version in 313 312 311; do
        candidate="$localappdata/Programs/Python/Python$version/python.exe"
        if [[ -x "$candidate" ]] && "$candidate" -c 'import sys; assert sys.version_info >= (3,11)' 2>/dev/null; then
            exec "$candidate" scripts/launch.py "$@"
        fi
    done
fi
if command -v py >/dev/null 2>&1 && py -3 -c 'import sys; assert sys.version_info >= (3,11)' 2>/dev/null; then
    exec py -3 scripts/launch.py "$@"
fi
echo 'Python 3.11 or newer is required. Install it first, then rerun this script.' >&2
exit 1
