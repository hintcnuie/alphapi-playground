#!/bin/bash
# 一键在板子上跑演示：  ./run.sh demos/07_three_actions.py
# 想换 Python 就设 PY=/path/to/python3
set -e
cd "$(dirname "$0")"
PY="${PY:-/Users/think/miniconda3/envs/alphapi/bin/python3}"
[ -x "$PY" ] || PY=python3
exec "$PY" tools/alp.py run "$@"
