import asyncio
import os

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from dotenv import load_dotenv
from aiogram.fsm.state import State, StatesGroup

class FeedbackState(StatesGroup):
    waiting_for_review = State()

def get_bot_token() -> str:
    load_dotenv()
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Не найден BOT_TOKEN. Проверяем файл .env")
    return token.strip()

dp = Dispatcher()
commands_router = Router(name="commands")
messages_router = Router(name="messages")
feedback_router = Router(name = "feedback")

@feedback_router.message(Command("review"))
async def feedback_handler(feedback_message: Message, state: FSMContext) -> None:
    await feedback_message.answer("Введите ваш отзыв:")
    await state.set_state(FeedbackState.waiting_for_review)
   
@feedback_router.message(FeedbackState.waiting_for_review, F.text)
async def process_review(message: Message, state: FSMContext) -> None:   
    review = message.text
    await message.answer(f"Спасибо за ваш отзыв: {review}")
    
    await state.clear()

@commands_router.message(CommandStart())
async def start_handler(message: Message) -> None:
    await message.answer("Hi! Я бот для изучения Router and Filters.")

@commands_router.message(Command("help"))
async def help_handler(message: Message) -> None:
    await message.answer(
        "Команды:\n/start — старт\n/help — помощь\n/about — о боте\n/review — оставить отзыв"
    )

@commands_router.message(Command("about"))
async def about_handler(message: Message) -> None:
    await message.answer("Это бот на Aiogram 3.")

@messages_router.message(F.text == "привет")
async def greeting_handler(message: Message) -> None:
    await message.answer("И тебе не хворать!")

@messages_router.message(F.text.lower() == "спасибо")
async def thanks_handler(message: Message) -> None:
    await message.answer("Пожалуйста! Рад помочь.")
    
@messages_router.message(F.text)
async def text_handler(message: Message) -> None:
    await message.answer(f"Друг, ты написал: {message.text}")


async def main() -> None:
    dp.include_router(commands_router)
    dp.include_router(feedback_router)
    dp.include_router(messages_router)
    

    bot = Bot(token=get_bot_token())
    async with bot:
        await dp.start_polling(bot)
    
if __name__ == "__main__":
    asyncio.run(main())
