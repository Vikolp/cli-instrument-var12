#!/bin/sh
set -eu
project_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec "${PYTHON:-$project_dir/.venv/bin/python}" "$project_dir/src/main.py" "$@"
