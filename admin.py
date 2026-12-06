import os
import re
import json
import uuid
import tempfile
from pathlib import Path
from functools import wraps

from flask import (
    Flask, render_template_string, request, redirect, url_for,
    session, flash
)
import psycopg
from psycopg.rows import dict_row
from docx import Document

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
DATABASE_URL = os.environ.get("DATABASE_URL", "")

# -------------------- DESIGN --------------------
STYLE = """
<style>
*{box-sizing:border-box}body{margin:0;font-family:Arial,sans-serif;background:#f1f5f9;color:#1e293b}
header{background:#075e45;color:white;padding:16px 20px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
header strong{margin-right:auto}header a{color:white;text-decoration:none}
main{max-width:1150px;margin:20px auto;padding:0 14px}
.card{background:white;padding:18px;border-radius:12px;margin-bottom:16px;box-shadow:0 2px 8px #0001}
h1,h2,h3{margin-top:0}h2,h3{color:#075e45}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}
.stat{font-size:28px;font-weight:bold}.btn{display:inline-block;background:#075e45;color:white;padding:10px 14px;border-radius:8px;text-decoration:none;border:0;cursor:pointer;margin:4px 3px 4px 0}
.danger{background:#b91c1c}.secondary{background:#475569}
input,textarea,select{width:100%;padding:11px;border:1px solid #cbd5e1;border-radius:8px;margin:5px 0 12px;background:white}
label{font-weight:bold;font-size:14px}table{width:100%;border-collapse:collapse}
th,td{text-align:left;padding:9px;border-bottom:1px solid #e2e8f0;vertical-align:top}th{color:#075e45}
.small{color:#64748b;font-size:13px}.flash{background:#dcfce7;padding:10px;border-radius:8px;margin-bottom:12px}
.menu{display:block;background:white;color:#075e45;border:1px solid #dbe4e1;padding:14px;text-align:center;font-weight:bold;border-radius:8px;text-decoration:none}
.correct{color:#087443;font-weight:bold}.wrap{overflow-x:auto}
@media(max-width:600px){table{font-size:13px}th,td{padding:7px}header{gap:12px}}
</style>
"""

LOGIN = """<!doctype html><html><head><meta name=viewport content='width=device-width, initial-scale=1'>""" + STYLE + """
</head><body><main style='max-width:420px;margin:12vh auto'><section class=card style='text-align:center'>
<h2>BARYA MEDICAL ACADEMY</h2><p>Admin Login</p>
{% if error %}<p style='color:#b91c1c'>{{error}}</p>{% endif %}
<form method=post><input type=password name=password placeholder='Enter Admin Password' required>
<button class=btn style='width:100%'>Login</button></form></section></main></body></html>"""

LAYOUT = """<!doctype html><html><head><meta name=viewport content='width=device-width, initial-scale=1'>
<title>BMA Admin Panel</title>""" + STYLE + """</head><body><header>
<a href="{{url_for('dashboard')}}">Dashboard</a>
<a href="{{url_for('books')}}">Books</a>
<a href="{{url_for('mcqs')}}">MCQs</a>
<a href="{{url_for('quizzes')}}">Quizzes</a>
<a href="{{url_for('students')}}">Students</a>
<a href="{{url_for('results')}}">Results</a>
<a href="{{url_for('payments')}}">Payments</a>
<a href="{{url_for('logout')}}">Logout</a>
<strong>BARYA MEDICAL ACADEMY</strong></header><main>
{% with messages=get_flashed_messages() %}{% for m in messages %}<div class=flash>{{m}}</div>{% endfor %}{% endwith %}
{{body|safe}}</main></body></html>"""

def db():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured in Railway Variables.")
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=10)

def init_db():
    # CREATE IF NOT EXISTS preserves all existing records and tables.
    statements = [
        "CREATE TABLE IF NOT EXISTS books (id BIGSERIAL PRIMARY KEY, title TEXT NOT NULL, author TEXT DEFAULT '', edition TEXT DEFAULT '', description TEXT DEFAULT '', created_at TIMESTAMPTZ DEFAULT NOW())",
        "CREATE TABLE IF NOT EXISTS chapters (id BIGSERIAL PRIMARY KEY, book_id BIGINT NOT NULL REFERENCES books(id) ON DELETE CASCADE, title TEXT NOT NULL, chapter_order INTEGER DEFAULT 0, created_at TIMESTAMPTZ DEFAULT NOW())",
        "CREATE TABLE IF NOT EXISTS students (id BIGSERIAL PRIMARY KEY, name TEXT NOT NULL, telegram_id TEXT UNIQUE, phone TEXT DEFAULT '', registered_at TIMESTAMPTZ DEFAULT NOW())",
        "CREATE TABLE IF NOT EXISTS mcqs (id BIGSERIAL PRIMARY KEY, book_id BIGINT REFERENCES books(id) ON DELETE SET NULL, chapter_id BIGINT REFERENCES chapters(id) ON DELETE SET NULL, question TEXT NOT NULL, option_a TEXT NOT NULL, option_b TEXT NOT NULL, option_c TEXT NOT NULL, option_d TEXT NOT NULL, correct_answer CHAR(1) NOT NULL, explanation TEXT DEFAULT '', created_at TIMESTAMPTZ DEFAULT NOW())",
        "CREATE TABLE IF NOT EXISTS quizzes (id BIGSERIAL PRIMARY KEY, title TEXT NOT NULL, book_id BIGINT REFERENCES books(id) ON DELETE SET NULL, question_count INTEGER DEFAULT 0, duration_minutes INTEGER DEFAULT 0, seconds_per_question INTEGER DEFAULT 30, is_active BOOLEAN DEFAULT TRUE, created_at TIMESTAMPTZ DEFAULT NOW())",
        "CREATE TABLE IF NOT EXISTS results (id BIGSERIAL PRIMARY KEY, student_id BIGINT REFERENCES students(id) ON DELETE SET NULL, quiz_id BIGINT REFERENCES quizzes(id) ON DELETE SET NULL, score NUMERIC(8,2) DEFAULT 0, total NUMERIC(8,2) DEFAULT 0, percentage NUMERIC(5,2) DEFAULT 0, passed BOOLEAN DEFAULT FALSE, created_at TIMESTAMPTZ DEFAULT NOW())",
        "CREATE TABLE IF NOT EXISTS payments (id BIGSERIAL PRIMARY KEY, student_id BIGINT REFERENCES students(id) ON DELETE SET NULL, amount NUMERIC(10,2) NOT NULL, currency TEXT DEFAULT 'AFN', note TEXT DEFAULT '', paid_at TIMESTAMPTZ DEFAULT NOW())"
    ]
    with db() as conn, conn.cursor() as cur:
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
    init_db()
    with db() as conn, conn.cursor() as cur:
        counts = {}
        for table in ("books","chapters","students","mcqs","quizzes","results","payments"):
            cur.execute(f"SELECT COUNT(*) AS n FROM {table}")
            counts[table] = cur.fetchone()["n"]
    body = """<section class=card><h2>BMA Management System</h2><p class=small>د اکاډمۍ د مدیریت عمومي پاڼه</p></section>
    <section class=grid>{% for label,key in [('Books','books'),('Chapters','chapters'),('Students','students'),('MCQs','mcqs'),('Quizzes','quizzes'),('Results','results'),('Payments','payments')] %}
    <div class=card><h3>{{label}}</h3><div class=stat>{{counts[key]}}</div></div>{% endfor %}</section>
    <section class=card><h3>Management</h3><div class=grid>
    {% for label,ep in [('Books Management','books'),('MCQ Bank','mcqs'),('Import MCQs from Word','import_mcqs'),('Quiz Management','quizzes'),('Students','students'),('Results','results'),('Payments','payments')] %}
    <a class=menu href='{{url_for(ep)}}'>{{label}}</a>{% endfor %}</div></section>"""
    return page(body, counts=counts)

# -------------------- BOOKS & CHAPTERS --------------------
@app.route("/books", methods=["GET","POST"])
@login_required
def books():
    init_db()
    if request.method == "POST":
        title = request.form.get("title","").strip()
        if title:
            with db() as conn, conn.cursor() as cur:
                cur.execute("INSERT INTO books(title,author,edition,description) VALUES(%s,%s,%s,%s)",
                    (title,request.form.get("author","").strip(),request.form.get("edition","").strip(),request.form.get("description","").strip()))
            flash("Book added.")
        return redirect(url_for("books"))
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT b.*,COUNT(c.id) AS chapter_count FROM books b LEFT JOIN chapters c ON c.book_id=b.id GROUP BY b.id ORDER BY b.id DESC")
        rows=cur.fetchall()
    body="""<section class=card><h2>Books Management</h2><form method=post>
    <label>Book title *</label><input name=title required><label>Author</label><input name=author>
    <label>Edition</label><input name=edition><label>Description</label><textarea name=description></textarea>
    <button class=btn>Add Book</button></form></section><section class=card><h3>All Books</h3><div class=wrap><table>
    <tr><th>Book</th><th>Author / Edition</th><th>Chapters</th><th>Actions</th></tr>
    {% for b in rows %}<tr><td><b>{{b.title}}</b><br>{{b.description}}</td><td>{{b.author}}<br>{{b.edition}}</td><td>{{b.chapter_count}}</td>
    <td><a class=btn href='{{url_for("chapters",book_id=b.id)}}'>Chapters</a><a class=btn href='{{url_for("edit_book",book_id=b.id)}}'>Edit</a>
    <form method=post action='{{url_for("delete_book",book_id=b.id)}}' style='display:inline' onsubmit='return confirm("Delete book?")'><button class="btn danger">Delete</button></form></td></tr>{% else %}<tr><td colspan=4>No books.</td></tr>{% endfor %}</table></div></section>"""
    return page(body,rows=rows)

@app.route("/books/<int:book_id>/edit",methods=["GET","POST"])
@login_required
def edit_book(book_id):
    init_db()
    with db() as conn, conn.cursor() as cur:
        if request.method=="POST":
            cur.execute("UPDATE books SET title=%s,author=%s,edition=%s,description=%s WHERE id=%s",
                (request.form.get("title","").strip(),request.form.get("author","").strip(),request.form.get("edition","").strip(),request.form.get("description","").strip(),book_id))
            flash("Book updated.")
            return redirect(url_for("books"))
        cur.execute("SELECT * FROM books WHERE id=%s",(book_id,))
        book=cur.fetchone()
    if not book: return "Book not found",404
    body="""<section class=card><h2>Edit Book</h2><form method=post><label>Title</label><input name=title value="{{book.title}}" required>
    <label>Author</label><input name=author value="{{book.author}}"><label>Edition</label><input name=edition value="{{book.edition}}">
    <label>Description</label><textarea name=description>{{book.description}}</textarea><button class=btn>Save</button></form></section>"""
    return page(body,book=book)

@app.route("/books/<int:book_id>/delete",methods=["POST"])
@login_required
def delete_book(book_id):
    init_db()
    with db() as conn, conn.cursor() as cur: cur.execute("DELETE FROM books WHERE id=%s",(book_id,))
    flash("Book deleted. Related chapters are removed by the database relationship.")
    return redirect(url_for("books"))

@app.route("/books/<int:book_id>/chapters",methods=["GET","POST"])
@login_required
def chapters(book_id):
    init_db()
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM books WHERE id=%s",(book_id,)); book=cur.fetchone()
        if not book: return "Book not found",404
        if request.method=="POST":
            title=request.form.get("title","").strip()
            if title:
                cur.execute("INSERT INTO chapters(book_id,title,chapter_order) VALUES(%s,%s,%s)",(book_id,title,int(request.form.get("chapter_order") or 0)))
                flash("Chapter added.")
            return redirect(url_for("chapters",book_id=book_id))
        cur.execute("SELECT * FROM chapters WHERE book_id=%s ORDER BY chapter_order,id",(book_id,)); rows=cur.fetchall()
    body="""<section class=card><h2>Chapters: {{book.title}}</h2><form method=post><label>Chapter title</label><input name=title required>
    <label>Order number</label><input type=number name=chapter_order value=0><button class=btn>Add Chapter</button></form></section>
    <section class=card><h3>Chapter List</h3>{% for c in rows %}<p>{{c.chapter_order}}. {{c.title}}
    <form method=post action='{{url_for("delete_chapter",chapter_id=c.id)}}' style='display:inline' onsubmit='return confirm("Delete chapter?")'><button class="btn danger">Delete</button></form></p>
    {% else %}<p class=small>No chapters.</p>{% endfor %}</section>"""
    return page(body,book=book,rows=rows)

@app.route("/chapters/<int:chapter_id>/delete",methods=["POST"])
@login_required
def delete_chapter(chapter_id):
    init_db()
    with db() as conn, conn.cursor() as cur: cur.execute("DELETE FROM chapters WHERE id=%s",(chapter_id,))
    flash("Chapter deleted.")
    return redirect(url_for("books"))

# -------------------- WORD DOCX PARSER & IMPORT --------------------
Q_RE = re.compile(r"^\s*(\d+)\s*[.)-]\s*(.+?)\s*$")
O_RE = re.compile(r"^\s*([A-Da-d])\s*[.)]\s*(.*?)\s*$")
MARK_RE = re.compile(r"[✓✔☑]")

class ImportFormatError(ValueError): pass

def parse_docx(path):
    doc=Document(str(path))
    lines=[p.text.strip() for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                lines.extend(p.text.strip() for p in cell.paragraphs if p.text.strip())
    questions=[]; current=None; opts={}; correct=[]
    def finish():
        nonlocal current,opts,correct
        if current is None: return
        missing=[x for x in "ABCD" if x not in opts]
        if missing: raise ImportFormatError(f"پوښتنه {current['number']} نیمګړې ده؛ انتخابونه نشته: {', '.join(missing)}")
        if len(correct)!=1: raise ImportFormatError(f"پوښتنه {current['number']} کې باید د سم ځواب لپاره یوازې یوه ✓ نښه وي.")
        current["options"]=[opts[x] for x in "ABCD"]; current["correct_option"]=correct[0]
        questions.append(current); current=None; opts={}; correct=[]
    for line in lines:
        qm=Q_RE.match(line)
        if qm:
            finish(); current={"number":int(qm.group(1)),"question":qm.group(2).strip()}; continue
        om=O_RE.match(line)
        if om and current is not None:
            letter=om.group(1).upper(); raw=om.group(2).strip()
            if letter in opts: raise ImportFormatError(f"پوښتنه {current['number']} کې {letter} انتخاب تکرار شوی.")
            if MARK_RE.search(raw): correct.append(letter)
            opts[letter]=MARK_RE.sub("",raw).strip()
    finish()
    if not questions: raise ImportFormatError("په Word فایل کې پوښتنې ونه موندل شوې.")
    nums=[q["number"] for q in questions]
    if len(nums)!=len(set(nums)): raise ImportFormatError("د پوښتنو شمېرې تکراري دي.")
    return questions

PREVIEW_DIR=Path(tempfile.gettempdir())/"bma_word_previews"
PREVIEW_DIR.mkdir(parents=True,exist_ok=True)
MAX_DOCX=5*1024*1024

def norm(s): return re.sub(r"\s+"," ",(s or "").strip()).casefold()

@app.route("/mcqs/import",methods=["GET","POST"])
@login_required
def import_mcqs():
    init_db()
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT id,title FROM books ORDER BY title"); book_rows=cur.fetchall()
        cur.execute("SELECT c.id,c.book_id,c.title,b.title AS book_title FROM chapters c JOIN books b ON b.id=c.book_id ORDER BY b.title,c.chapter_order,c.id"); chapter_rows=cur.fetchall()
    if request.method=="POST" and request.form.get("action")=="upload":
        up=request.files.get("word_file")
        if not up or not up.filename: flash("Word فایل وټاکئ."); return redirect(url_for("import_mcqs"))
        if not up.filename.lower().endswith(".docx"): flash("یوازې .docx فایل منل کېږي؛ .doc لومړی .docx ته واړوئ."); return redirect(url_for("import_mcqs"))
        raw=up.read(MAX_DOCX+1)
        if len(raw)>MAX_DOCX: flash("فایل تر ۵ MB لوی دی."); return redirect(url_for("import_mcqs"))
        token=uuid.uuid4().hex; temp=PREVIEW_DIR/f"{token}.docx"
        try:
            temp.write_bytes(raw); qs=parse_docx(temp)
        except ImportFormatError as e:
            flash(str(e)); return redirect(url_for("import_mcqs"))
        except Exception:
            app.logger.exception("DOCX parse error"); flash("Word فایل نه لوستل کېږي؛ د فایل جوړښت وګورئ."); return redirect(url_for("import_mcqs"))
        finally:
            temp.unlink(missing_ok=True)
        payload={"filename":up.filename,"questions":qs}
        (PREVIEW_DIR/f"{token}.json").write_text(json.dumps(payload,ensure_ascii=False),encoding="utf-8")
        session["bma_import_token"]=token
        session["bma_import_book"]=request.form.get("book_id","")
        session["bma_import_chapter"]=request.form.get("chapter_id","")
        return redirect(url_for("import_mcqs"))
    if request.method=="POST" and request.form.get("action")=="confirm":
        token=request.form.get("token","")
        if not token or token!=session.get("bma_import_token"): flash("Preview ختم شوی؛ فایل بیا پورته کړئ."); return redirect(url_for("import_mcqs"))
        p=PREVIEW_DIR/f"{token}.json"
        if not p.exists(): flash("Preview ونه موندل شو؛ فایل بیا پورته کړئ."); return redirect(url_for("import_mcqs"))
        payload=json.loads(p.read_text(encoding="utf-8"))
        try:
            book_id=int(request.form.get("book_id")) if request.form.get("book_id") else None
            chapter_id=int(request.form.get("chapter_id")) if request.form.get("chapter_id") else None
        except ValueError:
            flash("کتاب یا فصل ناسم دی."); return redirect(url_for("import_mcqs"))
        with db() as conn, conn.cursor() as cur:
            if book_id:
                cur.execute("SELECT id FROM books WHERE id=%s",(book_id,))
                if not cur.fetchone(): flash("کتاب ونه موندل شو."); return redirect(url_for("import_mcqs"))
            if chapter_id:
                cur.execute("SELECT id,book_id FROM chapters WHERE id=%s",(chapter_id,)); ch=cur.fetchone()
                if not ch or (book_id and ch["book_id"]!=book_id): flash("فصل د ټاکل شوي کتاب نه دی."); return redirect(url_for("import_mcqs"))
                if not book_id: book_id=ch["book_id"]
            cur.execute("SELECT question FROM mcqs"); seen={norm(x["question"]) for x in cur.fetchall()}
            inserted=duplicates=0
            for q in payload["questions"]:
                key=norm(q["question"])
                if key in seen: duplicates+=1; continue
                a,b,c,d=q["options"]
                cur.execute("""INSERT INTO mcqs(book_id,chapter_id,question,option_a,option_b,option_c,option_d,correct_answer,explanation)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)""",(book_id,chapter_id,q["question"],a,b,c,d,q["correct_option"],""))
                seen.add(key); inserted+=1
        p.unlink(missing_ok=True); session.pop("bma_import_token",None)
        flash(f"واردول بشپړ شو: {inserted} نوې پوښتنې ثبت شوې؛ {duplicates} تکراري پوښتنې پرېښودل شوې.")
        return redirect(url_for("mcqs"))
    token=session.get("bma_import_token"); payload=None
    if token:
        p=PREVIEW_DIR/f"{token}.json"
        if p.exists(): payload=json.loads(p.read_text(encoding="utf-8"))
        else: session.pop("bma_import_token",None)
    selected_book=session.get("bma_import_book",""); selected_chapter=session.get("bma_import_chapter","")
    body="""<section class=card><h2>Word فایل څخه MCQs واردول</h2>
    <p class=small>یوازې DOCX، تر ۵ MB. د هرې پوښتنې لپاره شمېره، A–D انتخابونه او د سم ځواب ✓ نښه اړینه ده.</p>
    <form method=post enctype=multipart/form-data><input type=hidden name=action value=upload>
    <label>کتاب</label><select name=book_id><option value="">کتاب نه دی ټاکل شوی</option>{% for b in books %}<option value="{{b.id}}" {% if selected_book|string==b.id|string %}selected{% endif %}>{{b.title}}</option>{% endfor %}</select>
    <label>فصل (اختیاري)</label><select name=chapter_id><option value="">فصل نه دی ټاکل شوی</option>{% for c in chapters %}<option value="{{c.id}}" {% if selected_chapter|string==c.id|string %}selected{% endif %}>{{c.book_title}} — {{c.title}}</option>{% endfor %}</select>
    <label>Word فایل</label><input type=file name=word_file accept=".docx" required><button class=btn>فایل ولوله او Preview جوړ کړه</button></form></section>
    {% if payload %}<section class=card><h2>د پوښتنو کتنه</h2><p>فایل: {{payload.filename}} | پوښتنې: {{payload.questions|length}}</p>
    <p class=small>له ثبت مخکې یې وګورئ. تکراري پوښتنې نه ثبتېږي. تشریحات که په فایل کې نه وي، تش پاتې کېږي.</p>
    <form method=post><input type=hidden name=action value=confirm><input type=hidden name=token value="{{token}}">
    <label>کتاب</label><select name=book_id><option value="">کتاب نه دی ټاکل شوی</option>{% for b in books %}<option value="{{b.id}}" {% if selected_book|string==b.id|string %}selected{% endif %}>{{b.title}}</option>{% endfor %}</select>
    <label>فصل</label><select name=chapter_id><option value="">فصل نه دی ټاکل شوی</option>{% for c in chapters %}<option value="{{c.id}}" {% if selected_chapter|string==c.id|string %}selected{% endif %}>{{c.book_title}} — {{c.title}}</option>{% endfor %}</select>
    <button class=btn onclick="return confirm('پوښتنې MCQ Bank ته ثبت شي؟')">تایید او پوښتنې ثبت کړه</button></form>
    {% for q in payload.questions %}<div class=card><h3>{{q.number}}. {{q.question}}</h3>{% for letter,op in [('A',q.options[0]),('B',q.options[1]),('C',q.options[2]),('D',q.options[3])] %}
    <p class="{% if letter==q.correct_option %}correct{% endif %}">{{letter}}. {{op}} {% if letter==q.correct_option %}✓ سم ځواب{% endif %}</p>{% endfor %}</div>{% endfor %}</section>{% endif %}
    <a class=btn href="{{url_for('mcqs')}}">بېرته MCQ Bank ته</a>"""
    return page(body,books=book_rows,chapters=chapter_rows,payload=payload,token=token,selected_book=selected_book,selected_chapter=selected_chapter)

# -------------------- MCQ BANK --------------------
@app.route("/mcqs",methods=["GET","POST"])
@login_required
def mcqs():
    init_db()
    if request.method=="POST":
        try:
            book_id=int(request.form.get("book_id")) if request.form.get("book_id") else None
            chapter_id=int(request.form.get("chapter_id")) if request.form.get("chapter_id") else None
            correct=request.form.get("correct_answer","").upper()
            vals=[request.form.get(f"option_{x.lower()}","").strip() for x in "ABCD"]
            question=request.form.get("question","").strip()
            if not question or not all(vals) or correct not in "ABCD": raise ValueError()
            with db() as conn, conn.cursor() as cur:
                if chapter_id:
                    cur.execute("SELECT book_id FROM chapters WHERE id=%s",(chapter_id,)); row=cur.fetchone()
                    if not row or (book_id and row["book_id"]!=book_id): raise ValueError()
                    if not book_id: book_id=row["book_id"]
                cur.execute("""INSERT INTO mcqs(book_id,chapter_id,question,option_a,option_b,option_c,option_d,correct_answer,explanation)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)""",(book_id,chapter_id,question,*vals,correct,request.form.get("explanation","").strip()))
            flash("MCQ ثبت شو.")
        except ValueError: flash("ټولې پوښتنې/انتخابونه ډک او سم ځواب وټاکئ؛ کتاب او فصل هم وګورئ.")
        return redirect(url_for("mcqs"))
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT id,title FROM books ORDER BY title"); books_list=cur.fetchall()
        cur.execute("SELECT c.id,c.book_id,c.title,b.title AS book_title FROM chapters c JOIN books b ON b.id=c.book_id ORDER BY b.title,c.chapter_order"); chapters_list=cur.fetchall()
        search=request.args.get("q","").strip()
        cur.execute("""SELECT m.*,b.title AS book_title,c.title AS chapter_title FROM mcqs m LEFT JOIN books b ON b.id=m.book_id LEFT JOIN chapters c ON c.id=m.chapter_id
        WHERE (%s='' OR m.question ILIKE %s) ORDER BY m.id DESC LIMIT 100""",(search,"%"+search+"%")); rows=cur.fetchall()
    body="""<section class=card><h2>MCQ Bank</h2><a class=btn href="{{url_for('import_mcqs')}}">Import from Word</a>
    <form method=post><label>Question</label><textarea name=question required></textarea>
    {% for letter in ['A','B','C','D'] %}<label>Option {{letter}}</label><input name="option_{{letter|lower}}" required>{% endfor %}
    <label>Correct answer</label><select name=correct_answer required><option value="">Select</option>{% for x in ['A','B','C','D'] %}<option>{{x}}</option>{% endfor %}</select>
    <label>Book</label><select name=book_id><option value="">None</option>{% for b in books %}<option value="{{b.id}}">{{b.title}}</option>{% endfor %}</select>
    <label>Chapter (optional)</label><select name=chapter_id><option value="">None</option>{% for c in chapters %}<option value="{{c.id}}">{{c.book_title}} — {{c.title}}</option>{% endfor %}</select>
    <label>Explanation (optional)</label><textarea name=explanation></textarea><button class=btn>Add MCQ</button></form></section>
    <section class=card><h3>Saved MCQs (latest 100)</h3><form method=get><input name=q value="{{search}}" placeholder="Search question"><button class=btn>Search</button></form>
    <div class=wrap><table><tr><th>Question</th><th>Book / Chapter</th><th>Correct</th><th>Action</th></tr>
    {% for m in rows %}<tr><td>{{m.question}}<br><span class=small>A. {{m.option_a}} | B. {{m.option_b}} | C. {{m.option_c}} | D. {{m.option_d}}</span></td>
    <td>{{m.book_title or '—'}}<br>{{m.chapter_title or ''}}</td><td>{{m.correct_answer}}</td><td><form method=post action="{{url_for('delete_mcq',mcq_id=m.id)}}" onsubmit="return confirm('Delete this MCQ?')"><button class="btn danger">Delete</button></form></td></tr>
    {% else %}<tr><td colspan=4>No MCQs.</td></tr>{% endfor %}</table></div></section>"""
    return page(body,books=books_list,chapters=chapters_list,rows=rows,search=search)

@app.route("/mcqs/<int:mcq_id>/delete",methods=["POST"])
@login_required
def delete_mcq(mcq_id):
    init_db()
    with db() as conn, conn.cursor() as cur: cur.execute("DELETE FROM mcqs WHERE id=%s",(mcq_id,))
    flash("MCQ deleted.")
    return redirect(url_for("mcqs"))

# -------------------- QUIZZES --------------------
@app.route("/quizzes",methods=["GET","POST"])
@login_required
def quizzes():
    init_db()
    if request.method=="POST":
        title=request.form.get("title","").strip()
        try:
            book_id=int(request.form.get("book_id")) if request.form.get("book_id") else None
            count=int(request.form.get("question_count","0")); seconds=int(request.form.get("seconds_per_question","30"))
            duration=int(request.form.get("duration_minutes","0"))
            if not title or count<1 or seconds<1: raise ValueError()
            with db() as conn, conn.cursor() as cur:
                cur.execute("INSERT INTO quizzes(title,book_id,question_count,duration_minutes,seconds_per_question,is_active) VALUES(%s,%s,%s,%s,%s,TRUE)",(title,book_id,count,duration,seconds))
            flash("Quiz جوړ شو. د Telegram Bot سره د نښلولو لپاره د Bot اړوند تنظیمات جلا پړاو دی.")
        except ValueError: flash("د Quiz نوم، د پوښتنو شمېر او وخت سم ولیکئ.")
        return redirect(url_for("quizzes"))
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT id,title FROM books ORDER BY title"); books_list=cur.fetchall()
        cur.execute("SELECT q.*,b.title AS book_title FROM quizzes q LEFT JOIN books b ON b.id=q.book_id ORDER BY q.id DESC"); rows=cur.fetchall()
    body="""<section class=card><h2>Quiz Management</h2><form method=post><label>Quiz title</label><input name=title required>
    <label>Book (optional)</label><select name=book_id><option value="">All books / not specified</option>{% for b in books %}<option value="{{b.id}}">{{b.title}}</option>{% endfor %}</select>
    <label>Number of questions</label><input type=number name=question_count min=1 value=70 required>
    <label>Seconds per question</label><input type=number name=seconds_per_question min=1 value=30 required>
    <label>Duration in minutes (optional)</label><input type=number name=duration_minutes min=0 value=0>
    <button class=btn>Create Quiz</button></form></section><section class=card><h3>Existing Quizzes</h3><div class=wrap><table>
    <tr><th>Quiz</th><th>Book</th><th>Questions</th><th>Timing</th><th>Status</th><th>Action</th></tr>
    {% for q in rows %}<tr><td>{{q.title}}</td><td>{{q.book_title or '—'}}</td><td>{{q.question_count}}</td><td>{{q.seconds_per_question}} sec/Q; {{q.duration_minutes}} min</td><td>{{'Active' if q.is_active else 'Inactive'}}</td>
    <td><form method=post action="{{url_for('toggle_quiz',quiz_id=q.id)}}"><button class=btn>{{'Deactivate' if q.is_active else 'Activate'}}</button></form></td></tr>{% else %}<tr><td colspan=6>No quizzes.</td></tr>{% endfor %}</table></div></section>"""
    return page(body,books=books_list,rows=rows)

@app.route("/quizzes/<int:quiz_id>/toggle",methods=["POST"])
@login_required
def toggle_quiz(quiz_id):
    init_db()
    with db() as conn, conn.cursor() as cur: cur.execute("UPDATE quizzes SET is_active=NOT is_active WHERE id=%s",(quiz_id,))
    flash("Quiz status updated.")
    return redirect(url_for("quizzes"))

# -------------------- OTHER SECTIONS --------------------
@app.route("/students")
@login_required
def students():
    init_db()
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM students ORDER BY registered_at DESC LIMIT 300"); rows=cur.fetchall()
    body="""<section class=card><h2>Students</h2><div class=wrap><table><tr><th>Name</th><th>Telegram ID</th><th>Phone</th><th>Registered</th></tr>
    {% for s in rows %}<tr><td>{{s.name}}</td><td>{{s.telegram_id or '—'}}</td><td>{{s.phone or '—'}}</td><td>{{s.registered_at}}</td></tr>{% else %}<tr><td colspan=4>No students registered yet.</td></tr>{% endfor %}</table></div></section>"""
    return page(body,rows=rows)

@app.route("/results")
@login_required
def results():
    init_db()
    with db() as conn, conn.cursor() as cur:
        cur.execute("""SELECT r.*,s.name AS student_name,q.title AS quiz_title FROM results r
        LEFT JOIN students s ON s.id=r.student_id LEFT JOIN quizzes q ON q.id=r.quiz_id ORDER BY r.created_at DESC LIMIT 500"""); rows=cur.fetchall()
    body="""<section class=card><h2>Results</h2><div class=wrap><table><tr><th>Student</th><th>Quiz</th><th>Score</th><th>Total</th><th>%</th><th>Passed</th><th>Date</th><th>Details</th></tr>
    {% for r in rows %}<tr><td>{{r.student_name or '—'}}</td><td>{{r.quiz_title or '—'}}</td><td>{{r.score}}</td><td>{{r.total}}</td><td>{{r.percentage}}</td><td>{{'Yes' if r.passed else 'No'}}</td><td>{{r.created_at}}</td><td><a class=btn href='{{url_for("result_detail",result_id=r.id)}}'>View</a></td></tr>
    {% else %}<tr><td colspan=8>No results yet.</td></tr>{% endfor %}</table></div></section>"""
    return page(body,rows=rows)

@app.route("/results/<int:result_id>")
@login_required
def result_detail(result_id):
    init_db()
    with db() as conn, conn.cursor() as cur:
        cur.execute("""SELECT r.*,s.name AS student_name,s.telegram_id,q.title AS quiz_title FROM results r
            LEFT JOIN students s ON s.id=r.student_id LEFT JOIN quizzes q ON q.id=r.quiz_id WHERE r.id=%s""", (result_id,))
        result=cur.fetchone()
        if not result: return "Result not found",404
        cur.execute("SELECT * FROM result_answers WHERE result_id=%s ORDER BY id", (result_id,))
        answers=cur.fetchall()
    body="""<section class=card><h2>Exam Result Details</h2><p><b>Student:</b> {{result.student_name}} ({{result.telegram_id}})</p>
    <p><b>Quiz:</b> {{result.quiz_title}}</p><p><b>Score:</b> {{result.score}} / {{result.total}} · {{result.percentage}}%</p>
    <p><b>Status:</b> {{'Passed' if result.passed else 'Not passed'}}</p><a class=btn href='{{url_for("results")}}'>Back to Results</a></section>
    <section class=card><h3>Question-by-question review</h3><div class=wrap><table><tr><th>#</th><th>Question</th><th>Student answer</th><th>Correct answer</th><th>Status</th></tr>
    {% for a in answers %}<tr><td>{{loop.index}}</td><td>{{a.question_text}}</td><td>{{a.selected_answer or 'Unanswered'}}</td><td>{{a.correct_answer}}</td><td class='{{"correct" if a.is_correct else ""}}'>{{'Correct' if a.is_correct else 'Incorrect / unanswered'}}</td></tr>{% else %}<tr><td colspan=5>No answer details available.</td></tr>{% endfor %}</table></div></section>"""
    return page(body,result=result,answers=answers)

@app.route("/payments")
@login_required
def payments():
    init_db()
    with db() as conn, conn.cursor() as cur:
        cur.execute("""SELECT p.*,s.name AS student_name FROM payments p LEFT JOIN students s ON s.id=p.student_id ORDER BY p.paid_at DESC LIMIT 500"""); rows=cur.fetchall()
    body="""<section class=card><h2>Payments</h2><div class=wrap><table><tr><th>Student</th><th>Amount</th><th>Currency</th><th>Note</th><th>Date</th></tr>
    {% for p in rows %}<tr><td>{{p.student_name or '—'}}</td><td>{{p.amount}}</td><td>{{p.currency}}</td><td>{{p.note}}</td><td>{{p.paid_at}}</td></tr>
    {% else %}<tr><td colspan=5>No payments recorded.</td></tr>{% endfor %}</table></div></section>"""
    return page(body,rows=rows)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

if __name__ == "__main__":
    init_db()
    port=int(os.environ.get("PORT",8080))
    app.run(host="0.0.0.0",port=port)