import os
import sqlite3
from pathlib import Path

from flask import Flask, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)

APP_NAME = os.environ.get("APP_NAME", "Taskboard")
APP_VERSION = os.environ.get("APP_VERSION", "1.0.0")
APP_MESSAGE = os.environ.get("APP_MESSAGE", "A small CRUD app deployed with GitHub Actions")
DATABASE_PATH = Path(os.environ.get("DATABASE_PATH", "/data/taskboard.db"))


def get_connection():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'todo',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.commit()


def task_to_dict(task):
    return dict(task)


@app.get("/")
def index():
    with get_connection() as connection:
        tasks = connection.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
    return render_template(
        "index.html",
        app_name=APP_NAME,
        app_version=APP_VERSION,
        app_message=APP_MESSAGE,
        tasks=tasks,
    )


@app.post("/tasks")
def create_task():
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    if title:
        with get_connection() as connection:
            connection.execute(
                "INSERT INTO tasks (title, description) VALUES (?, ?)",
                (title, description),
            )
            connection.commit()
    return redirect(url_for("index"))


@app.post("/tasks/<int:task_id>/toggle")
def toggle_task(task_id):
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE tasks
            SET status = CASE WHEN status = 'done' THEN 'todo' ELSE 'done' END
            WHERE id = ?
            """,
            (task_id,),
        )
        connection.commit()
    return redirect(url_for("index"))


@app.post("/tasks/<int:task_id>/delete")
def delete_task(task_id):
    with get_connection() as connection:
        connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        connection.commit()
    return redirect(url_for("index"))


@app.get("/api/tasks")
def list_tasks():
    with get_connection() as connection:
        tasks = connection.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
    return jsonify([task_to_dict(task) for task in tasks])


@app.get("/healthz")
def healthz():
    return jsonify(status="ok"), 200


initialize_database()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    app.run(host="0.0.0.0", port=port)
