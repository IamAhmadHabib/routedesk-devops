#!/bin/sh
set -eu
. .venv/bin/activate
rc=0
for app in planner dispatch web; do
  PYTHONPATH="$PWD/$app:$PWD" pytest -q "$app" -p no:cacheprovider --junitxml="reports/unit-$app.xml" || rc=1
done
exit "$rc"
