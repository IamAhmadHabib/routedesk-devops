import os
import pytest

REPORTS = os.getenv('REPORTS', '/reports')

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    if outcome.get_result().failed and 'driver' in item.funcargs:
        item.funcargs['driver'].save_screenshot(
            f'{REPORTS}/failed-{item.name}-{call.when}.png')
