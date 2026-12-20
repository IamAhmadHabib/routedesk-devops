#!/bin/bash
set -euo pipefail
k() { kubectl -n routedesk "$@"; }
test "$(kubectl config current-context)" = routedesk
sed "s/BUILD_TAG/$TAG/g" k8s/apps.yaml > reports/apps.yaml
k apply -f k8s/services.yaml -f k8s/storage.yaml
k apply -f reports/apps.yaml -f k8s/hpa.yaml
for name in store planner dispatch web; do
  k rollout status deployment/$name --timeout=150s
done
k get pvc routes-data -o yaml > reports/claim.yaml
k get pods,deploy,svc,pvc,hpa
k get pods -o custom-columns='POD:.metadata.name,IMAGE:.spec.containers[0].image,ID:.status.containerStatuses[0].imageID' | tee reports/runtime-images.txt
curl -fsS "$BASE_URL/api/runs"
curl -fsS -H 'Content-Type: application/json' "$BASE_URL/api/runs" \
  -d '{"name":"Library supplies","stops":5}' | tee reports/seed.json
echo
