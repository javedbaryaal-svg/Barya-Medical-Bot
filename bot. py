import asyncio
import os
import random
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("BOT_TOKEN is missing. Add it in Railway Variables.")

dp = Dispatcher()

TEXT = {
    "ps": {
        "welcome": "د Barya Medical Bot ته ښه راغلاست! ژبه وټاکئ:",
        "menu": "اصلي مېنو:",
        "subjects": "طبي مضامین",
        "mcq": "ورځنۍ MCQ پوښتنې",
        "quiz": "ازمایښتي کوېز",
        "notes": "طبي نوټونه",
        "nmle": "د NMLE تیاری",
        "health": "روغتیايي معلومات",
        "updates": "د اکاډمۍ خبرونه",
        "choose": "مهرباني وکړئ یوه برخه انتخاب کړئ.",
        "sample": "نمونه MCQ:\nد انسان د زړه څو خونې دي؟\nA) 2\nB) 3\nC) 4\nD) 5\n\nد ځواب لپاره A، B، C یا D ولیکئ.",
        "answer": "سم ځواب: C) 4 خونې.",
        "subjects_text": "مضامین:\n• Anatomy — تشریح\n• Physiology — فزیولوژي\n• Biochemistry — بیوشیمي\n• Pathology — پتالوژي\n• Pharmacology — فارماکولوژي",
        "notes_text": "طبي نوټونه او مهم ټکي به په راتلونکو پړاوونو کې ورزیات شي.",
        "nmle_text": "د NMLE تیاری: MCQ، تمریني پوښتنې او ازموینې به په راتلونکو پړاوونو کې ورزیاتې شي.",
        "health_text": "روغتیايي معلومات به د زده کړې لپاره خپرېږي؛ د بیړنۍ یا شخصي درملنې لپاره له ډاکټر سره مشوره وکړئ.",
        "updates_text": "د اکاډمۍ خبرونه او اعلانونه به دلته خپرېږي.",
        "quiz_text": "کوېز: د انسان د زړه څو خونې دي؟\nA) 2   B) 3   C) 4   D) 5",
    },
    "fa": {
        "welcome": "به Barya Medical Bot خوش آمدید! زبان را انتخاب کنید:",
        "menu": "منوی اصلی:",
        "subjects": "مضامین طبی",
        "mcq": "سوالات روزانه MCQ",
        "quiz": "آزمون آزمایشی",
        "notes": "یادداشت‌های طبی",
        "nmle": "آمادگی NMLE",
        "health": "معلومات صحی",
        "updates": "اخبار اکادمی",
        "choose": "لطفاً یک بخش را انتخاب کنید.",
        "sample": "نمونه MCQ:\nقلب انسان چند حفره دارد؟\nA) 2\nB) 3\nC) 4\nD) 5\n\nبرای پاسخ A، B، C یا D را بنویسید.",
        "answer": "پاسخ درست: C) چهار حفره.",
        "subjects_text": "مضامین:\n• Anatomy — تشریح\n• Physiology — فیزیولوژی\n• Biochemistry — بیوشیمی\n• Pathology — پتالوژی\n• Pharmacology — فارماکولوژی",
        "notes_text": "یادداشت‌های طبی و نکات مهم در مراحل بعدی اضافه می‌شوند.",
        "nmle_text": "آمادگی NMLE: سوالات MCQ، تمرین و امتحانات در مراحل بعدی اضافه می‌شوند.",
        "health_text": "معلومات صحی برای آموزش نشر می‌شود؛ برای درمان شخصی یا حالت عاجل با داکتر مشوره کنید.",
        "updates_text": "اخبار و اعلان‌های اکادمی در این بخش نشر می‌شوند.",
        "quiz_text": "آزمون: قلب انسان چند حفره دارد؟\nA) 2   B) 3   C) 4   D) 5",
    },
    "en": {
        "welcome": "Welcome to Barya Medical Bot! Choose your language:",
        "menu": "Main menu:",
        "subjects": "Medical subjects",
        "mcq": "Daily MCQs",
        "quiz": "Practice quiz",
        "notes": "Medical notes",
        "nmle": "NMLE preparation",
        "health": "Health education",
        "updates": "Academy updates",
        "choose": "Please choose a section.",
        "sample": "Sample MCQ:\nHow many chambers does the human heart have?\nA) 2\nB) 3\nC) 4\nD) 5\n\nReply with A, B, C, or D.",
        "answer": "Correct answer: C) 4 chambers.",
        "subjects_text": "Subjects:\n• Anatomy\n• Physiology\n• Biochemistry\n• Pathology\n• Pharmacology",
        "notes_text": "Medical notes and high-yield points will be added in the next stages.",
        "nmle_text": "NMLE preparation with MCQs, practice questions, and exams will be added in later stages.",
        "health_text": "Health education is for learning; consult a qualified clinician for personal or urgent medical care.",
        "updates_text": "Academy news and announcements will appear here.",
        "quiz_text": "Quiz: How many chambers does the human heart have?\nA) 2   B) 3   C) 4   D) 5",
    }
}

user_lang = {}

def language_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="پښتو"), KeyboardButton(text="دری"), KeyboardButton(text="English")]],
        resize_keyboard=True
    )

def main_keyboard(lang):
    t = TEXT[lang]
    rows = [
        [KeyboardButton(text=t["subjects"]), KeyboardButton(text=t["mcq"])],
        [KeyboardButton(text=t["quiz"]), KeyboardButton(text=t["notes"])],
        [KeyboardButton(text=t["nmle"]), KeyboardButton(text=t["health"])],
        [KeyboardButton(text=t["updates"])],
    ]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)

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
    lang = user_lang.get(message.from_user.id, "ps")
    t = TEXT[lang]
    if not message.text:
        await message.answer(t["choose"])
        return
    if message.text == t["subjects"]:
        reply = t["subjects_text"]
    elif message.text == t["mcq"]:
        reply = t["sample"]
    elif message.text == t["quiz"]:
        reply = t["quiz_text"]
    elif message.text == t["notes"]:
        reply = t["notes_text"]
    elif message.text == t["nmle"]:
        reply = t["nmle_text"]
    elif message.text == t["health"]:
        reply = t["health_text"]
    elif message.text == t["updates"]:
        reply = t["updates_text"]
    elif message.text.strip().upper() in {"A", "B", "C", "D"}:
        reply = t["answer"] if message.text.strip().upper() == "C" else (
            "Incorrect. Correct answer: C." if lang == "en" else
            "ناسم ځواب دی؛ سم ځواب C دی." if lang == "ps" else
            "پاسخ نادرست است؛ جواب درست C است."
        )
    else:
        reply = t["choose"]
    await message.answer(reply, reply_markup=main_keyboard(lang))

async def main():
    bot = Bot(token=TOKEN)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
