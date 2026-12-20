"""Probe the dynamic route list while replacing one pod and rolling out v2."""
import json
import csv
import os
import threading
import time
import subprocess as sp
import urllib.request as http
from pathlib import Path

OUT = Path('reports')
BASE = os.environ['BASE_URL']
K = ['kubectl', '-n', 'routedesk']
ID = json.loads((OUT / 'seed.json').read_text())['id']


def k(*args):
    return sp.check_output(K + list(args), text=True).strip()


def pods(name):
    group = json.loads(k('get', 'pods', '-l', 'app=' + name, '-o', 'json'))
    return [p['metadata']['name'] for p in group['items'] if
            not p['metadata'].get('deletionTimestamp') and
            any(c['type']=='Ready' and c['status']=='True' for c in p['status'].get('conditions', []))]


def available():
    with http.urlopen(BASE + '/api/runs', timeout=3) as r:
        assert r.status == 200 and any(row['id']==ID for row in json.load(r)['runs'])
        return r.headers['X-Release']


def wait_for(test, timeout=120):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        try:
            if test():
                return
        except (OSError, AssertionError):
            pass
        time.sleep(.6)
    raise TimeoutError('Recovery timed out')


def check(action, name):
    old = pods('web')
    assert len(old)==2
    results = []
    done = threading.Event()
    begin = time.monotonic()

    def probe():
        while not done.is_set():
            try:
                version = available()
            except Exception as e:
                version = 'ERROR-' + type(e).__name__
            results.append([round(time.monotonic()-begin, 3), version])
            time.sleep(.25)

    worker = threading.Thread(target=probe)
    worker.start()
    try:
        time.sleep(1.5)
        started = time.monotonic()
        action(old)
        wait_for(lambda: len(pods('web'))==2 and set(old)!=set(pods('web')))
        elapsed = round(time.monotonic()-started, 2)
        time.sleep(2.5)
    finally:
        done.set()
        worker.join()
    with (OUT / (name + '.csv')).open('w', newline='') as f:
        csv.writer(f).writerows([['elapsed_s', 'release'], *results])
    info = dict(before=old, after=pods('web'), seconds=elapsed, probes=len(results),
                errors=sum('ERROR' in r[1] for r in results), versions=sorted({r[1] for r in results}))
    print(name, info, flush=True)
    (OUT / (name + '.json')).write_text(json.dumps(info, indent=2))
    assert available() and info['errors']==0


def terminate(old):
    print('Deleting', old[0], flush=True)
    k('delete', 'pod', old[0], '--force', '--grace-period=0', '--wait=false')


def rollout(old):
    image = 'iamahmadhabib/routedesk-web:' + os.environ['TAG'] + '-v2'
    k('set', 'image', 'deployment/web', 'web=' + image)
    print(k('rollout', 'status', 'deployment/web', '--timeout=120s'), flush=True)
    # ReplicaSet readiness can precede the final Service endpoint change.
    # Continue recording HTTP probes until both old pods have drained.
    def switched():
        active = pods('web')
        if len(active) != 2 or set(old).intersection(active):
            return False
        return all(available() == 'v2.0' for _ in range(5))
    wait_for(switched, timeout=45)
    print('Both replacement pods ready, five consecutive v2.0 reads', flush=True)


check(terminate, 'fault')
check(rollout, 'rollout')
(OUT / 'history.txt').write_text(k('rollout', 'history', 'deployment/web'))
before = pods('store')[0]
vol = k('get', 'pvc', 'routes-data', '-o', 'jsonpath={.spec.volumeName}')
start = time.monotonic()
k('delete', 'pod', before, '--wait=false')
wait_for(lambda: pods('store') and before not in pods('store') and available())
info = dict(before=before, after=pods('store')[0], seconds=round(time.monotonic()-start,2),
            volume=vol, recovered=ID, release=available())
assert vol==k('get', 'pvc', 'routes-data', '-o', 'jsonpath={.spec.volumeName}')
print('Storage', info)
(OUT / 'persistence.json').write_text(json.dumps(info, indent=2))
(OUT / 'events.txt').write_text(k('get', 'events', '--sort-by=.metadata.creationTimestamp'))
