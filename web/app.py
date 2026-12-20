"""Same-origin user interface and thin HTTP gateway."""
import os
from pathlib import Path
from flask import request, render_template_string
from common import call, service, VERSION

app = service('web')
DISPATCH = os.getenv('DISPATCH_URL', 'http://dispatch:8080')
PAGE = Path(__file__).with_name('index.html').read_text(encoding='utf8')


@app.get('/')
def home():
    return render_template_string(PAGE, version=VERSION)


@app.get('/api/runs')
def runs():
    return call(DISPATCH + '/runs')


@app.post('/api/runs')
def create():
    return call(DISPATCH + '/runs', request.get_json(silent=True) or {})


@app.post('/api/plan')
def plan():
    return call(DISPATCH + '/plan', request.get_json(silent=True) or {})
