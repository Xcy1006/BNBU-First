#!/bin/sh
cd "$(dirname "$0")/.." || exit 1

try_python() {
    if "$1" -B -c 'import sys; sys.exit(not ((3, 11) <= sys.version_info[:2] <= (3, 14) and sys.maxsize > 2**32))' >/dev/null 2>&1; then
        exec "$1" -B -u -m startup_scripts.bootstrap
    fi
}

[ -z "${BNBU_PYTHON:-}" ] || try_python "$BNBU_PYTHON"
[ -z "${VIRTUAL_ENV:-}" ] || try_python "$VIRTUAL_ENV/bin/python"
[ -z "${CONDA_PREFIX:-}" ] || try_python "$CONDA_PREFIX/bin/python"
try_python ./.venv-bnbu/bin/python
for python in python3.11 python3.12 python3.13 python3.14 python3; do
    try_python "$python"
done
registry="$HOME/.conda/environments.txt"
if [ -r "$registry" ]; then
    while IFS= read -r prefix || [ -n "$prefix" ]; do
        [ -z "$prefix" ] || try_python "$prefix/bin/python"
    done < "$registry"
fi

echo 'Install 64-bit Python 3.11 with pip and venv, then run sh ./startup_scripts/start.sh.' >&2
exit 1
