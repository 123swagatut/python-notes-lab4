import os
import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, jsonify, redirect, render_template_string, request, url_for


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8192
app.json.ensure_ascii = False

DATABASE = Path(os.environ.get("NOTES_DB", "data/notes.sqlite3"))
MAX_NOTE_LENGTH = 200
NOTE_ERROR = f"Введите заметку длиной от 1 до {MAX_NOTE_LENGTH} символов."

PAGE = """
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Заметки</title>
  <style>
    :root {
      color-scheme: dark;
      font: 16px/1.55 system-ui, sans-serif;
      background: #14171d;
      color: #f0f2f5;
    }
    body { margin: 0; }
    main { width: min(620px, calc(100% - 32px)); margin: 56px auto; }
    h1 { font-size: 2.6rem; line-height: 1.1; margin: 0 0 24px; }
    form, article {
      background: #1e242e;
      border: 1px solid #343e4e;
      border-radius: 10px;
      padding: 18px;
    }
    label { display: block; font-weight: 650; margin-bottom: 8px; }
    textarea {
      background: #14171d;
      color: inherit;
      border: 1px solid #546177;
      border-radius: 7px;
      box-sizing: border-box;
      font: inherit;
      padding: 10px 12px;
      resize: vertical;
      width: 100%;
    }
    button {
      background: #bbd4ff;
      border: 0;
      color: #141d2d;
      border-radius: 7px;
      cursor: pointer;
      font: inherit;
      font-weight: 650;
      margin-top: 10px;
      padding: 8px 14px;
    }
    :focus-visible { outline: 2px solid #bbd4ff; outline-offset: 3px; }
    article { margin-top: 12px; overflow-wrap: anywhere; white-space: pre-wrap; }
    .empty { color: #bac4d4; }
    .error { color: #ffb5b5; }
  </style>
</head>
<body>
  <main>
    <h1>Заметки</h1>
    <form action="{{ url_for('add_from_form') }}" method="post">
      <label for="note">Новая заметка</label>
      <textarea id="note" name="text" rows="2" maxlength="{{ limit }}"
                required>{{ draft }}</textarea>
      {% if error %}<p class="error" role="alert">{{ error }}</p>{% endif %}
      <button type="submit">Добавить</button>
    </form>
    {% for note in notes %}
      <article>{{ note }}</article>
    {% else %}
      <p class="empty">Пока нет заметок.</p>
    {% endfor %}
  </main>
</body>
</html>
"""


def initialize_database():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DATABASE)) as connection, connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS notes ("
            "id INTEGER PRIMARY KEY, text TEXT NOT NULL)"
        )


def read_notes():
    with closing(sqlite3.connect(DATABASE)) as connection:
        rows = connection.execute("SELECT text FROM notes ORDER BY id").fetchall()
    return [row[0] for row in rows]


def save_note(value):
    text = value.strip() if isinstance(value, str) else ""
    if not 1 <= len(text) <= MAX_NOTE_LENGTH:
        raise ValueError(NOTE_ERROR)
    with closing(sqlite3.connect(DATABASE)) as connection, connection:
        connection.execute("INSERT INTO notes (text) VALUES (?)", (text,))
    return text


def render_notes(draft="", error=""):
    return render_template_string(
        PAGE, notes=reversed(read_notes()), draft=draft,
        error=error, limit=MAX_NOTE_LENGTH,
    )


@app.get("/")
def index():
    return render_notes()


@app.post("/notes")
def add_from_form():
    draft = request.form.get("text", "")
    try:
        save_note(draft)
    except ValueError:
        return render_notes(draft, NOTE_ERROR), 400
    return redirect(url_for("index"), code=303)


@app.get("/api/notes")
def list_notes():
    return jsonify(read_notes())


@app.post("/api/notes")
def add_from_api():
    payload = request.get_json(silent=True)
    try:
        note = save_note(payload.get("text") if isinstance(payload, dict) else None)
    except ValueError:
        return jsonify(error=NOTE_ERROR), 400
    return jsonify(text=note), 201


initialize_database()
