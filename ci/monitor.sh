#!/bin/bash
set -euo pipefail
k() { kubectl -n routedesk "$@"; }
config() {
  local name="$1"; shift
  k create configmap "$name" "$@" --dry-run=client -o yaml | k label --local -f - project=routedesk -o yaml | k apply -f -
}
k apply -f monitoring/rbac.yaml
config rd-observer --from-file=monitoring/observe.py
config rd-prometheus --from-file=monitoring/prometheus.yml
config rd-datasource --from-file=monitoring/datasource.yml
config rd-provider --from-file=monitoring/provider.yml
config rd-dashboards --from-file=monitoring/performance.json --from-file=monitoring/health.json
set +x
openssl rand -hex 24 | tr -d '\n' | k create secret generic rd-grafana-admin \
  --from-file=password=/dev/stdin --dry-run=client -o yaml | k label --local -f - project=routedesk -o yaml | k apply -f -
sed "s/BUILD_TAG/$TAG/g" monitoring/stack.yaml > reports/monitoring.yaml
k apply -f reports/monitoring.yaml
for name in observer prometheus grafana; do k rollout status deployment/$name --timeout=150s; done
curl -fsS "$GRAFANA/api/health"
curl -fsS "$PROM/-/ready"
k get deploy,hpa
