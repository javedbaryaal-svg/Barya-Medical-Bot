import asyncio
import json
import os
import random
from datetime import datetime, timezone

import psycopg
from psycopg.rows import dict_row
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

TOKEN = os.getenv("BOT_TOKEN")
DATABASE_URL = os.getenv("DATABASE_URL")
if not TOKEN:
    raise RuntimeError("BOT_TOKEN is missing. Add it in Railway Variables.")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing. Add ${{Postgres.DATABASE_URL}} in Railway Variables.")

bot = Bot(token=TOKEN)
dp = Dispatcher()

TEXT = {
    "ps": {
        "welcome": "د Barya Medical Academy بوټ ته ښه راغلاست! ژبه وټاکئ:", "menu": "اصلي مېنو:",
        "subjects": "طبي مضامین", "mcq": "ورځنۍ MCQ پوښتنې", "quiz": "آنلاین ازموینې",
        "notes": "طبي نوټونه", "nmle": "د NMLE تیاری", "health": "روغتیايي معلومات",
        "updates": "د اکاډمۍ خبرونه", "results": "زما پایلې", "choose": "مهرباني وکړئ یوه برخه انتخاب کړئ.",
        "no_quiz": "اوس مهال فعاله ازموینه نشته. مهرباني وکړئ وروسته بیا هڅه وکړئ.",
        "pick_quiz": "مهرباني وکړئ خپله ازموینه انتخاب کړئ:", "start": "ازموینه پیل کړئ",
        "subjects_text": "مضامین:\n• Anatomy\n• Physiology\n• Biochemistry\n• Pathology\n• Pharmacology",
        "notes_text": "طبي نوټونه او مهم ټکي به په راتلونکو پړاوونو کې ورزیات شي.",
        "nmle_text": "د NMLE تیاری: MCQ، تمریني پوښتنې او ازموینې.",
        "health_text": "روغتیايي معلومات د زده کړې لپاره دي؛ د شخصي یا بیړنۍ درملنې لپاره له ډاکټر سره مشوره وکړئ.",
        "updates_text": "د اکاډمۍ خبرونه او اعلانونه به دلته خپرېږي.",
        "results_text": "ستاسو وروستۍ پایلې:", "no_results": "تر اوسه مو کومه ازموینه نه ده بشپړه کړې.",
        "question": "پوښتنه", "of": "له", "time": "د ازموینې وخت", "score": "نمرې",
        "correct": "سم ځواب! ✅", "wrong": "ناسم ځواب. ❌", "finished": "ازموینه بشپړه شوه! 🎉",
        "expired": "د ازموینې وخت پای ته ورسېد.", "result": "پایله", "right": "سم", "incorrect": "ناسم",
        "unanswered": "بې‌ځوابه", "percent": "سلنه", "pass": "بریالی", "fail": "ناکام",
        "already": "تاسو یوه ازموینه پیل کړې ده. لومړی هماغه بشپړه کړئ.", "no_questions": "په دې ازموینه کې کافي پوښتنې نشته.",
        "sample": "د ورځنیو MCQ پوښتنو برخه به د فعالو ازموینو له بانک سره نوره هم پراخه شي. د ازموینې لپاره Online Exams انتخاب کړئ."
    },
    "fa": {
        "welcome": "به ربات Barya Medical Academy خوش آمدید! زبان را انتخاب کنید:", "menu": "منوی اصلی:",
        "subjects": "مضامین طبی", "mcq": "سوالات روزانه MCQ", "quiz": "امتحانات آنلاین",
        "notes": "یادداشت‌های طبی", "nmle": "آمادگی NMLE", "health": "معلومات صحی",
        "updates": "اخبار اکادمی", "results": "نتایج من", "choose": "لطفاً یک بخش را انتخاب کنید.",
        "no_quiz": "در حال حاضر امتحان فعال وجود ندارد. بعداً دوباره تلاش کنید.", "pick_quiz": "لطفاً امتحان خود را انتخاب کنید:",
        "start": "شروع امتحان", "subjects_text": "مضامین:\n• Anatomy\n• Physiology\n• Biochemistry\n• Pathology\n• Pharmacology",
        "notes_text": "یادداشت‌های طبی در مراحل بعدی اضافه می‌شوند.", "nmle_text": "آمادگی NMLE با MCQ، تمرین و امتحانات.",
        "health_text": "معلومات صحی برای آموزش است؛ برای درمان شخصی یا عاجل با داکتر مشوره کنید.",
        "updates_text": "اخبار و اعلان‌های اکادمی در این بخش نشر می‌شوند.", "results_text": "نتایج اخیر شما:",
        "no_results": "تا هنوز هیچ امتحانی را تکمیل نکرده‌اید.", "question": "سوال", "of": "از", "time": "زمان امتحان",
        "score": "نمره", "correct": "پاسخ درست! ✅", "wrong": "پاسخ نادرست. ❌", "finished": "امتحان تکمیل شد! 🎉",
        "expired": "وقت امتحان تمام شد.", "result": "نتیجه", "right": "درست", "incorrect": "نادرست",
        "unanswered": "بدون پاسخ", "percent": "فیصدی", "pass": "کامیاب", "fail": "ناکام",
        "already": "شما یک امتحان را آغاز کرده‌اید. نخست همان را تکمیل کنید.", "no_questions": "در این امتحان سوال کافی وجود ندارد.",
        "sample": "بخش سوالات روزانه در مراحل بعدی گسترش می‌یابد. برای امتحان Online Exams را انتخاب کنید."
    },
    "en": {
        "welcome": "Welcome to Barya Medical Academy! Choose your language:", "menu": "Main menu:",
        "subjects": "Medical subjects", "mcq": "Daily MCQs", "quiz": "Online Exams", "notes": "Medical notes",
        "nmle": "NMLE preparation", "health": "Health education", "updates": "Academy updates", "results": "My Results",
        "choose": "Please choose a section.", "no_quiz": "There are no active exams right now. Please check again later.",
        "pick_quiz": "Please choose an exam:", "start": "Start exam", "subjects_text": "Subjects:\n• Anatomy\n• Physiology\n• Biochemistry\n• Pathology\n• Pharmacology",
        "notes_text": "Medical notes and high-yield points will be added in future updates.",
        "nmle_text": "NMLE preparation with MCQs, practice questions, and exams.",
        "health_text": "Health education is for learning; consult a qualified clinician for personal or urgent care.",
        "updates_text": "Academy news and announcements will appear here.", "results_text": "Your recent results:",
        "no_results": "You have not completed an exam yet.", "question": "Question", "of": "of", "time": "Exam time",
        "score": "Score", "correct": "Correct! ✅", "wrong": "Incorrect. ❌", "finished": "Exam completed! 🎉",
        "expired": "The exam time has expired.", "result": "Result", "right": "Correct", "incorrect": "Incorrect",
        "unanswered": "Unanswered", "percent": "Percentage", "pass": "Passed", "fail": "Not passed",
        "already": "You already have an exam in progress. Please finish it first.", "no_questions": "There are not enough questions for this exam.",
        "sample": "Daily MCQs will be expanded in a future update. Choose Online Exams to take an active exam."
    }
}

user_lang = {}


def db():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=10)


def init_db():
    # These additions are non-destructive: existing books, chapters, MCQs and results remain intact.
    with db() as conn, conn.cursor() as cur:
        cur.execute("""CREATE TABLE IF NOT EXISTS quiz_attempts (
            id BIGSERIAL PRIMARY KEY,
            student_id BIGINT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
            quiz_id BIGINT NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
            questions JSONB NOT NULL,
            answers JSONB NOT NULL DEFAULT '[]'::jsonb,
            current_index INTEGER NOT NULL DEFAULT 0,
            started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            expires_at TIMESTAMPTZ NOT NULL,
            status TEXT NOT NULL DEFAULT 'in_progress',
            result_id BIGINT REFERENCES results(id) ON DELETE SET NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS result_answers (
            id BIGSERIAL PRIMARY KEY,
            result_id BIGINT NOT NULL REFERENCES results(id) ON DELETE CASCADE,
            mcq_id BIGINT REFERENCES mcqs(id) ON DELETE SET NULL,
            question_text TEXT NOT NULL,
            selected_answer CHAR(1),
            correct_answer CHAR(1) NOT NULL,
            is_correct BOOLEAN NOT NULL DEFAULT FALSE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )""")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_quiz_attempts_student_status ON quiz_attempts(student_id,status)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_result_answers_result ON result_answers(result_id)")


def language_keyboard():
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="پښتو"), KeyboardButton(text="دری"), KeyboardButton(text="English")]], resize_keyboard=True)


def main_keyboard(lang):
    t = TEXT[lang]
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text=t["subjects"]), KeyboardButton(text=t["mcq"])],
        [KeyboardButton(text=t["quiz"]), KeyboardButton(text=t["results"])],
        [KeyboardButton(text=t["notes"]), KeyboardButton(text=t["nmle"])],
        [KeyboardButton(text=t["health"]), KeyboardButton(text=t["updates"])],
    ], resize_keyboard=True)


def register_student(user):
    display_name = " ".join(x for x in [user.first_name, user.last_name] if x) or f"Student {user.id}"
    with db() as conn, conn.cursor() as cur:
        cur.execute("""INSERT INTO students(name,telegram_id) VALUES(%s,%s)
            ON CONFLICT(telegram_id) DO UPDATE SET name=EXCLUDED.name RETURNING id""", (display_name, str(user.id)))
        return cur.fetchone()["id"]


def active_attempt(student_id):
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM quiz_attempts WHERE student_id=%s AND status='in_progress' ORDER BY id DESC LIMIT 1", (student_id,))
        return cur.fetchone()


def question_keyboard(attempt_id, index):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="A", callback_data=f"ans:{attempt_id}:{index}:A"),
         InlineKeyboardButton(text="B", callback_data=f"ans:{attempt_id}:{index}:B")],
        [InlineKeyboardButton(text="C", callback_data=f"ans:{attempt_id}:{index}:C"),
         InlineKeyboardButton(text="D", callback_data=f"ans:{attempt_id}:{index}:D")]
    ])


def quiz_list_keyboard(rows):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{r['title']} · {r['question_count']} Q", callback_data=f"quiz:{r['id']}")]
        for r in rows
    ])


def get_question_text(q, index, total, lang):
    t = TEXT[lang]
    return (f"📘 <b>{t['question']} {index + 1} {t['of']} {total}</b>\n\n{q['question']}\n\n"
            f"A) {q['option_a']}\nB) {q['option_b']}\nC) {q['option_c']}\nD) {q['option_d']}")


async def show_question(chat_id, attempt, lang, edit_message=None):
    questions = attempt["questions"]
    idx = int(attempt["current_index"])
    if idx >= len(questions):
        return
    q = questions[idx]
    text = get_question_text(q, idx, len(questions), lang)
    if edit_message:
        await edit_message.edit_text(text, reply_markup=question_keyboard(attempt["id"], idx), parse_mode="HTML")
    else:
        await bot.send_message(chat_id, text, reply_markup=question_keyboard(attempt["id"], idx), parse_mode="HTML")


async def finish_attempt(attempt_id, lang, chat_id, expired=False):
    t = TEXT[lang]
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM quiz_attempts WHERE id=%s FOR UPDATE", (attempt_id,))
        a = cur.fetchone()
        if not a or a["status"] != "in_progress":
            return
        questions = a["questions"]
        answers = a["answers"]
        correct_count = sum(1 for i, q in enumerate(questions) if i < len(answers) and answers[i] == q["correct_answer"])
        total = len(questions)
        percentage = round((correct_count / total * 100), 2) if total else 0
        passed = percentage >= 50
        cur.execute("INSERT INTO results(student_id,quiz_id,score,total,percentage,passed) VALUES(%s,%s,%s,%s,%s,%s) RETURNING id",
                    (a["student_id"], a["quiz_id"], correct_count, total, percentage, passed))
        result_id = cur.fetchone()["id"]
        for i, q in enumerate(questions):
            selected = answers[i] if i < len(answers) else None
            cur.execute("""INSERT INTO result_answers(result_id,mcq_id,question_text,selected_answer,correct_answer,is_correct)
                VALUES(%s,%s,%s,%s,%s,%s)""",
                (result_id, q.get("id"), q["question"], selected, q["correct_answer"], selected == q["correct_answer"]))
        cur.execute("UPDATE quiz_attempts SET status=%s,result_id=%s WHERE id=%s", ("expired" if expired else "completed", result_id, attempt_id))
        cur.execute("SELECT title FROM quizzes WHERE id=%s", (a["quiz_id"],))
        quiz = cur.fetchone()
    status = t["pass"] if passed else t["fail"]
    msg = (f"{t['expired']}\n\n" if expired else f"{t['finished']}\n\n")
    msg += (f"<b>{quiz['title']}</b>\n{t['score']}: <b>{correct_count}/{total}</b>\n"
            f"{t['percent']}: <b>{percentage}%</b>\n{t['right']}: {correct_count}\n"
            f"{t['incorrect']}: {sum(1 for i, q in enumerate(questions) if i < len(answers) and answers[i] != q['correct_answer'])}\n"
            f"{t['unanswered']}: {max(0, total-len(answers))}\n<b>{status}</b>")
    await bot.send_message(chat_id, msg, parse_mode="HTML")


@dp.message(CommandStart())
async def start(message: Message):
    user_lang[message.from_user.id] = "ps"
    await message.answer(TEXT["ps"]["welcome"], reply_markup=language_keyboard())


@dp.message(F.text.in_({"پښتو", "دری", "English"}))
async def set_language(message: Message):
    lang = {"پښتو": "ps", "دری": "fa", "English": "en"}[message.text]
    user_lang[message.from_user.id] = lang
    await message.answer(TEXT[lang]["menu"], reply_markup=main_keyboard(lang))


@dp.message()
async def menu(message: Message):
    if not message.from_user:
        return
    lang = user_lang.get(message.from_user.id, "ps")
    t = TEXT[lang]
    text = (message.text or "").strip()
    if text == t["subjects"]:
        await message.answer(t["subjects_text"], reply_markup=main_keyboard(lang))
    elif text == t["mcq"]:
        await message.answer(t["sample"], reply_markup=main_keyboard(lang))
    elif text == t["quiz"]:
        student_id = register_student(message.from_user)
        existing = active_attempt(student_id)
        if existing:
            await message.answer(t["already"], reply_markup=main_keyboard(lang))
            await show_question(message.chat.id, existing, lang)
            return
        with db() as conn, conn.cursor() as cur:
            cur.execute("SELECT id,title,question_count FROM quizzes WHERE is_active=TRUE ORDER BY id DESC")
            rows = cur.fetchall()
        if not rows:
            await message.answer(t["no_quiz"], reply_markup=main_keyboard(lang))
        else:
            await message.answer(t["pick_quiz"], reply_markup=quiz_list_keyboard(rows))
    elif text == t["results"]:
        student_id = register_student(message.from_user)
        with db() as conn, conn.cursor() as cur:
            cur.execute("""SELECT q.title,r.score,r.total,r.percentage,r.created_at FROM results r
                LEFT JOIN quizzes q ON q.id=r.quiz_id WHERE r.student_id=%s ORDER BY r.created_at DESC LIMIT 5""", (student_id,))
            rows = cur.fetchall()
        if not rows:
            await message.answer(t["no_results"], reply_markup=main_keyboard(lang))
        else:
            lines = [t["results_text"]]
            for r in rows:
                date = r["created_at"].strftime("%Y-%m-%d") if r["created_at"] else ""
                lines.append(f"• {r['title']}: {r['score']}/{r['total']} ({r['percentage']}%) · {date}")
            await message.answer("\n".join(lines), reply_markup=main_keyboard(lang))
    else:
        key_map = {t["notes"]: "notes_text", t["nmle"]: "nmle_text", t["health"]: "health_text", t["updates"]: "updates_text"}
        if text in key_map:
            await message.answer(t[key_map[text]], reply_markup=main_keyboard(lang))
        else:
            await message.answer(t["choose"], reply_markup=main_keyboard(lang))


@dp.callback_query(F.data.startswith("quiz:"))
async def begin_quiz(callback: CallbackQuery):
    lang = user_lang.get(callback.from_user.id, "ps")
    t = TEXT[lang]
    quiz_id = int(callback.data.split(":")[1])
    student_id = register_student(callback.from_user)
    existing = active_attempt(student_id)
    if existing:
        await callback.answer(t["already"], show_alert=True)
        return
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM quizzes WHERE id=%s AND is_active=TRUE", (quiz_id,))
        quiz = cur.fetchone()
        if not quiz:
            await callback.answer(t["no_quiz"], show_alert=True)
            return
        if quiz["book_id"]:
            cur.execute("""SELECT id,question,option_a,option_b,option_c,option_d,correct_answer
                FROM mcqs WHERE book_id=%s ORDER BY random() LIMIT %s""", (quiz["book_id"], quiz["question_count"]))
        else:
            cur.execute("""SELECT id,question,option_a,option_b,option_c,option_d,correct_answer
                FROM mcqs ORDER BY random() LIMIT %s""", (quiz["question_count"],))
        questions = cur.fetchall()
        if len(questions) < int(quiz["question_count"]):
            await callback.answer(t["no_questions"], show_alert=True)
            return
        duration_seconds = (int(quiz["duration_minutes"] or 0) * 60) or (int(quiz["seconds_per_question"] or 30) * len(questions))
        cur.execute("""INSERT INTO quiz_attempts(student_id,quiz_id,questions,answers,current_index,expires_at)
            VALUES(%s,%s,%s::jsonb,'[]'::jsonb,0,NOW()+(%s * INTERVAL '1 second')) RETURNING *""",
            (student_id, quiz_id, json.dumps(questions, ensure_ascii=False, default=str), duration_seconds))
        attempt = cur.fetchone()
    await callback.message.edit_text(f"✅ <b>{quiz['title']}</b>\n{t['time']}: {duration_seconds // 60} min\n\nد ازموینې د پیل لپاره چمتو اوسئ!" if lang == "ps" else f"✅ <b>{quiz['title']}</b>\n{t['time']}: {duration_seconds // 60} min\n\nReady to begin!", parse_mode="HTML")
    await show_question(callback.message.chat.id, attempt, lang)
    await callback.answer()


@dp.callback_query(F.data.startswith("ans:"))
async def answer_question(callback: CallbackQuery):
    try:
        _, attempt_id, index, selected = callback.data.split(":")
        attempt_id, index = int(attempt_id), int(index)
    except Exception:
        await callback.answer("Invalid answer", show_alert=True)
        return
    lang = user_lang.get(callback.from_user.id, "ps")
    t = TEXT[lang]
    student_id = register_student(callback.from_user)
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM quiz_attempts WHERE id=%s AND student_id=%s FOR UPDATE", (attempt_id, student_id))
        attempt = cur.fetchone()
        if not attempt or attempt["status"] != "in_progress":
            await callback.answer("This exam is no longer active.", show_alert=True)
            return
        if datetime.now(timezone.utc) >= attempt["expires_at"]:
            expired = True
        else:
            expired = False
        if expired:
            pass
        elif index != int(attempt["current_index"]):
            await callback.answer("This question has already been answered.", show_alert=True)
            return
        else:
            answers = list(attempt["answers"])
            answers.append(selected)
            next_index = index + 1
            cur.execute("UPDATE quiz_attempts SET answers=%s::jsonb,current_index=%s WHERE id=%s",
                        (json.dumps(answers), next_index, attempt_id))
            attempt["answers"] = answers
            attempt["current_index"] = next_index
    if expired:
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.answer(t["expired"], show_alert=True)
        await finish_attempt(attempt_id, lang, callback.message.chat.id, expired=True)
        return
    q = attempt["questions"][index]
    is_correct = selected == q["correct_answer"]
    await callback.answer(t["correct"] if is_correct else t["wrong"], show_alert=False)
    if attempt["current_index"] >= len(attempt["questions"]):
        await callback.message.edit_reply_markup(reply_markup=None)
        await finish_attempt(attempt_id, lang, callback.message.chat.id)
    else:
        await show_question(callback.message.chat.id, attempt, lang, edit_message=callback.message)


async def expiry_monitor():
    while True:
        try:
            with db() as conn, conn.cursor() as cur:
                cur.execute("""SELECT a.id,a.student_id,s.telegram_id FROM quiz_attempts a
                    JOIN students s ON s.id=a.student_id WHERE a.status='in_progress' AND a.expires_at<=NOW()""")
                rows = cur.fetchall()
            for row in rows:
                with db() as conn, conn.cursor() as cur:
                    cur.execute("SELECT id FROM quiz_attempts WHERE id=%s AND status='in_progress'", (row["id"],))
                    still_active = cur.fetchone()
                if still_active:
                    lang = "ps"
                    await finish_attempt(row["id"], lang, int(row["telegram_id"]), expired=True)
        except Exception as exc:
            print(f"Expiry monitor error: {exc}")
        await asyncio.sleep(15)


async def main():
    init_db()
    asyncio.create_task(expiry_monitor())
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())