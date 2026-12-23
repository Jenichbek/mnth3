import asyncio
import logging
import os
import sqlite3
from datetime import datetime, timezone

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")
DB_PATH = os.getenv("DB_PATH", "quiz_bot.db")

QUESTIONS = [
    {"text": "Столица Австралии?", "options": ["Канберра", "Сидней", "Мельбурн", "Брисбен"], "answer": 0},
    {"text": "Химический символ золота?", "options": ["Pb", "Fe", "Au", "Ag"], "answer": 2},
    {"text": "В каком году пала Берлинская стена?", "options": ["1985", "1989", "1991", "1975"], "answer": 1},
    {"text": "Кто автор романа «Война и мир»?", "options": ["Достоевский", "Толстой", "Пушкин", "Чехов"], "answer": 1},
    {"text": "Какая самая высокая гора Африки?", "options": ["Килиманджаро", "Атлас", "Кения", "Рувензори"], "answer": 0},
    {"text": "Какая планета ближе всего к Солнцу?", "options": ["Венера", "Марс", "Меркурий", "Земля"], "answer": 2},
    {"text": "Кто был первым человеком в космосе?", "options": ["Нил Армстронг", "Алексей Леонов", "Юрий Гагарин", "Алан Шепард"], "answer": 2},
    {"text": "Кто автор картины «Мона Лиза»?", "options": ["Микеланджело", "Рафаэль", "Сандро Боттичелли", "Леонардо да Винчи"], "answer": 3},
    {"text": "Какой самый большой океан на Земле?", "options": ["Тихий", "Атлантический", "Индийский", "Северный Ледовитый"], "answer": 0},
    {"text": "Какой газ занимает около 78% атмосферы Земли?", "options": ["Кислород", "Углекислый газ", "Азот", "Аргон"], "answer": 2},
]


class Quest(StatesGroup):
    answering = State()


router = Router()


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            games_played INTEGER NOT NULL DEFAULT 0,
            best_score INTEGER NOT NULL DEFAULT 0
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            played_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )""")


def register_user(user_id: int, username: str | None, first_name: str) -> None:
    with sqlite3.connect(DB_PATH) as db:
        db.execute(
            "INSERT INTO users (user_id, username, first_name) VALUES (?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET username=excluded.username, first_name=excluded.first_name",
            (user_id, username, first_name),
        )


def save_result(user_id: int, score: int) -> None:
    with sqlite3.connect(DB_PATH) as db:
        db.execute(
            "INSERT INTO results (user_id, score, total_questions, played_at) VALUES (?, ?, ?, ?)",
            (user_id, score, len(QUESTIONS), datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )
        db.execute(
            "UPDATE users SET games_played=games_played+1, best_score=MAX(best_score, ?) WHERE user_id=?",
            (score, user_id),
        )


def get_result(user_id: int):
    with sqlite3.connect(DB_PATH) as db:
        return db.execute(
            "SELECT games_played, best_score, "
            "(SELECT score FROM results WHERE user_id=users.user_id ORDER BY id DESC LIMIT 1) "
            "FROM users WHERE user_id=?",
            (user_id,),
        ).fetchone()


def start_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="Начать игру", callback_data="quest:start")
    builder.button(text="Мой результат", callback_data="quest:my_result")
    builder.button(text="Помощь", callback_data="quest:help")
    builder.adjust(1)
    return builder.as_markup()


def question_keyboard(question_index: int):
    builder = InlineKeyboardBuilder()
    question = QUESTIONS[question_index]
    for option_index, option in enumerate(question["options"]):
        builder.button(text=option, callback_data=f"quest:answer:{question_index}:{option_index}")
    builder.button(text="Остановить игру", callback_data="quest:cancel")
    builder.adjust(1)
    return builder.as_markup()


async def send_question(message: Message, index: int) -> None:
    question = QUESTIONS[index]
    await message.answer(
        f"Вопрос {index + 1}/{len(QUESTIONS)}\n\n{question['text']}",
        reply_markup=question_keyboard(index),
    )


@router.message(CommandStart())
async def command_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    register_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    await message.answer(
        f"Привет, {message.from_user.first_name}! Ответь на 10 вопросов викторины.",
        reply_markup=start_keyboard(),
    )


@router.message(Command("cancel"))
async def command_cancel(message: Message, state: FSMContext) -> None:
    if await state.get_state() is None:
        await message.answer("Сейчас нет активной игры.", reply_markup=start_keyboard())
        return
    await state.clear()
    await message.answer("Игра остановлена. Результат не сохранён.", reply_markup=start_keyboard())


@router.callback_query(F.data == "quest:start")
async def start_game(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(Quest.answering)
    await state.set_data({"index": 0, "score": 0})
    await callback.answer()
    await callback.message.answer("Игра началась!")
    await send_question(callback.message, 0)


@router.callback_query(F.data == "quest:my_result")
async def my_result(callback: CallbackQuery) -> None:
    result = get_result(callback.from_user.id)
    await callback.answer()
    if not result or result[0] == 0:
        await callback.message.answer("Ты ещё не играл. Нажми «Начать игру»!")
        return
    games, best, last = result
    await callback.message.answer(
        f"Сыграно игр: {games}\nЛучший результат: {best}/{len(QUESTIONS)}\nПоследний результат: {last}/{len(QUESTIONS)}"
    )


@router.callback_query(F.data == "quest:help")
async def help_callback(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.answer(
        "Нажми «Начать игру» и выбери вариант ответа на каждый вопрос. "
        "За каждый правильный ответ начисляется 1 балл. Чтобы остановить игру, "
        "нажми кнопку «Остановить игру» или отправь /cancel. Результат завершённой игры сохраняется."
    )


@router.callback_query(F.data == "quest:cancel")
async def cancel_game(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer("Игра остановлена")
    await callback.message.answer("Игра остановлена. Результат не сохранён.", reply_markup=start_keyboard())


@router.callback_query(Quest.answering, F.data.startswith("quest:answer:"))
async def check_answer(callback: CallbackQuery, state: FSMContext) -> None:
    try:
        _, _, question_index_text, option_index_text = callback.data.split(":")
        question_index = int(question_index_text)
        option_index = int(option_index_text)
    except (ValueError, AttributeError):
        await callback.answer("Не удалось прочитать ответ", show_alert=True)
        return

    data = await state.get_data()
    current_index = data.get("index", 0)
    if question_index != current_index:
        await callback.answer("Этот вопрос уже пройден")
        return

    question = QUESTIONS[current_index]
    score = data.get("score", 0)
    if option_index == question["answer"]:
        score += 1
        feedback = "✅ Правильно!"
    else:
        feedback = f"❌ Неверно. Правильный ответ: {question['options'][question['answer']]}"

    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    next_index = current_index + 1
    if next_index == len(QUESTIONS):
        save_result(callback.from_user.id, score)
        await state.clear()
        await callback.message.answer(
            f"{feedback}\n\nИгра окончена! Правильных ответов: {score} из {len(QUESTIONS)}. "
            f"Ты набрал(а) {score} баллов.",
            reply_markup=start_keyboard(),
        )
        return

    await state.update_data(index=next_index, score=score)
    await callback.message.answer(feedback)
    await send_question(callback.message, next_index)


async def main() -> None:
    if not TOKEN:
        raise RuntimeError("Добавь BOT_TOKEN в файл .env")

    logging.basicConfig(level=logging.INFO)
    init_db()
    bot = Bot(token=TOKEN)
    dispatcher = Dispatcher(storage=MemoryStorage())
    dispatcher.include_router(router)
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
