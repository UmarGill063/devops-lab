"""Selenium end-to-end tests. Set BASE_URL to test another deployment."""
import os
import pathlib
import uuid

import pytest
from selenium import webdriver
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait

BASE_URL = os.getenv("BASE_URL", "http://localhost:8080")
SHOTS = pathlib.Path(__file__).resolve().parents[2] / "Screenshots" / "selenium"


def new_browser():
    name = os.getenv("BROWSER", "chrome")
    options = webdriver.EdgeOptions() if name == "edge" else webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1000,1100")
    return webdriver.Edge(options=options) if name == "edge" else webdriver.Chrome(options=options)


@pytest.fixture
def page(request):
    driver = new_browser()
    try:
        driver.get(BASE_URL)
        wait = WebDriverWait(driver, 15, ignored_exceptions=[StaleElementReferenceException])
        wait.until(lambda d: d.find_element(By.ID, "summary").text.startswith("Showing"))
        yield driver, wait
        SHOTS.mkdir(parents=True, exist_ok=True)
        driver.save_screenshot(str(SHOTS / f"{request.node.name}.png"))
    finally:
        driver.quit()


def unique(prefix):
    return f"{prefix} {uuid.uuid4().hex[:8]}"


def rows(driver, title, list_id="task-list"):
    return [li for li in driver.find_elements(By.CSS_SELECTOR, f"#{list_id} li") if title in li.text]


def click(driver, selector):
    driver.find_element(By.CSS_SELECTOR, selector).click()


def add_task(driver, wait, title, priority="medium"):
    click(driver, "#new-task")
    driver.find_element(By.ID, "task-input").send_keys(title)
    Select(driver.find_element(By.CSS_SELECTOR, "#task-form [name='priority']")).select_by_value(priority)
    click(driver, "#add-button")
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
    click(driver, "#new-task")
    click(driver, "#add-button")
    assert driver.find_element(By.ID, "message").text == "Please enter a task title."


def test_add_task_is_saved_and_can_be_deleted(page):
    driver, wait = page
    title = unique("saved")
    add_task(driver, wait, title, "high")
    driver.refresh()
    wait.until(lambda d: rows(d, title))  # still there, so it came from the database
    assert "high" in rows(driver, title)[0].text
    delete_task(driver, wait, title)


def test_edit_task(page):
    driver, wait = page
    title = unique("before")
    add_task(driver, wait, title)
    rows(driver, title)[0].find_element(By.CLASS_NAME, "edit").click()
    field = driver.find_element(By.ID, "task-input")
    field.clear()
    new_title = unique("after")
    field.send_keys(new_title)
    click(driver, "#add-button")
    wait.until(lambda d: rows(d, new_title))
    delete_task(driver, wait, new_title)


def test_search_and_done_filter(page):
    driver, wait = page
    title = unique("findme")
    add_task(driver, wait, title)
    driver.find_element(By.ID, "search").send_keys(title)
    wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, "#task-list li")) == 1)
    status = Select(driver.find_element(By.ID, "filter-status"))
    status.select_by_value("done")
    wait.until(lambda d: not rows(d, title))  # a new task is not done
    status.select_by_value("")
    wait.until(lambda d: rows(d, title))
    delete_task(driver, wait, title)


def test_navigation_to_dashboard(page):
    driver, wait = page
    click(driver, "a[href='#dashboard']")
    wait.until(lambda d: d.find_element(By.ID, "stat-total").is_displayed())
    total = int(driver.find_element(By.ID, "stat-total").text)
    done = int(driver.find_element(By.ID, "stat-done").text)
    still_open = int(driver.find_element(By.ID, "stat-open").text)
    assert total == done + still_open


def test_add_and_delete_category(page):
    driver, wait = page
    name = unique("cat")
    click(driver, "a[href='#categories']")
    driver.find_element(By.ID, "category-input").send_keys(name)
    click(driver, "#add-category")
    wait.until(lambda d: rows(d, name, "category-list"))
    rows(driver, name, "category-list")[0].find_element(By.CLASS_NAME, "delete").click()
    wait.until(lambda d: not rows(d, name, "category-list"))
