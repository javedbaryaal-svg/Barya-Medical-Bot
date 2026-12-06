
import os
from functools import wraps
from flask import Flask, render_template_string, request, redirect, url_for, session, flash
import psycopg
from psycopg.rows import dict_row

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
DATABASE_URL = os.environ.get("DATABASE_URL", "")

STYLE = """
<style>
*{box-sizing:border-box}
body{margin:0;font-family:Arial,sans-serif;background:#f1f5f9;color:#1e293b}
header{background:#075e45;color:white;padding:18px}
header a{color:white;float:right;margin-left:15px;text-decoration:none}
main{max-width:1100px;margin:22px auto;padding:14px}
.card{background:white;padding:18px;border-radius:12px;margin-bottom:16px;box-shadow:0 2px 8px #0001}
h2,h3{color:#075e45}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
.stat{font-size:28px;font-weight:bold}
input,textarea,select{width:100%;padding:11px;margin:6px 0 12px;border:1px solid #cbd5e1;border-radius:8px;background:white}
label{font-weight:bold}
.btn{display:inline-block;background:#075e45;color:white;padding:10px 14px;border:0;border-radius:8px;text-decoration:none;cursor:pointer;margin:4px}
.danger{background:#b91c1c}
table{width:100%;border-collapse:collapse}
td,th{text-align:left;padding:10px;border-bottom:1px solid #ddd;vertical-align:top}
.small{color:#64748b;font-size:13px}
.flash{background:#dcfce7;padding:12px;border-radius:8px;margin-bottom:12px}
@media(max-width:600px){table{font-size:12px}td,th{padding:6px}}
</style>
"""

LAYOUT = """
<!doctype html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BMA Admin Panel</title>
""" + STYLE + """
</head>
<body>
<header>
<a href="{{url_for('logout')}}">Logout</a>
<a href="{{url_for('dashboard')}}">Dashboard</a>
<strong>BARYA MEDICAL ACADEMY</strong>
</header>
<main>
{% with messages=get_flashed_messages() %}
{% for m in messages %}
<div class="flash">{{m}}</div>
{% endfor %}
{% endwith %}
{{body|safe}}
</main>
</body>
</html>
"""

def db():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is missing")
    return psycopg.connect(
        DATABASE_URL,
        row_factory=dict_row,
        connect_timeout=10
    )

def init_db():
    statements = [
        """CREATE TABLE IF NOT EXISTS books (
        id BIGSERIAL PRIMARY KEY,
        title TEXT NOT NULL,
        author TEXT DEFAULT '',
        edition TEXT DEFAULT '',
        description TEXT DEFAULT '',
        created_at TIMESTAMPTZ DEFAULT NOW())""",

        """CREATE TABLE IF NOT EXISTS chapters (
        id BIGSERIAL PRIMARY KEY,
        book_id BIGINT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        chapter_order INTEGER DEFAULT 0,
        created_at TIMESTAMPTZ DEFAULT NOW())""",

        """CREATE TABLE IF NOT EXISTS students (
        id BIGSERIAL PRIMARY KEY,
        name TEXT NOT NULL,
        telegram_id TEXT UNIQUE,
        phone TEXT DEFAULT '',
        registered_at TIMESTAMPTZ DEFAULT NOW())""",

        """CREATE TABLE IF NOT EXISTS mcqs (
        id BIGSERIAL PRIMARY KEY,
        book_id BIGINT REFERENCES books(id) ON DELETE SET NULL,
        chapter_id BIGINT REFERENCES chapters(id) ON DELETE SET NULL,
        question TEXT NOT NULL,
        option_a TEXT NOT NULL,
        option_b TEXT NOT NULL,
        option_c TEXT NOT NULL,
        option_d TEXT NOT NULL,
        correct_answer CHAR(1) NOT NULL,
        explanation TEXT DEFAULT '',
        created_at TIMESTAMPTZ DEFAULT NOW())""",

        """CREATE TABLE IF NOT EXISTS quizzes (
        id BIGSERIAL PRIMARY KEY,
        title TEXT NOT NULL,
        book_id BIGINT REFERENCES books(id) ON DELETE SET NULL,
        question_count INTEGER DEFAULT 0,
        duration_minutes INTEGER DEFAULT 0,
        seconds_per_question INTEGER DEFAULT 30,
        is_active BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMPTZ DEFAULT NOW())""",

        """CREATE TABLE IF NOT EXISTS results (
        id BIGSERIAL PRIMARY KEY,
        student_id BIGINT REFERENCES students(id) ON DELETE SET NULL,
        quiz_id BIGINT REFERENCES quizzes(id) ON DELETE SET NULL,
        score NUMERIC(8,2) DEFAULT 0,
        total NUMERIC(8,2) DEFAULT 0,
        percentage NUMERIC(5,2) DEFAULT 0,
        passed BOOLEAN DEFAULT FALSE,
        created_at TIMESTAMPTZ DEFAULT NOW())""",

        """CREATE TABLE IF NOT EXISTS payments (
        id BIGSERIAL PRIMARY KEY,
        student_id BIGINT REFERENCES students(id) ON DELETE SET NULL,
        amount NUMERIC(10,2) NOT NULL,
        currency TEXT DEFAULT 'AFN',
        note TEXT DEFAULT '',
        paid_at TIMESTAMPTZ DEFAULT NOW())"""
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
    return render_template_string(
        LAYOUT,
        body=render_template_string(body, **context)
    )

@app.route("/", methods=["GET", "POST"])
def home():
    if not ADMIN_PASSWORD or not app.secret_key:
        return "Admin security variables are missing.", 503

    if session.get("admin_logged_in"):
        return redirect(url_for("dashboard"))

    error = ""
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session.clear()
            session["admin_logged_in"] = True
            return redirect(url_for("dashboard"))
        error = "Incorrect password"

    body = """
    <section class="card">
    <h2>BARYA MEDICAL ACADEMY</h2>
    <h3>Admin Login</h3>
    <p style="color:red">{{error}}</p>
    <form method="post">
    <input type="password" name="password"
    placeholder="Admin Password" required>
    <button class="btn">Login</button>
    </form>
    </section>
    """
    return render_template_string(
        LAYOUT,
        body=render_template_string(body, error=error)
    )

@app.route("/dashboard")
@login_required
def dashboard():
    try:
        init_db()
        counts = {}

        with db() as conn:
            with conn.cursor() as cur:
                for table in [
                    "books", "chapters", "students",
                    "mcqs", "quizzes", "results", "payments"
                ]:
                    cur.execute(f"SELECT COUNT(*) AS n FROM {table}")
                    counts[table] = cur.fetchone()["n"]

        body = """
        <section class="card">
        <h2>Welcome to BMA Management System</h2>
        <p class="small">Academy Management Dashboard</p>
        </section>

        <section class="grid">
        {% for label,key in [
            ('Books','books'),('Chapters','chapters'),
            ('Students','students'),('MCQs','mcqs'),
            ('Quizzes','quizzes'),('Results','results'),
            ('Payments','payments')
        ] %}
        <div class="card">
        <h3>{{label}}</h3>
        <div class="stat">{{counts[key]}}</div>
        </div>
        {% endfor %}
        </section>

        <section class="card">
        <h3>Management Sections</h3>
        <a class="btn" href="{{url_for('books')}}">Books</a>
        <a class="btn" href="{{url_for('students')}}">Students</a>
        <a class="btn" href="{{url_for('mcqs')}}">MCQs</a>
        <a class="btn" href="{{url_for('quizzes')}}">Quizzes</a>
        <a class="btn" href="{{url_for('results')}}">Results</a>
        <a class="btn" href="{{url_for('payments')}}">Payments</a>
        </section>
        """
        return page(body, counts=counts)

    except Exception as e:
        app.logger.exception("Dashboard database error")
        return page(
            "<section class='card'><h2>Database Error</h2><p>{{message}}</p></section>",
            message=str(e)
        ), 500

@app.route("/books", methods=["GET", "POST"])
@login_required
def books():
    init_db()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            with db() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """INSERT INTO books
                        (title,author,edition,description)
                        VALUES (%s,%s,%s,%s)""",
                        (
                            title,
                            request.form.get("author", "").strip(),
                            request.form.get("edition", "").strip(),
                            request.form.get("description", "").strip()
                        )
                    )
            flash("Book added successfully.")
        return redirect(url_for("books"))

    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT b.*, COUNT(c.id) AS chapter_count
                FROM books b LEFT JOIN chapters c
                ON c.book_id=b.id
                GROUP BY b.id ORDER BY b.id DESC
            """)
            rows = cur.fetchall()

    body = """
    <section class="card">
    <h2>Books Management</h2>
    <form method="post">
    <label>Book Title *</label>
    <input name="title" required>
    <label>Author</label>
    <input name="author">
    <label>Edition</label>
    <input name="edition">
    <label>Description</label>
    <textarea name="description"></textarea>
    <button class="btn">Add Book</button>
    </form>
    </section>

    <section class="card">
    <h3>All Books</h3>
    <table>
    <tr><th>Book</th><th>Author</th><th>Chapters</th><th>Action</th></tr>
    {% for b in rows %}
    <tr>
    <td>{{b.title}}</td>
    <td>{{b.author}}</td>
    <td>{{b.chapter_count}}</td>
    <td>
    <a class="btn" href="{{url_for('chapters',book_id=b.id)}}">Chapters</a>
    <form method="post" action="{{url_for('delete_book',book_id=b.id)}}" style="display:inline">
    <button class="btn danger" onclick="return confirm('Delete this book?')">Delete</button>
    </form>
    </td>
    </tr>
    {% else %}
    <tr><td colspan="4">No books yet.</td></tr>
    {% endfor %}
    </table>
    </section>
    """
    return page(body, rows=rows)

@app.route("/books/<int:book_id>/chapters", methods=["GET", "POST"])
@login_required
def chapters(book_id):
    init_db()

    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM books WHERE id=%s", (book_id,))
            book = cur.fetchone()

            if not book:
                return "Book not found", 404

            if request.method == "POST":
                title = request.form.get("title", "").strip()
                if title:
                    cur.execute(
                        """INSERT INTO chapters
                        (book_id,title,chapter_order)
                        VALUES (%s,%s,%s)""",
                        (
                            book_id,
                            title,
                            request.form.get("chapter_order") or 0
                        )
                    )
                    flash("Chapter added successfully.")
                return redirect(url_for("chapters", book_id=book_id))

            cur.execute(
                """SELECT * FROM chapters
                WHERE book_id=%s ORDER BY chapter_order,id""",
                (book_id,)
            )
            rows = cur.fetchall()

    body = """
    <section class="card">
    <h2>Chapters: {{book.title}}</h2>
    <form method="post">
    <label>Chapter Title *</label>
    <input name="title" required>
    <label>Order</label>
    <input type="number" name="chapter_order" value="0">
    <button class="btn">Add Chapter</button>
    </form>
    </section>

    <section class="card">
    <h3>Chapter List</h3>
    {% for c in rows %}
    <p>{{c.chapter_order}}. {{c.title}}</p>
    {% else %}
    <p>No chapters yet.</p>
    {% endfor %}
    <a class="btn" href="{{url_for('books')}}">Back to Books</a>
    </section>
    """
    return page(body, book=book, rows=rows)

@app.route("/books/<int:book_id>/delete", methods=["POST"])
@login_required
def delete_book(book_id):
    init_db()
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM books WHERE id=%s", (book_id,))
    flash("Book deleted.")
    return redirect(url_for("books"))

@app.route("/mcqs", methods=["GET", "POST"])
@login_required
def mcqs():
    init_db()

    if request.method == "POST":
        question = request.form.get("question", "").strip()
        options = [
            request.form.get("option_a", "").strip(),
            request.form.get("option_b", "").strip(),
            request.form.get("option_c", "").strip(),
            request.form.get("option_d", "").strip()
        ]
        correct = request.form.get("correct_answer", "").upper()
        book_id = request.form.get("book_id") or None
        chapter_id = request.form.get("chapter_id") or None
        explanation = request.form.get("explanation", "").strip()

        if not question or not all(options):
            flash("Question and all four options are required.")
            return redirect(url_for("mcqs"))

        if correct not in ["A", "B", "C", "D"]:
            flash("Select the correct answer.")
            return redirect(url_for("mcqs"))

        with db() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO mcqs
                    (book_id, chapter_id, question,
                     option_a, option_b, option_c, option_d,
                     correct_answer, explanation)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (
                    book_id, chapter_id, question,
                    options[0], options[1], options[2], options[3],
                    correct, explanation
                ))

        flash("MCQ added successfully.")
        return redirect(url_for("mcqs"))

    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM books ORDER BY title")
            books_list = cur.fetchall()

            cur.execute("""
                SELECT c.*, b.title AS book_title
                FROM chapters c
                JOIN books b ON b.id=c.book_id
                ORDER BY b.title,c.chapter_order,c.id
            """)
            chapters_list = cur.fetchall()

            cur.execute("""
                SELECT m.*, b.title AS book_title,
                       c.title AS chapter_title
                FROM mcqs m
                LEFT JOIN books b ON b.id=m.book_id
                LEFT JOIN chapters c ON c.id=m.chapter_id
                ORDER BY m.id DESC
            """)
            rows = cur.fetchall()

    body = """
    <section class="card">
    <h2>MCQ Bank Management</h2>
    <form method="post">

    <label>Select Book</label>
    <select name="book_id">
    <option value="">Select Book</option>
    {% for b in books_list %}
    <option value="{{b.id}}">{{b.title}}</option>
    {% endfor %}
    </select>

    <label>Select Chapter</label>
    <select name="chapter_id">
    <option value="">Select Chapter</option>
    {% for c in chapters_list %}
    <option value="{{c.id}}">{{c.book_title}} - {{c.title}}</option>
    {% endfor %}
    </select>

    <label>Question *</label>
    <textarea name="question" rows="4" required></textarea>

    <label>Option A *</label>
    <input name="option_a" required>

    <label>Option B *</label>
    <input name="option_b" required>

    <label>Option C *</label>
    <input name="option_c" required>

    <label>Option D *</label>
    <input name="option_d" required>

    <label>Correct Answer *</label>
    <select name="correct_answer" required>
    <option value="">Select Answer</option>
    <option value="A">Option A</option>
    <option value="B">Option B</option>
    <option value="C">Option C</option>
    <option value="D">Option D</option>
    </select>

    <label>Explanation</label>
    <textarea name="explanation" rows="4"></textarea>

    <button class="btn" type="submit">Add MCQ</button>
    </form>
    </section>

    <section class="card">
    <h2>All MCQs ({{rows|length}})</h2>
    {% for m in rows %}
    <div class="card">
    <p><strong>Book:</strong> {{m.book_title or 'Not selected'}}</p>
    <p><strong>Chapter:</strong> {{m.chapter_title or 'Not selected'}}</p>
    <h3>{{m.question}}</h3>
    <p>A. {{m.option_a}}</p>
    <p>B. {{m.option_b}}</p>
    <p>C. {{m.option_c}}</p>
    <p>D. {{m.option_d}}</p>
    <p><strong>Correct Answer:</strong> {{m.correct_answer}}</p>
    <p><strong>Explanation:</strong> {{m.explanation}}</p>

    <form method="post" action="{{url_for('delete_mcq',mcq_id=m.id)}}">
    <button class="btn danger" onclick="return confirm('Delete this MCQ?')">Delete MCQ</button>
    </form>
    </div>
    {% else %}
    <p>No MCQs added yet.</p>
    {% endfor %}
    </section>
    """

    return page(
        body,
        books_list=books_list,
        chapters_list=chapters_list,
        rows=rows
    )

@app.route("/mcqs/<int:mcq_id>/delete", methods=["POST"])
@login_required
def delete_mcq(mcq_id):
    init_db()
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM mcqs WHERE id=%s", (mcq_id,))
    flash("MCQ deleted successfully.")
    return redirect(url_for("mcqs"))

@app.route("/students")
@login_required
def students():
    return page("<section class='card'><h2>Students Management</h2><p>Student management will be implemented next.</p></section>")

@app.route("/quizzes")
@login_required
def quizzes():
    return page("<section class='card'><h2>Quiz Management</h2><p>Quiz management will be implemented next.</p></section>")

@app.route("/results")
@login_required
def results():
    return page("<section class='card'><h2>Results & Ranking</h2><p>Results management will be implemented next.</p></section>")

@app.route("/payments")
@login_required
def payments():
    return page("<section class='card'><h2>Payments & Subscriptions</h2><p>Payments management will be implemented next.</p></section>")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
