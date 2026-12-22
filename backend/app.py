"""Backend API for DevOps Lab App: a task manager stored in PostgreSQL."""
import datetime
import os
import socket

import psycopg2
from flask import Flask, jsonify, request

app = Flask(__name__)

PRIORITIES = ("low", "medium", "high")

TASK_SELECT = """
    SELECT t.id, t.title, t.description, t.priority, t.done, t.category_id,
           to_char(t.due_date, 'YYYY-MM-DD') AS due_date, c.name AS category
    FROM tasks t LEFT JOIN categories c ON c.id = t.category_id
"""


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


def log(message):
    query("INSERT INTO activity (message) VALUES (%s)", (message[:200],))


def read_task_fields(body):
    """Validate the task fields present in a request body. Raises ValueError."""
    if not isinstance(body, dict):
        raise ValueError("a JSON object is required")
    fields = {}
    if "title" in body:
        title = body["title"].strip() if isinstance(body["title"], str) else ""
        if not title or len(title) > 100:
            raise ValueError("title must be 1 to 100 characters")
        fields["title"] = title
    if "description" in body:
        text = body["description"]
        if not isinstance(text, str) or len(text) > 500:
            raise ValueError("description must be 500 characters or fewer")
        fields["description"] = text.strip()
    if "priority" in body:
        if body["priority"] not in PRIORITIES:
            raise ValueError("priority must be low, medium or high")
        fields["priority"] = body["priority"]
    if "due_date" in body:
        value = body["due_date"] or None
        if value is not None:
            try:
                datetime.date.fromisoformat(value)
            except (TypeError, ValueError):
                raise ValueError("due_date must look like YYYY-MM-DD") from None
        fields["due_date"] = value
    if "category_id" in body:
        value = body["category_id"]
        if value is not None and type(value) is not int:
            raise ValueError("category_id must be a number or null")
        fields["category_id"] = value
    if "done" in body:
        if not isinstance(body["done"], bool):
            raise ValueError("done must be true or false")
        fields["done"] = body["done"]
    return fields


@app.errorhandler(ValueError)
def bad_input(exc):
    return error(str(exc), 400)


@app.errorhandler(psycopg2.OperationalError)
def database_down(_exc):
    return error("database unavailable", 503)


@app.errorhandler(psycopg2.errors.ForeignKeyViolation)
def unknown_category(_exc):
    return error("category does not exist", 400)


@app.errorhandler(psycopg2.errors.UniqueViolation)
def duplicate(_exc):
    return error("that category already exists", 409)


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
    where, params = [], []
    search = request.args.get("q", "").strip()
    if search:
        where.append("(t.title ILIKE %s OR t.description ILIKE %s)")
        params += [f"%{search}%"] * 2
    status = request.args.get("status")
    if status in ("open", "done"):
        where.append("t.done = %s")
        params.append(status == "done")
    priority = request.args.get("priority")
    if priority in PRIORITIES:
        where.append("t.priority = %s")
        params.append(priority)
    category = request.args.get("category", "")
    if category.isdecimal():
        where.append("t.category_id = %s")
        params.append(int(category))
    clause = " WHERE " + " AND ".join(where) if where else ""
    order = " ORDER BY t.done, t.due_date NULLS LAST, t.id"
    return jsonify(query(TASK_SELECT + clause + order, tuple(params)))


def one_task(task_id):
    return query(TASK_SELECT + " WHERE t.id = %s", (task_id,))[0]


@app.post("/api/tasks")
def create_task():
    fields = read_task_fields(request.get_json(silent=True))
    if "title" not in fields:
        return error("title is required", 400)
    # Column names come from read_task_fields, never from the client.
    columns = ", ".join(fields)
    marks = ", ".join(["%s"] * len(fields))
    rows = query(
        f"INSERT INTO tasks ({columns}) VALUES ({marks}) RETURNING id", tuple(fields.values())
    )
    log(f"Added task: {fields['title']}")
    return jsonify(one_task(rows[0]["id"])), 201


@app.patch("/api/tasks/<int:task_id>")
def update_task(task_id):
    fields = read_task_fields(request.get_json(silent=True))
    if not fields:
        return error("nothing to update", 400)
    assignments = ", ".join(f"{name} = %s" for name in fields)
    rows = query(
        f"UPDATE tasks SET {assignments} WHERE id = %s RETURNING title",
        (*fields.values(), task_id),
    )
    if not rows:
        return error("task not found", 404)
    verb = "Updated"
    if "done" in fields:
        verb = "Completed" if fields["done"] else "Reopened"
    log(f"{verb} task: {rows[0]['title']}")
    return jsonify(one_task(task_id))


@app.delete("/api/tasks/<int:task_id>")
def delete_task(task_id):
    rows = query("DELETE FROM tasks WHERE id = %s RETURNING title", (task_id,))
    if not rows:
        return error("task not found", 404)
    log(f"Deleted task: {rows[0]['title']}")
    return "", 204


@app.get("/api/categories")
def list_categories():
    return jsonify(query(
        "SELECT c.id, c.name, COUNT(t.id) AS tasks FROM categories c "
        "LEFT JOIN tasks t ON t.category_id = c.id GROUP BY c.id ORDER BY c.name"
    ))


@app.post("/api/categories")
def create_category():
    body = request.get_json(silent=True)
    name = body.get("name") if isinstance(body, dict) else None
    name = name.strip() if isinstance(name, str) else ""
    if not name or len(name) > 40:
        return error("name must be 1 to 40 characters", 400)
    rows = query("INSERT INTO categories (name) VALUES (%s) RETURNING id, name", (name,))
    log(f"Added category: {name}")
    return jsonify(rows[0]), 201


@app.delete("/api/categories/<int:category_id>")
def delete_category(category_id):
    rows = query("DELETE FROM categories WHERE id = %s RETURNING name", (category_id,))
    if not rows:
        return error("category not found", 404)
    log(f"Deleted category: {rows[0]['name']}")
    return "", 204


@app.get("/api/stats")
def stats():
    totals = query(
        "SELECT COUNT(*) AS total, "
        "COUNT(*) FILTER (WHERE done) AS done, "
        "COUNT(*) FILTER (WHERE NOT done) AS open, "
        "COUNT(*) FILTER (WHERE NOT done AND due_date < CURRENT_DATE) AS overdue "
        "FROM tasks"
    )[0]
    by_priority = query("SELECT priority, COUNT(*) AS count FROM tasks GROUP BY priority")
    by_category = query(
        "SELECT COALESCE(c.name, 'No category') AS category, COUNT(*) AS count "
        "FROM tasks t LEFT JOIN categories c ON c.id = t.category_id "
        "GROUP BY 1 ORDER BY 2 DESC, 1"
    )
    activity = query(
        "SELECT message, to_char(created_at, 'DD Mon HH24:MI') AS at "
        "FROM activity ORDER BY id DESC LIMIT 8"
    )
    return jsonify(**totals, by_priority=by_priority, by_category=by_category, activity=activity)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
