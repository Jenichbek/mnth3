import asyncio
import os

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()
router = Router()


class Quiz(StatesGroup):
    answering = State()


QUESTIONS = [
    {
        "text": "Что выведет выражение print(type((1,)))?",
        "options": ["<class 'tuple'>", "<class 'int'>", "<class 'list'>", "Будет ошибка"],
        "answer": 0,
    },
    {
        "text": "Какой тип данных хранит пары «ключ — значение»?",
        "options": ["list", "dict", "set", "tuple"],
        "answer": 1,
    },
    {
        "text": "Какое ключевое слово объявляет функцию?",
        "options": ["func", "function", "def", "lambda"],
        "answer": 2,
    },
    {
        "text": "Какой результат выражения 7 // 2?",
        "options": ["3.5", "3", "4", "1"],
        "answer": 1,
    },
    {
        "text": "Как добавить элемент в конец списка items?",
        "options": ["items.add(x)", "items.push(x)", "items.append(x)", "items.insert_end(x)"],
        "answer": 2,
    },
    {
        "text": "Что возвращает функция без оператора return?",
        "options": ["0", "False", "None", "Пустую строку"],
        "answer": 2,
    },
    {
        "text": "Какой оператор проверяет равенство значений?",
        "options": ["=", "==", "is=", "equals"],
        "answer": 1,
    },
    {
        "text": "Что создаёт выражение [x * 2 for x in range(3)]?",
        "options": ["[0, 2, 4]", "[2, 4, 6]", "(0, 2, 4)", "range(3)"],
        "answer": 0,
    },
    {
        "text": "Какой блок выполняется при перехвате исключения?",
        "options": ["catch", "except", "error", "finally"],
        "answer": 1,
    },
    {
        "text": "Какой тип данных нельзя изменить после создания?",
        "options": ["list", "dict", "set", "tuple"],
        "answer": 3,
    },
]


def start_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="Пройти тест", callback_data="quiz:start")
    return builder.as_markup()


def question_keyboard(question_index: int):
    builder = InlineKeyboardBuilder()
    for option_index, option in enumerate(QUESTIONS[question_index]["options"]):
        builder.button(
            text=option,
            callback_data=f"quiz:answer:{question_index}:{option_index}",
        )
    builder.adjust(1)
    return builder.as_markup()


def restart_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="Начать заново", callback_data="quiz:start")
    return builder.as_markup()


async def send_question(message: Message, question_index: int):
    question = QUESTIONS[question_index]
    await message.answer(
        f"Вопрос {question_index + 1} из {len(QUESTIONS)}\n\n{question['text']}",
        reply_markup=question_keyboard(question_index),
    )


@router.message(CommandStart())
async def command_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Привет! Проверь свои знания Python в коротком тесте.",
        reply_markup=start_keyboard(),
    )


@router.message(Command("cancel"))
async def command_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Тест прерван. Когда будешь готов, можешь начать заново.",
        reply_markup=start_keyboard(),
    )


@router.callback_query(F.data == "quiz:start")
async def start_quiz(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Quiz.answering)
    await state.update_data(question_index=0, score=0)
    await callback.answer()
    if callback.message:
        await callback.message.answer("Начинаем тест!")
        await send_question(callback.message, 0)


@router.callback_query(Quiz.answering, F.data.startswith("quiz:answer:"))
async def check_answer(callback: CallbackQuery, state: FSMContext):
    parts = (callback.data or "").split(":")
    if len(parts) != 4:
        await callback.answer("Не удалось прочитать ответ", show_alert=True)
        return

    data = await state.get_data()
    question_index = data.get("question_index", -1)
    try:
        callback_question_index = int(parts[2])
        selected_option = int(parts[3])
    except ValueError:
        await callback.answer("Не удалось прочитать ответ", show_alert=True)
        return

    if callback_question_index != question_index or not 0 <= question_index < len(QUESTIONS):
        await callback.answer("Этот вопрос уже закрыт")
        return

    question = QUESTIONS[question_index]
    score = data.get("score", 0)
    if selected_option == question["answer"]:
        score += 1
        feedback = "Верно!"
    else:
        feedback = "Неверно."

    await callback.answer(feedback)
    if callback.message:
        await callback.message.edit_reply_markup(reply_markup=None)

    next_index = question_index + 1
    if next_index < len(QUESTIONS):
        await state.update_data(question_index=next_index, score=score)
        if callback.message:
            await send_question(callback.message, next_index)
    else:
        await state.clear()
        if callback.message:
            await callback.message.answer(
                f"Тест завершён!\nПравильных ответов: {score} из {len(QUESTIONS)}.",
                reply_markup=restart_keyboard(),
            )


async def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise ValueError("Добавьте BOT_TOKEN в файл .env")

    bot = Bot(token=token)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())

