import os
from functools import wraps
from flask import Flask, render_template_string, request, redirect, url_for, session, flash
import psycopg
from psycopg.rows import dict_row

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
DATABASE_URL = os.environ.get("DATABASE_URL", "")

BASE_STYLE = """
<style>
*{box-sizing:border-box}body{margin:0;font-family:Arial,sans-serif;background:#f1f5f9;color:#1e293b}
header{background:#075e45;color:white;padding:18px 22px}header a{color:white;text-decoration:none;float:right;margin-left:15px}
main{max-width:1100px;margin:22px auto;padding:0 14px}.card{background:white;padding:18px;border-radius:12px;margin-bottom:16px;box-shadow:0 2px 8px #0001}
h1,h2,h3{margin-top:0}h2,h3{color:#075e45}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}
.stat{font-size:28px;font-weight:bold}.menu a,.btn{display:inline-block;background:#075e45;color:white;padding:10px 14px;border-radius:8px;text-decoration:none;border:0;cursor:pointer;margin:4px 3px 4px 0}
.menu a{background:white;color:#075e45;border:1px solid #dbe4e1;padding:14px;text-align:center;font-weight:bold}
input,textarea,select{width:100%;padding:11px;border:1px solid #cbd5e1;border-radius:8px;margin:5px 0 12px;background:white}
label{font-weight:bold;font-size:14px}table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:10px;border-bottom:1px solid #e2e8f0;vertical-align:top}th{color:#075e45}
.small{color:#64748b;font-size:13px}.danger{background:#b91c1c}.flash{background:#dcfce7;padding:10px;border-radius:8px;margin-bottom:12px}
@media(max-width:600px){table{font-size:13px}th,td{padding:7px}.hide-mobile{display:none}}
</style>
"""

LOGIN = """<!doctype html><html><head><meta name=viewport content='width=device-width, initial-scale=1'>""" + BASE_STYLE + """</head><body><main style='max-width:420px;margin:12vh auto'><section class=card style='text-align:center'><h2>BARYA MEDICAL ACADEMY</h2><p>Admin Login</p>{% if error %}<p style='color:#b91c1c'>{{error}}</p>{% endif %}<form method=post><input type=password name=password placeholder='Enter Admin Password' required><button class=btn style='width:100%'>Login</button></form></section></main></body></html>"""

LAYOUT = """<!doctype html><html><head><meta name=viewport content='width=device-width, initial-scale=1'><title>BMA Admin Panel</title>""" + BASE_STYLE + """</head><body><header><a href='{{url_for("logout")}}'>Logout</a><a href='{{url_for("home")}}'>Dashboard</a><strong>BARYA MEDICAL ACADEMY</strong></header><main>{% with messages=get_flashed_messages() %}{% for m in messages %}<div class=flash>{{m}}</div>{% endfor %}{% endwith %}{{body|safe}}</main></body></html>"""


def db():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured in Railway Variables.")
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=10)


def init_db():
    statements = [
        "CREATE TABLE IF NOT EXISTS books (id BIGSERIAL PRIMARY KEY, title TEXT NOT NULL, author TEXT DEFAULT '', edition TEXT DEFAULT '', description TEXT DEFAULT '', created_at TIMESTAMPTZ DEFAULT NOW())",
        "CREATE TABLE IF NOT EXISTS chapters (id BIGSERIAL PRIMARY KEY, book_id BIGINT NOT NULL REFERENCES books(id) ON DELETE CASCADE, title TEXT NOT NULL, chapter_order INTEGER DEFAULT 0, created_at TIMESTAMPTZ DEFAULT NOW())",
        "CREATE TABLE IF NOT EXISTS students (id BIGSERIAL PRIMARY KEY, name TEXT NOT NULL, telegram_id TEXT UNIQUE, phone TEXT DEFAULT '', registered_at TIMESTAMPTZ DEFAULT NOW())",
        "CREATE TABLE IF NOT EXISTS mcqs (id BIGSERIAL PRIMARY KEY, book_id BIGINT REFERENCES books(id) ON DELETE SET NULL, chapter_id BIGINT REFERENCES chapters(id) ON DELETE SET NULL, question TEXT NOT NULL, option_a TEXT NOT NULL, option_b TEXT NOT NULL, option_c TEXT NOT NULL, option_d TEXT NOT NULL, correct_answer CHAR(1) NOT NULL, explanation TEXT DEFAULT '', created_at TIMESTAMPTZ DEFAULT NOW())",
        "CREATE TABLE IF NOT EXISTS quizzes (id BIGSERIAL PRIMARY KEY, title TEXT NOT NULL, book_id BIGINT REFERENCES books(id) ON DELETE SET NULL, question_count INTEGER DEFAULT 0, duration_minutes INTEGER DEFAULT 0, seconds_per_question INTEGER DEFAULT 30, is_active BOOLEAN DEFAULT TRUE, created_at TIMESTAMPTZ DEFAULT NOW())",
        "CREATE TABLE IF NOT EXISTS results (id BIGSERIAL PRIMARY KEY, student_id BIGINT REFERENCES students(id) ON DELETE SET NULL, quiz_id BIGINT REFERENCES quizzes(id) ON DELETE SET NULL, score NUMERIC(8,2) DEFAULT 0, total NUMERIC(8,2) DEFAULT 0, percentage NUMERIC(5,2) DEFAULT 0, passed BOOLEAN DEFAULT FALSE, created_at TIMESTAMPTZ DEFAULT NOW())",
        "CREATE TABLE IF NOT EXISTS payments (id BIGSERIAL PRIMARY KEY, student_id BIGINT REFERENCES students(id) ON DELETE SET NULL, amount NUMERIC(10,2) NOT NULL, currency TEXT DEFAULT 'AFN', note TEXT DEFAULT '', paid_at TIMESTAMPTZ DEFAULT NOW())"
    ]
    with db() as conn:
        with conn.cursor() as cur:
            for sql in statements:
                cur.execute(sql)


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("home"))
        return fn(*args, **kwargs)
    return wrapper


def page(body, **context):
    return render_template_string(LAYOUT, body=render_template_string(body, **context))


@app.route("/", methods=["GET", "POST"])
def home():
    if not ADMIN_PASSWORD or not app.secret_key:
        return "Admin security variables are not configured.", 503
    if session.get("admin_logged_in"):
        return redirect(url_for("dashboard"))
    error = ""
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session.clear()
            session["admin_logged_in"] = True
            return redirect(url_for("dashboard"))
        error = "Incorrect password"
    return render_template_string(LOGIN, error=error)


@app.route("/dashboard")
@login_required
def dashboard():
    try:
        init_db()
        with db() as conn, conn.cursor() as cur:
            counts = {}
            for table, key in [("books", "books"), ("chapters", "chapters"), ("students", "students"), ("mcqs", "mcqs"), ("quizzes", "quizzes"), ("results", "results"), ("payments", "payments")]:
                cur.execute(f"SELECT COUNT(*) AS n FROM {table}")
                counts[key] = cur.fetchone()["n"]
        body = """<section class=card><h2>Welcome to BMA Management System</h2><p class=small>Manage your academy from one place.</p></section><section class='grid'>{% for label,key in [('Books','books'),('Chapters','chapters'),('Students','students'),('MCQs','mcqs'),('Quizzes','quizzes'),('Results','results'),('Payments','payments')]}<div class=card><h3>{{label}}</h3><div class=stat>{{counts[key]}}</div></div>{% endfor %}</section><section class=card><h3>Management Sections</h3><div class=grid>{% for label,endpoint in [('Books Management','books'),('Students Management','students'),('MCQ Bank','mcqs'),('Quiz Management','quizzes'),('Results','results'),('Payments','payments')]}<a class=menu href='{{url_for(endpoint)}}'>{{label}}</a>{% endfor %}</div></section>"""
        return page(body, counts=counts)
    except Exception as e:
        return page("<section class=card><h2>Database connection problem</h2><p>{{message}}</p><p class=small>Check Railway DATABASE_URL reference and deployment logs.</p></section>", message=str(e)), 500


@app.route("/books", methods=["GET", "POST"])
@login_required
def books():
    init_db()
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            with db() as conn, conn.cursor() as cur:
                cur.execute("INSERT INTO books(title,author,edition,description) VALUES(%s,%s,%s,%s)", (title, request.form.get("author", "").strip(), request.form.get("edition", "").strip(), request.form.get("description", "").strip()))
            flash("Book added successfully.")
        return redirect(url_for("books"))
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT b.*, COUNT(c.id) AS chapter_count FROM books b LEFT JOIN chapters c ON c.book_id=b.id GROUP BY b.id ORDER BY b.id DESC")
        rows = cur.fetchall()
    body = """<section class=card><h2>Books Management</h2><form method=post><label>Book title *</label><input name=title required><label>Author</label><input name=author><label>Edition</label><input name=edition><label>Description</label><textarea name=description rows=2></textarea><button class=btn>Add Book</button></form></section><section class=card><h3>All Books ({{rows|length}})</h3>{% if rows %}<table><tr><th>Book</th><th>Author / Edition</th><th>Chapters</th><th>Actions</th></tr>{% for b in rows %}<tr><td><strong>{{b.title}}</strong><br><span class=small>{{b.description}}</span></td><td>{{b.author}}<br>{{b.edition}}</td><td>{{b.chapter_count}}</td><td><a class=btn href='{{url_for("chapters",book_id=b.id)}}'>Chapters</a><a class=btn href='{{url_for("edit_book",book_id=b.id)}}'>Edit</a><form method=post action='{{url_for("delete_book",book_id=b.id)}}' style='display:inline' onsubmit='return confirm("Delete this book and its chapters?")'><button class='btn danger'>Delete</button></form></td></tr>{% endfor %}</table>{% else %}<p class=small>No books added yet.</p>{% endif %}</section>"""
    return page(body, rows=rows)


@app.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
@login_required
def edit_book(book_id):
    init_db()
    with db() as conn, conn.cursor() as cur:
        if request.method == "POST":
            cur.execute("UPDATE books SET title=%s,author=%s,edition=%s,description=%s WHERE id=%s", (request.form.get("title", "").strip(), request.form.get("author", "").strip(), request.form.get("edition", "").strip(), request.form.get("description", "").strip(), book_id))
            flash("Book updated.")
            return redirect(url_for("books"))
        cur.execute("SELECT * FROM books WHERE id=%s", (book_id,))
        book = cur.fetchone()
    if not book:
        return "Book not found", 404
    body = """<section class=card><h2>Edit Book</h2><form method=post><label>Title *</label><input name=title value='{{book.title}}' required><label>Author</label><input name=author value='{{book.author}}'><label>Edition</label><input name=edition value='{{book.edition}}'><label>Description</label><textarea name=description>{{book.description}}</textarea><button class=btn>Save Changes</button><a class=btn href='{{url_for("books")}}'>Cancel</a></form></section>"""
    return page(body, book=book)


@app.route("/books/<int:book_id>/delete", methods=["POST"])
@login_required
def delete_book(book_id):
    init_db()
    with db() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM books WHERE id=%s", (book_id,))
    flash("Book deleted.")
    return redirect(url_for("books"))


@app.route("/books/<int:book_id>/chapters", methods=["GET", "POST"])
@login_required
def chapters(book_id):
    init_db()
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM books WHERE id=%s", (book_id,))
        book = cur.fetchone()
        if not book:
            return "Book not found", 404
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            if title:
                cur.execute("INSERT INTO chapters(book_id,title,chapter_order) VALUES(%s,%s,%s)", (book_id, title, request.form.get("chapter_order") or 0))
                flash("Chapter added.")
            return redirect(url_for("chapters", book_id=book_id))
        cur.execute("SELECT * FROM chapters WHERE book_id=%s ORDER BY chapter_order,id", (book_id,))
        rows = cur.fetchall()
    body = """<section class=card><h2>Chapters: {{book.title}}</h2><form method=post><label>Chapter title *</label><input name=title required><label>Order number</label><input type=number name=chapter_order value=0><button class=btn>Add Chapter</button></form></section><section class=card><h3>Chapter List</h3>{% for c in rows %}<p>{{c.chapter_order}}. {{c.title}} <form method=post action='{{url_for("delete_chapter",chapter_id=c.id)}}' style='display:inline' onsubmit='return confirm("Delete chapter?")'><button class='btn danger'>Delete</button></form></p>{% else %}<p class=small>No chapters added yet.</p>{% endfor %}<a class=btn href='{{url_for("books")}}'>Back to Books</a></section>"""
    return page(body, book=book, rows=rows)


@app.route("/chapters/<int:chapter_id>/delete", methods=["POST"])
@login_required
def delete_chapter(chapter_id):
    init_db()
    with db() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM chapters WHERE id=%s", (chapter_id,))
    flash("Chapter deleted.")
    return redirect(url_for("books"))


# These sections are reserved for the next implementation phase.
@app.route("/students")
@login_required
def students():
    return page("<section class=card><h2>Students Management</h2><p>This module will be enabled in the next build phase.</p></section>")

@app.route("/mcqs")
@login_required
def mcqs():
    return page("<section class=card><h2>MCQ Bank</h2><p>This module will be enabled in the next build phase.</p></section>")

@app.route("/quizzes")
@login_required
def quizzes():
    return page("<section class=card><h2>Quiz Management</h2><p>This module will be enabled in the next build phase.</p></section>")

@app.route("/results")
@login_required
def results():
    return page("<section class=card><h2>Results & Ranking</h2><p>This module will be enabled in the next build phase.</p></section>")

@app.route("/payments")
@login_required
def payments():
    return page("<section class=card><h2>Payments & Subscriptions</h2><p>This module will be enabled in the next build phase.</p></section>")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)