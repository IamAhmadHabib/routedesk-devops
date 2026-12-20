"""Namespaced Kubernetes and metrics-server collector for Prometheus."""
import json
import ssl
from pathlib import Path
from urllib.request import Request, urlopen
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = Path('/var/run/secrets/kubernetes.io/serviceaccount')
TLS = ssl.create_default_context(cafile=str(ROOT / 'ca.crt'))
NS = (ROOT / 'namespace').read_text().strip()


def items(api, what):
    token = (ROOT / 'token').read_text().strip()
    req = Request(f'https://kubernetes.default.svc/{api}/namespaces/{NS}/{what}',
                  headers={'Authorization': 'Bearer ' + token})
    with urlopen(req, context=TLS, timeout=2) as response:
        return json.load(response)['items']


def convert(q):
    units = {'Ki': 1024, 'Mi': 2**20, 'Gi': 2**30, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3}
    for unit, factor in units.items():
        if q.endswith(unit):
            return float(q[:-len(unit)]) * factor
    return float(q)


def collect():
    labels = {}
    for pod in items('api/v1', 'pods'):
        meta, state = pod['metadata'], pod['status']
        name, service = meta['name'], meta['labels'].get('app', 'unknown')
        label = f'pod="{name}",service="{service}"'
        labels[name] = label
        ready = any(c['type'] == 'Ready' and c['status'] == 'True'
                    for c in state.get('conditions', []))
        restarts = sum(c['restartCount'] for c in state.get('containerStatuses', []))
        yield f'rd_ready{{{label}}} {int(ready)}'
        yield f'rd_restarts{{{label}}} {restarts}'
    for deployment in items('apis/apps/v1', 'deployments'):
        name = deployment['metadata']['name']
        current = deployment['status'].get('readyReplicas', 0)
        yield f'rd_replicas{{service="{name}"}} {current}'
    for hpa in items('apis/autoscaling/v2', 'horizontalpodautoscalers'):
        yield 'rd_desired ' + str(hpa['status'].get('desiredReplicas', 1))
    for pod in items('apis/metrics.k8s.io/v1beta1', 'pods'):
        label = labels.get(pod['metadata']['name'])
        if not label:
            continue
        for key, metric in [('cpu', 'cpu_cores'), ('memory', 'memory_bytes')]:
            value = sum(convert(c['usage'][key]) for c in pod['containers'])
            yield f'rd_{metric}{{{label}}} {value}'


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            text = ('\n'.join(collect()) + '\n').encode()
        except Exception as exc:
            self.send_error(503, type(exc).__name__)
            print(exc, flush=True)
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain; version=0.0.4')
        self.end_headers()
        self.wfile.write(text)


HTTPServer(('0.0.0.0', 9191), Handler).serve_forever()
