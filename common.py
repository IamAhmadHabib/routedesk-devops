"""Lightweight HTTP instrumentation shared by all three processes."""
import os
import time
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError
import json
from flask import Flask, Response, g, request
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

VERSION = os.environ.get('RELEASE', 'dev')
REQUESTS = Counter('rd_http_requests', 'Completed application requests', ['method', 'status'])
LATENCY = Histogram('rd_http_duration_seconds', 'Application request time',
                    buckets=(.01, .025, .05, .1, .2, .35, .5, 1, 2, 5, 10))


def service(name):
    app = Flask(name)

    @app.before_request
    def begin():
        g.start = time.perf_counter()

    @app.after_request
    def record(response):
        if request.path not in ('/metrics', '/healthz', '/favicon.ico'):
            REQUESTS.labels(request.method, str(response.status_code)).inc()
            LATENCY.observe(time.perf_counter() - g.start)
        response.headers['X-Release'] = VERSION
        return response

    @app.get('/healthz')
    def health():
        return {'service': name, 'release': VERSION, 'ok': True}

    @app.get('/metrics')
    def metrics():
        return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)

    return app


def call(url, payload=None):
    body = json.dumps(payload).encode() if payload is not None else None
    req = Request(url, data=body, headers={'Content-Type': 'application/json'})
    try:
        with urlopen(req, timeout=7) as response:
            return json.load(response), response.status
    except HTTPError as exc:
        return {'error': 'Invalid route' if exc.code == 400 else 'Upstream error'}, exc.code
    except (URLError, TimeoutError, OSError, ValueError):
        return {'error': 'Service unavailable'}, 503
