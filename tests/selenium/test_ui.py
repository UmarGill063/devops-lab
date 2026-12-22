"""Selenium end-to-end tests. Set BASE_URL to test another deployment."""
import os
import pathlib
import uuid

import pytest
from selenium import webdriver
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.getenv("BASE_URL", "http://localhost:8080")
SHOTS = pathlib.Path(__file__).resolve().parents[2] / "Screenshots" / "selenium"


def new_browser():
    name = os.getenv("BROWSER", "chrome")
    options = webdriver.EdgeOptions() if name == "edge" else webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1000,900")
    return webdriver.Edge(options=options) if name == "edge" else webdriver.Chrome(options=options)


@pytest.fixture
def page(request):
    driver = new_browser()
    try:
        driver.get(BASE_URL)
        wait = WebDriverWait(driver, 15, ignored_exceptions=[StaleElementReferenceException])
        wait.until(lambda d: "open of" in d.find_element(By.ID, "summary").text)
        yield driver, wait
        SHOTS.mkdir(parents=True, exist_ok=True)
        driver.save_screenshot(str(SHOTS / f"{request.node.name}.png"))
    finally:
        driver.quit()


def rows(driver, title):
    return [li for li in driver.find_elements(By.CSS_SELECTOR, "#task-list li") if title in li.text]


def add_task(driver, wait, title):
    driver.find_element(By.ID, "task-input").send_keys(title)
    driver.find_element(By.ID, "add-button").click()
    wait.until(lambda d: rows(d, title))


def delete_task(driver, wait, title):
    rows(driver, title)[0].find_element(By.CLASS_NAME, "delete").click()
    wait.until(lambda d: not rows(d, title))


def test_homepage_loads(page):
    driver, _ = page
    assert driver.title == "DevOps Lab App"
    assert driver.find_element(By.ID, "title").text == "DevOps Lab App"


def test_frontend_reaches_backend_and_database(page):
    driver, _ = page
    assert driver.find_element(By.ID, "api-status").text == "Backend and database connected"
    assert driver.find_element(By.ID, "visits").text.isdigit()


def test_empty_form_shows_validation_message(page):
    driver, _ = page
    driver.find_element(By.ID, "add-button").click()
    assert driver.find_element(By.ID, "message").text == "Please enter a task title."


def test_add_task_is_saved_and_can_be_deleted(page):
    driver, wait = page
    title = f"selenium {uuid.uuid4().hex[:8]}"
    add_task(driver, wait, title)
    driver.refresh()
    wait.until(lambda d: rows(d, title))  # still there, so it came from the database
    delete_task(driver, wait, title)


def test_done_filter_button(page):
    driver, wait = page
    title = f"selenium {uuid.uuid4().hex[:8]}"
    add_task(driver, wait, title)
    done_button = driver.find_element(By.CSS_SELECTOR, "[data-filter='done']")
    done_button.click()
    assert not rows(driver, title)  # a new task is not done
    driver.find_element(By.CSS_SELECTOR, "[data-filter='all']").click()
    delete_task(driver, wait, title)
