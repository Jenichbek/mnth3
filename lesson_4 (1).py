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
        name    = State()
        age     = State()
        course  = State()
        study_format = State()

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
    await message.answer("Какой формат обучения вас интересует онлайн или оффлайн?")
@dp.message(ApplicationForm.study_format, F.text)
async def process_study_format(message: Message, state: FSMContext):
    study_format = message.text.strip().lower()

    if study_format not in ["онлайн", "оффлайн"]:
        await message.answer("Введите 'онлайн' или 'оффлайн'.")
        return

    await state.update_data(study_format=study_format)
    data = await state.get_data()
    name = data.get("name")
    age = data.get("age")
    course = data.get("course")

    await message.answer(
        f"Спасибо за заявку!\n"
        f"Имя: {name}\n"
        f"Возраст: {age}\n"
        f"Курс: {course}\n"
        f"Формат обучения: {study_format}"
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