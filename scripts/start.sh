#!/usr/bin/env bash
set -euo pipefail
project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_root"
if [[ -d "$project_root/.r-env/bin" ]]; then
  export PATH="$project_root/.r-env/bin:$PATH"
fi
if [[ ! -x "$project_root/.venv/bin/sc-bridge" ]]; then
  echo "请先按 README 安装 Python 环境：python -m venv .venv，然后安装 .[ui]。" >&2
  exit 1
fi
exec "$project_root/.venv/bin/sc-bridge" ui
