#!/bin/bash
set -euo pipefail
net=rd-stage-$TAG
trap 'docker rm -f "$net-web" "$net-dispatch" "$net-planner" "$net-store" >/dev/null 2>&1 || :; docker network rm "$net" >/dev/null || :' EXIT
docker network create "$net"
docker run -d --name "$net-store" --network "$net" --network-alias store --rm redis:7.4-alpine
for app in planner dispatch web; do
  docker run -d --rm --name "$net-$app" --network "$net" --network-alias "$app" "iamahmadhabib/routedesk-$app:$TAG"
done
docker run --rm --network "$net" --name "$net-tests" --shm-size=512m \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -e BASE_URL=http://web:8080/ \
  -v "$PWD/ci:/suite:ro" -v "$PWD/reports:/reports" -w /suite \
  --entrypoint pytest "${BROWSER_IMAGE:-todo-selenium-tests:latest}" \
  -v -p no:cacheprovider test_selenium.py --junitxml=/reports/functional.xml
