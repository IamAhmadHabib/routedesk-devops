"""Pair Locust request records with the HPA and actual resource samples."""
import csv
import json
import os
import statistics
import math
from pathlib import Path
import subprocess as sp
import time
import sys

OUT = Path('reports')
K = ['kubectl', '-n', 'routedesk']


def k(*args):
    return sp.check_output(K + list(args), text=True)


def cap(value):
    patch = json.dumps({'spec': {'maxReplicas': value}})
    print(k('patch', 'hpa', 'planner', '--type=merge', '-p', patch), flush=True)


def sample():
    status = json.loads(k('get', 'hpa', 'planner', '-o', 'json'))['status']
    dep = json.loads(k('get', 'deploy', 'planner', '-o', 'json'))['status']
    current = status.get('currentMetrics', [])
    use = (current or [{}])[0].get('resource', {}).get('current', {}).get('averageUtilization', '')
    metrics = json.loads(k('get', '--raw',
        '/apis/metrics.k8s.io/v1beta1/namespaces/routedesk/pods'))['items']
    records = [item for pod in metrics if pod['metadata']['name'].startswith('planner-')
               for item in pod['containers']]
    cpu, mem = 0, 0
    for rec in records:
        number = rec['usage']['cpu']
        cpu += float(number[:-1]) * {'n': 1e-6, 'u': 1e-3, 'm': 1}[number[-1]] if number[-1].isalpha() else float(number) * 1000
        number = rec['usage']['memory']
        mem += float(number[:-2]) * {'Ki': 1/1024, 'Mi': 1, 'Gi': 1024}[number[-2:]]
    return [dep.get('readyReplicas', 0), status.get('desiredReplicas', 0),
            use, round(cpu, 2), round(mem, 2)]


def run():
    # Require an initial CPU reading instead of treating missing samples as idle.
    for _ in range(36):
        state = sample()
        if state[2] != '' and state[4] > 0:
            print('Planner metrics ready', state, flush=True)
            break
        time.sleep(5)
    else:
        raise TimeoutError('No HPA reading from metrics-server')
    cap(1)
    p = sp.Popen(['docker', 'run', '--rm', '--name', 'rd-locust-' + os.environ['TAG'],
                  '--network=host', '-e', 'BASE_URL', '-v', f'{Path.cwd()}/ci:/lab:ro',
                  '-v', f'{OUT.resolve()}:/out', 'python:3.12-slim', 'sh', '-ec',
                  'pip -q install --disable-pip-version-check --no-cache-dir locust==2.37.14; python -u /lab/load.py'])
    released = False
    try:
        with (OUT / 'scaling.csv').open('w', newline='', buffering=1) as f:
            w = csv.writer(f)
            w.writerow(['elapsed_s','phase','users','ready','desired','hpa_pct','cpu_m','memory_mib'])
            while p.poll() is None:
                if not (OUT / 'phase.json').exists():
                    time.sleep(1)
                    continue
                phase = json.loads((OUT / 'phase.json').read_text())
                t = round(time.time() - float((OUT / 'start.txt').read_text()), 1)
                if phase['phase'] == 'scale' and not released:
                    cap(4)
                    released = True
                row = [t, phase['phase'], phase['users'], *sample()]
                w.writerow(row)
                print('HPA sample', *row, flush=True)
                time.sleep(4)
        if p.returncode:
            raise RuntimeError('Locust failed')
    finally:
        if not released:
            cap(4)
    (OUT / 'hpa-events.txt').write_text(k('describe', 'hpa', 'planner'))


def summarize():
    records = list(csv.DictReader((OUT / 'requests.csv').open()))
    stats = list(csv.DictReader((OUT / 'scaling.csv').open()))
    result = []
    for name, seconds in [('normal',40), ('ramp',35), ('fixed',45), ('scale',80), ('scaled',60)]:
        reqs = [r for r in records if r['phase']==name]
        metrics = [r for r in stats if r['phase']==name]
        valid = sorted(float(r['latency_ms']) for r in reqs if r['error']=='0')
        ready = [int(r['ready']) for r in metrics]
        info = dict(phase=name, users=int(reqs[0]['users']), seconds=seconds, requests=len(reqs),
                    errors=len(reqs)-len(valid), rps=round(len(valid)/seconds,2),
                    mean_ms=round(statistics.mean(valid),2),
                    p95_ms=round(valid[math.ceil(.95*len(valid))-1],2),
                    min_ready=min(ready), max_ready=max(ready),
                    cpu_m=round(statistics.mean(float(r['cpu_m']) for r in metrics),2),
                    memory_mib=round(statistics.mean(float(r['memory_mib']) for r in metrics),2))
        result.append(info)
        print(info)
    (OUT / 'performance.json').write_text(json.dumps(result, indent=2))
    assert result[2]['max_ready']==1 and result[-1]['min_ready']>1, 'Check autoscaling'
    assert sum(r['errors'] for r in result) == 0, 'HTTP errors during load'


if __name__ == '__main__':
    if '--summary-only' not in sys.argv:
        run()
    summarize()
