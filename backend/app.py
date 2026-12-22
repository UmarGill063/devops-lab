"""Backend API for DevOps Lab App: a small task tracker stored in PostgreSQL."""
import os
import socket

import psycopg2
from flask import Flask, jsonify, request

app = Flask(__name__)


def query(sql, params=()):
    """Run one statement in its own transaction and return any rows as dicts."""
    conn = psycopg2.connect(
        host=os.getenv("DB_HOST", "db"),
        dbname=os.getenv("DB_NAME", "appdb"),
        user=os.getenv("DB_USER", "appuser"),
        password=os.getenv("DB_PASS", ""),
        connect_timeout=3,
    )
    try:
        with conn, conn.cursor() as cur:
            cur.execute(sql, params)
            if cur.description is None:
                return []
            names = [column[0] for column in cur.description]
            return [dict(zip(names, row)) for row in cur.fetchall()]
    finally:
        conn.close()


def error(message, status):
    return jsonify(error=message), status


@app.errorhandler(psycopg2.OperationalError)
def database_down(_exc):
    return error("database unavailable", 503)


@app.get("/api/health")
def health():
    query("SELECT 1")
    return jsonify(status="ok", database="connected", host=socket.gethostname())


@app.post("/api/visits")
def visit():
    rows = query("UPDATE visits SET total = total + 1 RETURNING total")
    return jsonify(visits=rows[0]["total"], host=socket.gethostname())


@app.get("/api/tasks")
def list_tasks():
    return jsonify(query("SELECT id, title, done FROM tasks ORDER BY id"))


@app.post("/api/tasks")
def create_task():
    body = request.get_json(silent=True)
    title = body.get("title") if isinstance(body, dict) else None
    if not isinstance(title, str) or not title.strip():
        return error("title is required", 400)
    title = title.strip()
    if len(title) > 100:
        return error("title must be 100 characters or fewer", 400)
    rows = query(
        "INSERT INTO tasks (title) VALUES (%s) RETURNING id, title, done", (title,)
    )
    return jsonify(rows[0]), 201


@app.patch("/api/tasks/<int:task_id>")
def update_task(task_id):
    body = request.get_json(silent=True)
    done = body.get("done") if isinstance(body, dict) else None
    if not isinstance(done, bool):
        return error("done must be true or false", 400)
    rows = query(
        "UPDATE tasks SET done = %s WHERE id = %s RETURNING id, title, done",
        (done, task_id),
    )
    return jsonify(rows[0]) if rows else error("task not found", 404)


@app.delete("/api/tasks/<int:task_id>")
def delete_task(task_id):
    rows = query("DELETE FROM tasks WHERE id = %s RETURNING id", (task_id,))
    return ("", 204) if rows else error("task not found", 404)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
