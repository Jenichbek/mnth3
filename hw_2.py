import asyncio
import os


from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from dotenv import load_dotenv


def load_token() -> str:
    load_dotenv()
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Не найден Токен бота, добавьте в .env")
    return token.strip()

dp = Dispatcher()

@dp.message(CommandStart())
async def start_handler(message: Message) -> None:
    name = message.from_user.first_name if message.from_user else "друг"
    await message.answer(
        f"Привет, {name}! Я учебный бот на aiogram.\n"
        "Напишите любое сообщение — я отвечу. Команда /help покажет подсказку.")

@dp.message(Command("help"))
async def help_handler(message: Message) -> None:
    await message.answer("Доступные команды:\n/start — начать\n/help — помощь\n/about — о боте\n/contact — контакты")

@dp.message(Command("about"))
async def about_handler(message: Message) -> None:
    await message.answer("Я учебный бот на aiogram. Моя цель — помочь вам изучить основы работы с Telegram BOT API и библиотекой aiogram. Вы можете отправлять мне текстовые сообщения, и я буду отвечать на них. Команда /help покажет доступные команды.")

@dp.message(Command("contact"))
async def contact_handler(message: Message) -> None:
    await message.answer("вы можете связаться со мной через мой телеграм-акккаунт: @Zeroy2389. Приятного использования ботом")


async def main() -> None:
    bot = Bot(token=load_token())
    async with bot:
        await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())