from unittest.mock import Mock
import app


def test_planner_form():
    r = app.app.test_client().get('/')
    assert r.status_code == 200 and b'Preview route' in r.data


def test_forward_and_propagate_error(monkeypatch):
    fake = Mock(return_value=({'error': 'offline'}, 503))
    monkeypatch.setattr(app, 'call', fake)
    r = app.app.test_client().post('/api/plan', json={'stops': 3})
    assert r.status_code == 503
    fake.assert_called_once_with(app.DISPATCH + '/plan', {'stops': 3})


def test_metrics_exclude_health_checks():
    c = app.app.test_client()
    c.get('/healthz')
    c.get('/')
    body = c.get('/metrics').text
    assert 'rd_http_requests_total{' in body
    assert 'rd_http_duration_seconds_bucket' in body
