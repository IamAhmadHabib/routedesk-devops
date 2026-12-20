"""Enumerate the tours through a bounded set of delivery stops."""
from itertools import permutations
from math import hypot
from flask import request
from common import service

app = service('planner')
STOPS = {'Library': (2, 4), 'Auditorium': (8, 4), 'Cafe': (6, 5),
         'Lab': (1, 8), 'Hostel': (9, 9), 'Gym': (3, 7),
         'Clinic': (7, 2), 'Gate': (4, 1)}
POINTS = [(0, 0), *STOPS.values()]
DIST = [[hypot(x - a, y - b) for a, b in POINTS] for x, y in POINTS]


def solve(count):
    if type(count) is not int or not 2 <= count <= len(STOPS):
        raise ValueError('Select two to eight stops')
    names = ['Depot', *STOPS]
    best, path = float('inf'), None
    for order in permutations(range(1, count + 1)):
        prev, length = 0, 0
        for stop in order:
            length += DIST[prev][stop]
            prev = stop
        length += DIST[prev][0]
        if length < best:
            best, path = length, order
    return {'route': [names[i] for i in (0, *path, 0)],
            'km': round(best, 2), 'stops': count}


@app.post('/plan')
def plan():
    data = request.get_json(silent=True)
    try:
        return solve(data.get('stops') if isinstance(data, dict) else None)
    except ValueError as error:
        return {'error': str(error)}, 400
