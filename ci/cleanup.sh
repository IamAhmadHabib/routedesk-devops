#!/bin/bash
set -euo pipefail
test -n "$TAG"
k() { kubectl -n routedesk "$@"; }
if [ -e reports/apps.yaml ]; then
  k delete hpa,deploy,svc -l project=routedesk --ignore-not-found --timeout=130s
  k wait --for=delete pod -l project=routedesk --timeout=120s || test -z "$(k get pods -l project=routedesk -o name)"
  k delete pvc,configmap,secret,rolebinding,role,serviceaccount -l project=routedesk --timeout=120s
  k get deploy,pods,svc,hpa,pvc,configmap,role,rolebinding,secret,serviceaccount -l project=routedesk -o name > reports/leftovers.txt
  test ! -s reports/leftovers.txt
  echo "No project workloads, services, storage claims or monitoring resources remain."
fi
for name in web dispatch planner store tests; do
  docker rm -f "rd-stage-$TAG-$name" >/dev/null 2>&1 || :
done
docker rm -f "rd-locust-$TAG" >/dev/null 2>&1 || :
docker network rm "rd-stage-$TAG" >/dev/null 2>&1 || :
for ref in "web:$TAG" "web:$TAG-v2" "dispatch:$TAG" "planner:$TAG"; do
  img="iamahmadhabib/routedesk-$ref"
  if docker image inspect "$img" >/dev/null 2>&1; then
    docker image rm "$img"
  fi
  if docker exec minikube crictl inspecti "docker.io/$img" >/dev/null 2>&1; then
    docker exec minikube crictl rmi "docker.io/$img"
  fi
done
test -z "$(docker image ls -q --filter "reference=iamahmadhabib/routedesk-*:$TAG*")"
echo "Removed the build's staging network, local images and test containers."
