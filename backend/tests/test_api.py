"""Unit tests for the API. The database is replaced by a fake query function."""
import pathlib
import sys

import psycopg2
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import app as backend  # noqa: E402


@pytest.fixture
def client():
    return backend.app.test_client()


@pytest.fixture
def db(monkeypatch):
    """Record every statement. Tests set db.rows to choose what comes back."""
    class Fake:
        rows = []
        calls = []

        def __call__(self, sql, params=()):
            self.calls.append((sql, params))
            return self.rows

    fake = Fake()
    fake.calls = []
    monkeypatch.setattr(backend, "query", fake)
    return fake


def test_health_ok(client, db):
    assert client.get("/api/health").get_json()["database"] == "connected"


def test_health_reports_database_down(client, monkeypatch):
    def down(sql, params=()):
        raise psycopg2.OperationalError("no database")

    monkeypatch.setattr(backend, "query", down)
    assert client.get("/api/health").status_code == 503


def test_list_tasks_applies_filters(client, db):
    client.get("/api/tasks?q=dock&status=open&priority=high&category=2")
    sql, params = db.calls[0]
    assert "ILIKE" in sql
    assert params == ("%dock%", "%dock%", False, "high", 2)


def test_create_task(client, db):
    db.rows = [{"id": 7}]
    response = client.post("/api/tasks", json={"title": " b ", "priority": "low", "due_date": ""})
    assert response.status_code == 201
    assert db.calls[0][1] == ("b", "low", None)


@pytest.mark.parametrize("body", [
    {}, [], {"title": "  "}, {"title": "x" * 101}, {"title": 5},
    {"title": "a", "priority": "urgent"},
    {"title": "a", "due_date": "tomorrow"},
    {"title": "a", "category_id": "1"},
    {"title": "a", "description": "x" * 501},
])
def test_create_task_rejects_bad_input(client, db, body):
    assert client.post("/api/tasks", json=body).status_code == 400
    assert db.calls == []


def test_update_task_ignores_unknown_columns(client, db):
    assert client.patch("/api/tasks/1", json={"id = 1; --": 1}).status_code == 400
    assert db.calls == []


def test_update_missing_task(client, db):
    assert client.patch("/api/tasks/99", json={"done": True}).status_code == 404


def test_delete_missing_task(client, db):
    assert client.delete("/api/tasks/99").status_code == 404


def test_create_category(client, db):
    db.rows = [{"id": 4, "name": "Work"}]
    assert client.post("/api/categories", json={"name": "Work"}).status_code == 201


def test_category_needs_name(client, db):
    assert client.post("/api/categories", json={"name": " "}).status_code == 400


def test_stats(client, monkeypatch):
    def fake(sql, params=()):
        if "FILTER" in sql:
            return [{"total": 2, "done": 1, "open": 1, "overdue": 0}]
        return []

    monkeypatch.setattr(backend, "query", fake)
    assert client.get("/api/stats").get_json()["total"] == 2
