import asyncio
import os
import sqlite3

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, CallbackQuery
from dotenv import load_dotenv

load_dotenv()

DB_NAME = "purchases.db"
dp = Dispatcher()


class AddPurchase(StatesGroup):
    name = State()
    quantity = State()


def init_db():
    with sqlite3.connect(DB_NAME) as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS purchases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                quantity INTEGER NOT NULL
            )
            """
        )


def get_purchases(user_id):
    with sqlite3.connect(DB_NAME) as db:
        return db.execute(
            "SELECT id, name, quantity FROM purchases WHERE user_id = ? ORDER BY id",
            (user_id,)
        ).fetchall()


def purchase_keyboard(purchase_id):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Удалить", callback_data=f"delete:{purchase_id}")]
        ]
    )


@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Привет! Добавить покупку: /add\n"
        "Посмотреть список: /list\n"
        "Отменить добавление: /cancel"
    )


@dp.message(Command("add"))
async def add_start(message: Message, state: FSMContext):
    await state.set_state(AddPurchase.name)
    await message.answer("Напишите название товара. Для отмены отправьте /cancel.")


@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    if await state.get_state() is None:
        await message.answer("Сейчас нечего отменять.")
        return

    await state.clear()
    await message.answer("Добавление отменено.")


@dp.message(AddPurchase.name, F.text)
async def add_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if not name:
        await message.answer("Название не должно быть пустым. Попробуйте ещё раз.")
        return

    await state.update_data(name=name)
    await state.set_state(AddPurchase.quantity)
    await message.answer("Введите количество числом.")


@dp.message(AddPurchase.quantity, F.text)
async def add_quantity(message: Message, state: FSMContext):
    quantity_text = message.text.strip()
    if not quantity_text.isdigit() or int(quantity_text) < 1:
        await message.answer("Количество должно быть целым числом больше нуля.")
        return

    data = await state.get_data()
    with sqlite3.connect(DB_NAME) as db:
        db.execute(
            "INSERT INTO purchases (user_id, name, quantity) VALUES (?, ?, ?)",
            (message.from_user.id, data["name"], int(quantity_text))
        )

    await state.clear()
    await message.answer(f"Добавлено: {data['name']} — {quantity_text} шт.")


@dp.message(Command("list"))
async def show_list(message: Message):
    purchases = get_purchases(message.from_user.id)
    if not purchases:
        await message.answer("Список покупок пуст.")
        return

    await message.answer("Ваши покупки:")
    for purchase_id, name, quantity in purchases:
        await message.answer(
            f"{name} — {quantity} шт.",
            reply_markup=purchase_keyboard(purchase_id)
        )


@dp.callback_query(F.data.startswith("delete:"))
async def delete_purchase(callback: CallbackQuery):
    purchase_id = int(callback.data.split(":", 1)[1])
    with sqlite3.connect(DB_NAME) as db:
        cursor = db.execute(
            "DELETE FROM purchases WHERE id = ? AND user_id = ?",
            (purchase_id, callback.from_user.id)
        )

    if cursor.rowcount:
        await callback.message.edit_text("Покупка удалена.")
    else:
        await callback.answer("Покупка не найдена.", show_alert=True)
        return

    await callback.answer()


async def main():
    init_db()
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Задайте переменную окружения BOT_TOKEN")

    bot = Bot(token=token)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
