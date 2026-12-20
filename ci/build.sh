#!/bin/sh
set -eu
python -m venv .venv
. .venv/bin/activate
python -m pip install --quiet --disable-pip-version-check --no-cache-dir pytest==8.3.4
for app in planner dispatch web; do
  echo "Building $app"
  python -m pip install --quiet --disable-pip-version-check --no-cache-dir -r "$app/requirements.txt"
  python -m pip check
  python -m compileall -q "$app" common.py
  PYTHONPATH="$app" python -c 'import app; print(app.app.name, "module loaded")'
done
