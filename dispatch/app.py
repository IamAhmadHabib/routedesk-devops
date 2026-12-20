"""Validate deliveries, request a plan and persist a dispatch record."""
import json
import os
import re
import uuid
from datetime import datetime, timezone
import redis
from flask import request
from common import call, service

app = service('dispatch')
db = redis.Redis(host=os.getenv('REDIS_HOST', 'store'), decode_responses=True,
                 socket_connect_timeout=2, socket_timeout=3)
PLANNER = os.getenv('PLANNER_URL', 'http://planner:8080')


@app.errorhandler(redis.RedisError)
def store_error(_):
    return {'error': 'Storage unavailable'}, 503


@app.get('/ready')
def ready():
    return {'store': db.ping()}


@app.post('/plan')
def preview():
    return call(PLANNER + '/plan', request.get_json(silent=True) or {})


@app.get('/runs')
def listing():
    return {'runs': [json.loads(item) for item in db.lrange('runs', 0, 19)]}


@app.post('/runs')
def save():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get('name'), str):
        return {'error': 'Name required'}, 400
    name = data['name'].strip()
    if not re.fullmatch(r'[\w .-]{2,40}', name):
        return {'error': 'Invalid dispatch name'}, 400
    result, code = call(PLANNER + '/plan', {'stops': data.get('stops')})
    if code != 200:
        return result, code
    record = dict(result, name=name, id=uuid.uuid4().hex[:8],
                  created=datetime.now(timezone.utc).strftime('%H:%M UTC'))
    db.lpush('runs', json.dumps(record))
    return record, 201
