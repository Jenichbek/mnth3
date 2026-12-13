# keyboards:
# ReplyKeyboardMarkup - обычная клавиатура которая отображается вместо стандортного клав
# InlineKeyboardMarkup - кнопки рамположенный непосредственно под сообщением бота

# reply leyboard отправляет текстовое сообщение inline - keyboard -паозволяет выполнять действоие без отправки нового сообщения

# reply основные парапметры:
# keyboard - список кнопок
# resize_keyboard - изменение размера
# one_time_keyboard - скрытие клавиатуры
# is_persistent - постоянное отображение
# input_field_placeholder - подсказка в поле ввода

# inline основные параметры
# text - текст кнопки
# callbackdata - данные для обработчиков
# url - ссылка
# web_app - открытие web app

# CallBackQuery - это событие возникающее при нажатии inline кнопки с callback механизмом
# основные атрибуты
# from user - пользовватель
# messsage - исходное сообщение
# data - переданные данные
# _id_ - идентификатор запроса

# CallBack Data - это данные которые передаются обработчику при нажатии кнопки
# # CallBack Factory - это специальный механизм callback который позволяет создавать структурированые callback даные вместо форматирования строк
# основные возможности 
# pack - упаковка жанных
# unpack - распаковка данных
# филтрация callback по полям

# редактирование сообщений
# осн медоты
# edit_text() - изменение клавиатуры
# edit_reply_markup - изменение клавиатуры
# edit_caption - изменение описания
# delete - удаление сообщений

import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()

dp = Dispatcher()

def main_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="📚 Каталог", callback_data="catalog")
    builder.button(text="ℹ️ О боте", callback_data="about")
    builder.button(text="Расписание", callback_data="table")
    builder.button(text="Учителя", callback_data="teachers")
    builder.button(text="Контакты", callback_data="contacts")
    builder.adjust(1)
    return builder.as_markup()
def table_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="monday, Wednesday, Friday", callback_data="table:mwf")
    builder.button(text="Tuesday, Thursday, Saturday", callback_data="table:tts")
    builder.button(text="В меню", callback_data="home")
    builder.adjust(1)
    return builder.as_markup()
def catalog_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="🐍 Python", callback_data="course:python")
    builder.button(text="📂 SQL", callback_data="course:sql")
    builder.button(text="⬅️ В меню", callback_data="home")
    builder.adjust(1)
    return builder.as_markup()
def teacher_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="Палянча Палянчаев Палянчевич", callback_data="teachers:tch1")
    builder.button(text="Омурбеков Адилет Омурбекович", callback_data="teachers:tch2")
    builder.button(text="⬅️ В меню", callback_data="home")
    builder.adjust(1)
    return builder.as_markup()
def contacts_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="@Zeroy2389", callback_data="contacts:first_moderator")
    builder.button(text="⬅️ В меню", callback_data="home")
    return builder.as_markup()
def back_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ В меню", callback_data="home")
    return builder.as_markup()


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! Выберите раздел:",
        reply_markup=main_menu(),
    )

@dp.callback_query(F.data == "home")
async def show_home(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Главное меню:",
        reply_markup=main_menu(),
    )

@dp.callback_query(F.data == "catalog")
async def show_catalog(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Выберите курс:",
        reply_markup=catalog_menu(),
    )

@dp.callback_query(F.data == "about")
async def show_about(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Я учебный бот. Здесь можно посмотреть доступные курсы.",
        reply_markup=back_menu(),  
    )

@dp.callback_query(F.data == "table")
async def show_table_menu(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Наше расписание:",
        reply_markup=table_menu(),
    )

@dp.callback_query(F.data == "teachers")
async def show_teachers_menu(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Наши преподаватели:",
        reply_markup=teacher_menu(),
    )

@dp.callback_query(F.data == "contacts")
async def show_contacts_alert(callback: CallbackQuery):
    await callback.answer(
        "Напишите нам: @Zeroy2389",
        show_alert=True,
    )

@dp.callback_query(F.data.startswith("teachers:"))
async def show_teacher_detail(callback: CallbackQuery):
    await callback.answer()
    teacher_name = callback.data.split(":", maxsplit=1)[1]
    teachers = {
        "tch1": "Палянча Палянчаев Палянчевич - опытный преподаватель по Python.",
        "tch2": "Омурбеков Адилет Омурбекович - специалист по SQL и базам данных.",
    }
    text = teachers.get(teacher_name, "Преподаватель не найден.")
    await callback.message.edit_text(
        text,
        reply_markup=teacher_menu(),
    )

@dp.callback_query(F.data.startswith("course:"))
async def show_course_detail(callback: CallbackQuery):
    await callback.answer()
    course_name = callback.data.split(":", maxsplit=1)[1]
    courses = {
        "python": "🐍 Курс Python: основы языка и практика.",
        "sql": "📂 Курс SQL: запросы, фильтрация и работа с таблицами.",
    }
    text = courses.get(course_name, "Курс не найден.")
    await callback.message.edit_text(
        text,
        reply_markup=back_menu(),
    )

@dp.callback_query(F.data.startswith("table:"))
async def show_table_detail(callback: CallbackQuery):
    await callback.answer()
    table_name = callback.data.split(":", maxsplit=1)[1]
    tables = {
        "mwf": "Вы будете учиться в понедельник, среду и пятницу с 6 до 8 часов вечера.",
        "tts": "Вы будете учиться во вторник, четверг и субботу с 6 до 8 часов вечера.",
    }
    text = tables.get(table_name, "Дни не найдены.")
    await callback.message.edit_text(
        text,
        reply_markup=back_menu(),
    )

@dp.callback_query()
async def handle_unknown_callback(callback: CallbackQuery):
    await callback.answer("Действие не найдено", show_alert=True)

async def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Задайте переменную окружения BOT_TOKEN")

    bot = Bot(token=token)
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())
