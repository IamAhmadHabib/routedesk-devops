from unittest.mock import Mock
import json
import app


def test_invalid_name():
    r = app.app.test_client().post('/runs', json={'name': '<script>', 'stops': 2})
    assert r.status_code == 400


def test_store_only_successful_plans(monkeypatch):
    fake = Mock()
    monkeypatch.setattr(app, 'db', fake)
    monkeypatch.setattr(app, 'call', lambda *args: ({'error': 'offline'}, 503))
    r = app.app.test_client().post('/runs', json={'name': 'First', 'stops': 4})
    assert r.status_code == 503
    fake.lpush.assert_not_called()


def test_write_valid_delivery(monkeypatch):
    fake = Mock()
    monkeypatch.setattr(app, 'db', fake)
    monkeypatch.setattr(app, 'call', lambda *args: ({'km': 14, 'stops': 4}, 200))
    r = app.app.test_client().post('/runs', json={'name': 'First', 'stops': 4})
    assert r.status_code == 201
    assert json.loads(fake.lpush.call_args.args[1]) == r.json


def test_read_history(monkeypatch):
    fake = Mock()
    fake.lrange.return_value = ['{"name":"Supplies"}']
    monkeypatch.setattr(app, 'db', fake)
    assert app.app.test_client().get('/runs').json['runs'][0]['name'] == 'Supplies'
