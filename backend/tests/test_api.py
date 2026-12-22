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


def fake(monkeypatch, rows):
    monkeypatch.setattr(backend, "query", lambda sql, params=(): rows)


def test_health_ok(client, monkeypatch):
    fake(monkeypatch, [{"?column?": 1}])
    assert client.get("/api/health").get_json()["database"] == "connected"


def test_health_reports_database_down(client, monkeypatch):
    def down(sql, params=()):
        raise psycopg2.OperationalError("no database")

    monkeypatch.setattr(backend, "query", down)
    assert client.get("/api/health").status_code == 503


def test_list_tasks(client, monkeypatch):
    rows = [{"id": 1, "title": "a", "done": False}]
    fake(monkeypatch, rows)
    assert client.get("/api/tasks").get_json() == rows


def test_create_task(client, monkeypatch):
    fake(monkeypatch, [{"id": 2, "title": "b", "done": False}])
    assert client.post("/api/tasks", json={"title": " b "}).status_code == 201


@pytest.mark.parametrize("body", [{}, {"title": "  "}, {"title": "x" * 101}, {"title": 5}, []])
def test_create_task_rejects_bad_input(client, body):
    assert client.post("/api/tasks", json=body).status_code == 400


def test_update_needs_boolean(client):
    assert client.patch("/api/tasks/1", json={"done": "yes"}).status_code == 400


def test_delete_missing_task(client, monkeypatch):
    fake(monkeypatch, [])
    assert client.delete("/api/tasks/99").status_code == 404
