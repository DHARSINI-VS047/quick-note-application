
import sqlite3
from pathlib import Path
from contextlib import closing
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

DB = Path(__file__).with_name("notes.db")


def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


# Create database table
with closing(db()) as c:
    c.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.commit()


# Frontend design
PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<title>QuickNote | Smart Notes</title>

<style>
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: 'Segoe UI', Arial, sans-serif;
    background: #f3f6fc;
    color: #263248;
    min-height: 100vh;
}

/* Header */
header {
    background: white;
    padding: 20px 8%;
    display: flex;
    justify-content: space-between;
    align-items: center;
    box-shadow: 0 2px 12px rgba(0,0,0,0.05);
}

.logo {
    font-size: 24px;
    font-weight: 700;
    color: #2563eb;
}

.logo span {
    color: #263248;
}

.tagline {
    color: #8490a5;
    font-size: 13px;
}

/* Main layout */
.container {
    max-width: 1150px;
    margin: 45px auto;
    padding: 0 20px;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 28px;
}

.panel {
    background: white;
    padding: 28px;
    border-radius: 16px;
    box-shadow: 0 5px 22px rgba(30,50,90,0.06);
}

h2 {
    font-size: 20px;
    margin-bottom: 8px;
}

.description {
    color: #8994a7;
    font-size: 13px;
    margin-bottom: 22px;
}

/* Note editor */
textarea {
    width: 100%;
    height: 210px;
    padding: 16px;
    border: 1px solid #dce3ef;
    border-radius: 10px;
    resize: vertical;
    font-size: 14px;
    font-family: inherit;
    outline: none;
    transition: 0.2s;
}

textarea:focus, input:focus {
    border-color: #3b82f6;
    box-shadow: 0 0 0 3px rgba(59,130,246,0.1);
}

button {
    border: none;
    cursor: pointer;
    border-radius: 8px;
    padding: 10px 17px;
    font-weight: 600;
    transition: 0.2s;
}

.save-btn {
    background: #2563eb;
    color: white;
    margin-top: 16px;
    width: 100%;
    font-size: 14px;
}

.save-btn:hover {
    background: #1d4ed8;
    transform: translateY(-1px);
}

/* Saved notes */
.search {
    width: 100%;
    padding: 11px 13px;
    border: 1px solid #dce3ef;
    border-radius: 8px;
    margin-bottom: 18px;
    outline: none;
    font-size: 14px;
}

.note {
    border: 1px solid #e6ebf3;
    border-radius: 11px;
    padding: 16px;
    margin-bottom: 13px;
    background: #ffffff;
    transition: 0.2s;
}

.note:hover {
    border-color: #b8cdfd;
    box-shadow: 0 4px 12px rgba(30,70,150,0.06);
}

.note-date {
    font-size: 11px;
    color: #8b96a8;
    margin-bottom: 9px;
}

.note-content {
    font-size: 14px;
    line-height: 1.6;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.actions {
    display: flex;
    gap: 8px;
    margin-top: 13px;
}

.edit-btn {
    background: #eaf1ff;
    color: #2563eb;
}

.delete-btn {
    background: #fff0f0;
    color: #dc2626;
}

.edit-btn:hover {
    background: #dbe8ff;
}

.delete-btn:hover {
    background: #ffe0e0;
}

.empty {
    text-align: center;
    color: #9aa5b5;
    padding: 45px 10px;
    font-size: 14px;
}

.count {
    background: #eaf1ff;
    color: #2563eb;
    padding: 4px 9px;
    border-radius: 20px;
    font-size: 12px;
    margin-left: 6px;
}

footer {
    text-align: center;
    color: #9aa5b5;
    font-size: 12px;
    padding: 20px;
}

/* Mobile responsive */
@media(max-width: 750px) {
    .container {
        grid-template-columns: 1fr;
        margin-top: 25px;
    }

    header {
        padding: 18px 5%;
    }

    .panel {
        padding: 20px;
    }
}
</style>
</head>

<body>

<header>
    <div class="logo">✎ Quick<span>Note</span></div>
    <div class="tagline">Your thoughts, organized.</div>
</header>

<main class="container">

    <section class="panel">
        <h2>Create a New Note</h2>
        <p class="description">
            Write down your thoughts and save them securely.
        </p>

        <textarea id="text"
            placeholder="Type your note here..."></textarea>

        <button class="save-btn" onclick="saveNote()">
            + Save Note
        </button>
    </section>

    <section class="panel">
        <h2>
            Your Saved Notes
            <span class="count" id="count">0</span>
        </h2>

        <p class="description">
            All your notes in one place.
        </p>

        <input class="search" id="search"
            placeholder="Search your notes..."
            oninput="loadNotes()">

        <div id="notes">
            <div class="empty">Loading notes...</div>
        </div>
    </section>

</main>

<footer>
    QuickNote | Built with Python, Flask and SQLite
</footer>

<script>

// Safely display note content
function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, char => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
    })[char]);
}

// Load notes from database
async function loadNotes() {
    const response = await fetch('/api/notes');
    const notes = await response.json();

    const search = document.getElementById('search')
        .value.toLowerCase();

    const filtered = notes.filter(note =>
        note.content.toLowerCase().includes(search)
    );

    document.getElementById('count').textContent =
        notes.length;

    const area = document.getElementById('notes');

    if (filtered.length === 0) {
        area.innerHTML =
            '<div class="empty">No notes found. Create your first note!</div>';
        return;
    }

    area.innerHTML = filtered.map(note => `
        <div class="note">
            <div class="note-date">
                ${escapeHTML(note.created_at)}
            </div>

            <div class="note-content">
                ${escapeHTML(note.content)}
            </div>

            <div class="actions">
                <button class="edit-btn"
                    onclick="editNote(${note.id})">
                    Edit
                </button>

                <button class="delete-btn"
                    onclick="deleteNote(${note.id})">
                    Delete
                </button>
            </div>
        </div>
    `).join('');
}

// Save a new note
async function saveNote() {
    const text = document.getElementById('text');
    const content = text.value.trim();

    if (!content) {
        alert('Please enter a note first!');
        return;
    }

    const response = await fetch('/api/notes', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({content})
    });

    if (!response.ok) {
        alert('Unable to save note.');
        return;
    }

    text.value = '';
    await loadNotes();
}

// Edit existing note
async function editNote(id) {
    const response = await fetch('/api/notes');
    const notes = await response.json();

    const note = notes.find(n => n.id === id);

    if (!note) return;

    const updated = prompt('Edit your note:', note.content);

    if (updated === null || !updated.trim()) return;

    const result = await fetch('/api/notes/' + id, {
        method: 'PUT',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({content: updated.trim()})
    });

    if (result.ok) await loadNotes();
    else alert('Unable to update note.');
}

// Delete note
async function deleteNote(id) {
    if (!confirm('Are you sure you want to delete this note?')) {
        return;
    }

    const response = await fetch('/api/notes/' + id, {
        method: 'DELETE'
    });

    if (response.ok) await loadNotes();
    else alert('Unable to delete note.');
}

loadNotes();

</script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(PAGE)


@app.get("/api/notes")
def list_notes():
    with closing(db()) as c:
        rows = c.execute(
            "SELECT * FROM notes ORDER BY id DESC"
        ).fetchall()

    return jsonify([dict(row) for row in rows])


@app.post("/api/notes")
def add_note():
    data = request.get_json(silent=True) or {}
    content = str(data.get("content", "")).strip()

    if not content:
        return jsonify(error="Note cannot be empty"), 400

    with closing(db()) as c:
        c.execute(
            "INSERT INTO notes(content) VALUES (?)",
            (content,)
        )
        c.commit()

    return jsonify(ok=True), 201


@app.put("/api/notes/<int:nid>")
def update_note(nid):
    data = request.get_json(silent=True) or {}
    content = str(data.get("content", "")).strip()

    if not content:
        return jsonify(error="Note cannot be empty"), 400

    with closing(db()) as c:
        cursor = c.execute(
            "UPDATE notes SET content=? WHERE id=?",
            (content, nid)
        )
        c.commit()

        if cursor.rowcount == 0:
            return jsonify(error="Note not found"), 404

    return jsonify(ok=True)


@app.delete("/api/notes/<int:nid>")
def delete_note(nid):
    with closing(db()) as c:
        cursor = c.execute(
            "DELETE FROM notes WHERE id=?",
            (nid,)
        )
        c.commit()

        if cursor.rowcount == 0:
            return jsonify(error="Note not found"), 404

    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(debug=True)
