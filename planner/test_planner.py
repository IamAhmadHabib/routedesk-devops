import pytest
from app import app, solve


@pytest.mark.parametrize('value', [1, 9, 3.5, True, None])
def test_invalid_count(value):
    with pytest.raises(ValueError):
        solve(value)


def test_shortest_round_trip():
    trip = solve(2)
    assert trip['route'][0] == trip['route'][-1] == 'Depot'
    assert trip['km'] == 19.42


def test_planner_http_contract():
    response = app.test_client().post('/plan', json={'stops': 8})
    assert response.status_code == 200
    assert len(set(response.json['route'][1:-1])) == 8
