"""Run a closed-loop workload, recording every completed HTTP request."""
import os
from gevent import monkey

# Cooperative HTTP without replacing the interpreter's logging locks.
monkey.patch_all(thread=False)
os.environ['LOCUST_SKIP_MONKEY_PATCH'] = '1'
from locust import HttpUser, task, constant_pacing
from locust.env import Environment
import gevent
import time
import json
import csv
from pathlib import Path


class Courier(HttpUser):
    host = os.environ['BASE_URL']
    wait_time = constant_pacing(.25)

    @task
    def plan(self):
        with self.client.post('/api/plan', json={'stops': 8}, name='8-stop round trip',
                              timeout=10, catch_response=True) as r:
            if r.status_code != 200 or len(r.json().get('route', [])) != 10:
                r.failure('Missing valid round trip')


env = Environment(user_classes=[Courier])
runner = env.create_local_runner()
root = Path('/out')
start = time.time()
(root / 'start.txt').write_text(str(start))
out = (root / 'requests.csv').open('w', newline='', buffering=1)
writer = csv.writer(out)
writer.writerow(['elapsed_s', 'phase', 'users', 'latency_ms', 'error'])


@env.events.request.add_listener
def sample(response_time, exception, **kw):
    writer.writerow([round(time.time() - start, 3), phase, users,
                     round(response_time, 3), int(exception is not None)])


for phase, users, duration in [('normal', 1, 40), ('ramp', 3, 35), ('fixed', 8, 45),
                               ('scale', 8, 80), ('scaled', 8, 60)]:
    (root / 'phase.json').write_text(json.dumps({'phase': phase, 'users': users}))
    print(phase, users, 'users,', duration, 'seconds', flush=True)
    runner.start(users, spawn_rate=4)
    gevent.sleep(duration)
runner.quit()
out.close()
print('Requests:', env.stats.total.num_requests, 'failures:', env.stats.total.num_failures)
