#!/bin/bash
set -euo pipefail
for app in planner dispatch web; do
  docker build -f "$app/Dockerfile" -t "iamahmadhabib/routedesk-$app:$TAG" --build-arg RELEASE=v1.0 .
done
docker build -f web/Dockerfile -t "iamahmadhabib/routedesk-web:$TAG-v2" --build-arg RELEASE=v2.0 .
docker image ls --filter "reference=iamahmadhabib/routedesk-*:$TAG*" --format 'table {{.Repository}}\t{{.Tag}}\t{{.ID}}\t{{.Size}}'
