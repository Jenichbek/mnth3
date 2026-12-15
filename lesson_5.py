# FSM — Finite State Machine — Конечный автомат событий
# StatesGroup и State — описание шагов.
# FSMContext — управление состоянием и данными пользователя.
# MemoryStorage — Хранилище событий.
# Для Production стоит использовать Redis
# Redis — это сверхбыстрая база данных, которая хранит данный в RAM / ОЗУ
# RAM — 32GB (16 x 2) 6400Mhz — 51Гб/с на канал x 2 = 102Гб/с
# SSD 1TB PCle 5.0 — 14Гб/с
# M5 Max 36GB — 460Гб/с

import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message
from dotenv import load_dotenv

load_dotenv()

class ApplicationForm(StatesGroup):
        name         = State()
        age          = State()
        course       = State()
        study_format = State()
        experience   = State()

dp = Dispatcher(storage=MemoryStorage())

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Добрый вечер! Чтобы подать заявку на курс, отправьте команду /apply.\n"
        "В любой момент заполнения можно отменить командой /cancel."
    )

@dp.message(Command("apply"))
async def start_application(message: Message, state: FSMContext):
    await state.set_state(ApplicationForm.name)
    await message.answer("Как вас зовут?")
@dp.message(Command("restart"))
async def restart_application(message: Message, state: FSMContext):
    await state.clear()
    await start_application(message, state)

@dp.message(Command("cancel"))
async def cancel_application(message: Message, state: FSMContext):
    current_state = await state.get_state()

    if current_state is None:
        await message.answer("Сейчас нечего отменять.")
        return

    await state.clear()
    await message.answer("Заполнение отменено. Чтобы снова начать отправляем /apply.")

@dp.message(ApplicationForm.name, F.text)
async def process_name(message: Message, state: FSMContext):
    name = message.text.strip()

    if len(name) < 2:
        await message.answer("Имя короткое. Введите имя ещё раз.")
        return

    await state.update_data(name=name)
    await state.set_state(ApplicationForm.age)
    await message.answer("Сколько вам лет?")

@dp.message(ApplicationForm.age, F.text)
async def process_age(message: Message, state: FSMContext):
    age_text = message.text.strip()

    if not age_text.isdigit():
        await message.answer("Введите возраст числом, например: 22")
        return

    age = int(age_text)

    if not 10 <= age <= 100:
        await message.answer("Введите возраст от 10 до 100.")
        return

    await state.update_data(age=age)
    await state.set_state(ApplicationForm.course)
    await message.answer("Какой курс вас интересует? Например: DevOps, SQL, Backend, Mobile или Телеграм-боты.")

@dp.message(ApplicationForm.course, F.text)
async def process_course(message: Message, state: FSMContext):
    course = message.text.strip()

    if len(course) < 2:
        await message.answer("Название курса слишком короткое. Попробуйте ещё раз.")
        return

    await state.update_data(course=course)
    await state.set_state(ApplicationForm.study_format)
    await message.answer("Какой формат обучения вам подходит онлайн или офлайН?")

@dp.message(ApplicationForm.study_format, F.text)
async def process_format(message: Message, state: FSMContext):
    study_format = message.text.strip().lower()

    if study_format not in {"онлайн", "офлайн"}:
        await message.answer("Введите «онлайн», «офлайн».")
        return

    await state.update_data(study_format=study_format)
    data = await state.get_data()
    await state.set_state(ApplicationForm.experience)
    await message.answer("Какой у вас уровень Python: начинающий, средний или продвинутый?")
@dp.message(ApplicationForm.experience, F.text)
async def process_experience(message: Message, state: FSMContext):
    experience = message.text.strip().lower()

    if experience not in {"начинающий", "средний", "продвинутый"}:
        await message.answer("Введите «начинающий», «средний» или «продвинутый».")
        return
    await state.update_data(experience=experience)
    data = await state.get_data()

    await message.answer(
        "Заявка принята!"
        f"Имя: {data['name']}\n\n"
        f"Возраст: {data['age']}\n"
        f"Курс: {data['course']}\n"
        f"Формат: {data['study_format']}\n"
        f"Опыт: {data['experience']}\n\n"
        "Спасибо за вашу заявку!"
    )

    await state.clear()

async def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Задайте переменную окружения BOT_TOKEN")

    bot = Bot(token=token)
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())