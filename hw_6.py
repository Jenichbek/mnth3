import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup
from dotenv import load_dotenv

load_dotenv()

dp = Dispatcher()


class SearchState(StatesGroup):
    query = State()


menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Команды Linux")],
        [KeyboardButton(text="О боте")]
    ],
    resize_keyboard=True
)

linux_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Найти команду")],
        [KeyboardButton(text="Назад")]
    ],
    resize_keyboard=True
)

commands_text = (
    "Полезные команды Linux:\n"
    "/pwd — показать текущую папку\n"
    "/ls — показать файлы и папки\n"
    "/cd — перейти в другую папку\n"
    "/mkdir — создать папку\n"
    "/touch — создать файл\n"
    "/cp — скопировать файл\n"
    "/mv — переместить или переименовать файл\n"
    "/rm — удалить файл\n"
    "/cat — показать содержимое файла\n"
    "/clear — очистить терминал"
)


@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Привет! Я помогу разобраться с командами Linux.", reply_markup=menu)


@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    if await state.get_state() is None:
        await message.answer("Сейчас нечего отменять.", reply_markup=menu)
        return

    await state.clear()
    await message.answer("Поиск отменён.", reply_markup=menu)


@dp.message(F.text == "Команды Linux")
async def show_commands(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(commands_text, reply_markup=linux_menu)


@dp.message(F.text == "О боте")
async def about(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Я бот со справкой по основным командам Linux. "
        "Чтобы найти команду по описанию, нажмите «Найти команду».",
        reply_markup=menu
    )


@dp.message(F.text == "Найти команду")
async def start_search(message: Message, state: FSMContext):
    await state.set_state(SearchState.query)
    await message.answer("Напишите, что хотите сделать. Для отмены отправьте /cancel.")


@dp.message(SearchState.query, F.text)
async def search_command(message: Message, state: FSMContext):
    query = message.text.lower()
    results = {
        "pwd": ("папк", "текущ", "где я"),
        "ls": ("файл", "список", "показать папк"),
        "cd": ("перейти", "сменить папк", "открыть папк"),
        "mkdir": ("создать папк", "новую папк"),
        "touch": ("создать файл", "новый файл"),
        "cp": ("копир",),
        "mv": ("перемест", "переимен"),
        "rm": ("удалить файл",),
        "cat": ("содержимое", "прочитать файл"),
        "clear": ("очистить терминал", "очистить экран")
    }

    found = [command for command, words in results.items() if any(word in query for word in words)]
    await state.clear()

    if found:
        await message.answer("Подойдёт команда: " + ", ".join(found), reply_markup=linux_menu)
    else:
        await message.answer("Не нашёл команду по этому описанию. Посмотрите список команд.", reply_markup=linux_menu)


@dp.message(F.text == "Назад")
async def back(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Главное меню", reply_markup=menu)


async def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Задайте переменную окружения BOT_TOKEN")

    bot = Bot(token=token)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
