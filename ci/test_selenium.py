"""Functional checks against all three running containers and their real store."""
import os
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.common.by import By

URL = os.getenv('BASE_URL', 'http://web:8080/')


@pytest.fixture(scope='module')
def driver():
    options = webdriver.ChromeOptions()
    for arg in ('--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--window-size=1360,850'):
        options.add_argument(arg)
    options.binary_location = '/usr/bin/chromium'
    browser = webdriver.Chrome(service=Service('/usr/bin/chromedriver'), options=options)
    yield browser
    browser.quit()


def field(driver, name):
    return driver.find_element(By.ID, name)


def wait(driver, check):
    WebDriverWait(driver, 10).until(check)


def test_preview_eight_stops(driver):
    driver.get(URL)
    assert field(driver, 'save').is_enabled() is False
    Select(field(driver, 'stops')).select_by_visible_text('8')
    field(driver, 'plan').click()
    wait(driver, lambda d: ' km' in field(d, 'distance').text)
    route = field(driver, 'path').text.split(' → ')
    assert len(route) == 10 and route[0] == route[-1] == 'Depot'
    assert len(set(route[1:-1])) == 8


def test_reject_empty_dispatch(driver):
    driver.get(URL)
    field(driver, 'plan').click()
    wait(driver, lambda d: field(d, 'save').is_enabled())
    field(driver, 'save').click()
    wait(driver, lambda d: 'Enter a dispatch name' in field(d, 'status').text)


def test_persist_after_refresh(driver):
    driver.get(URL)
    field(driver, 'name').send_keys('Library supplies')
    field(driver, 'plan').click()
    wait(driver, lambda d: field(d, 'save').is_enabled())
    field(driver, 'save').click()
    wait(driver, lambda d: 'Saved Library supplies' in field(d, 'status').text)
    driver.refresh()
    wait(driver, lambda d: 'Library supplies' in field(d, 'history').text)
    assert '5 stops' in field(driver, 'history').text


def test_change_invalidates_preview(driver):
    driver.get(URL)
    field(driver, 'plan').click()
    wait(driver, lambda d: field(d, 'save').is_enabled())
    Select(field(driver, 'stops')).select_by_visible_text('3')
    assert not field(driver, 'save').is_enabled()
