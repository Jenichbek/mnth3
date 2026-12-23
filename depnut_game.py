import asyncio
import html
import math
import os
import random
import re
import sqlite3
import time

from aiogram import BaseMiddleware, Bot, Dispatcher, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()

dp = Dispatcher(storage=MemoryStorage())

# --- НАСТРОЙКИ АДМИНА ---
ADMIN_IDS = [7321903174]  # Впишите сюда ваш Telegram ID

# --- НАСТРОЙКИ БИЗНЕСА ---
# income — доход в час. Всё остальное считается от price и income.
BUSINESSES = {
    "shawarma": {"name": "Ларёк с шаурмой / Кофе с собой", "emoji": "🌯", "price": 1000, "income": 100},
    "carwash": {"name": "Автомойка самообслуживания", "emoji": "🚿", "price": 5000, "income": 550},
    "cyberclub": {"name": "Компьютерный клуб / Киберарена", "emoji": "🎮", "price": 10000, "income": 1200},
    "minimarket": {"name": "Магазин у дома / Мини-маркет", "emoji": "🏪", "price": 20000, "income": 2600},
    "restaurant": {"name": "Ресторан / Лаунж-бар", "emoji": "🍽️", "price": 50000, "income": 7000},
    "autosalon": {"name": "Автосалон премиум-класса", "emoji": "🚘", "price": 100000, "income": 15000},
    "construction": {"name": "Строительная компания", "emoji": "🏗️", "price": 250000, "income": 40000},
    "factory": {"name": "Завод / Промышленное производство", "emoji": "🏭", "price": 500000, "income": 85000},
    "mall": {"name": "Сеть торгово-развлекательных центров (ТРЦ)", "emoji": "🏬", "price": 2000000, "income": 350000},
    "corporation": {"name": "Нефтегазовая или IT-корпорация", "emoji": "🏢", "price": 10000000, "income": 2000000},
    # Доход 100x относительно обычного бизнеса с максимальным доходом 2 000 000$/час.
    "admin_holding": {"name": "Административный холдинг", "emoji": "👑", "price": 250000000, "income": 200000000, "access": "admin"},
    "licensed_holding": {"name": "Лицензированный холдинг", "emoji": "🏛️", "price": 500000000, "income": 200000000, "access": "permit"},
    "casino": {"name": "Казино-мегакомплекс", "emoji": "🎰", "price": 1_000_000_000_000, "income": 0},
    "techcenter": {"name": "Техцентр полного тюнинга", "emoji": "🛠️", "price": 5_000_000_000, "income": 0},
}
MAX_ACCUMULATE_HOURS = 12  # доход копится максимум столько часов, потом нужно собрать
SELL_RATE = 0.7  # при продаже возвращается 70% цены

HOUSES = {
    "room": {"name": "Комната в общежитии", "emoji": "🛏️", "price": 1_000},
    "hut": {"name": "Старый дачный домик", "emoji": "🛖", "price": 5_000},
    "trailer": {"name": "Жилой вагончик", "emoji": "🚐", "price": 15_000},
    "village": {"name": "Домик в деревне", "emoji": "🏚️", "price": 40_000},
    "studio": {"name": "Маленькая студия", "emoji": "🏠", "price": 100_000},
    "one_room": {"name": "Однокомнатная квартира", "emoji": "🏢", "price": 250_000},
    "two_room": {"name": "Двухкомнатная квартира", "emoji": "🏢", "price": 500_000},
    "three_room": {"name": "Трёхкомнатная квартира", "emoji": "🏢", "price": 1_000_000},
    "townhouse": {"name": "Таунхаус", "emoji": "🏘️", "price": 2_500_000},
    "cottage": {"name": "Загородный коттедж", "emoji": "🏡", "price": 5_000_000},
    "penthouse": {"name": "Пентхаус", "emoji": "🌆", "price": 10_000_000},
    "mansion": {"name": "Большой особняк", "emoji": "🏰", "price": 25_000_000},
    "villa": {"name": "Вилла у моря", "emoji": "🌴", "price": 50_000_000},
    "lake_house": {"name": "Дом у озера", "emoji": "🌅", "price": 100_000_000},
    "country_estate": {"name": "Загородная усадьба", "emoji": "🌳", "price": 250_000_000},
    "sky_villa": {"name": "Небесная вилла", "emoji": "☁️", "price": 500_000_000},
    "palace": {"name": "Дворец", "emoji": "👑", "price": 1_000_000_000},
    "private_island": {"name": "Частный остров с резиденцией", "emoji": "🏝️", "price": 5_000_000_000},
    "royal_estate": {"name": "Королевская резиденция", "emoji": "💎", "price": 25_000_000_000},
    "moon_house": {"name": "Лунный мегадом", "emoji": "🚀", "price": 100_000_000_000},
}
HOME_GUARDS = {
    0: {"name": "Без охраны", "emoji": "🔓", "price": 0, "protection": 0},
    1: {"name": "Сторожевая собака", "emoji": "🐕", "price": 25_000, "protection": 5},
    2: {"name": "Обычная охрана", "emoji": "🛡️", "price": 250_000, "protection": 10},
    3: {"name": "Элитная охрана", "emoji": "💂", "price": 2_500_000, "protection": 15},
}

# --- НАСТРОЙКИ ТРАНСПОРТА ---
# speed — максимальная скорость стока (км/ч)
CARS = {
    "vaz2107": {"name": "ВАЗ-2107", "emoji": "🚗", "price": 1500, "speed": 140},
    "priora": {"name": "Lada Priora", "emoji": "🚙", "price": 3500, "speed": 185},
    "camry": {"name": "Toyota Camry XV70", "emoji": "🚘", "price": 12000, "speed": 210},
    "bmw3": {"name": "BMW 3 Series G20", "emoji": "🏎", "price": 25000, "speed": 250},
    "lx570": {"name": "Lexus LX 570", "emoji": "🚙", "price": 40000, "speed": 210},
    "eclass": {"name": "Mercedes-Benz E-Class", "emoji": "🚘", "price": 45000, "speed": 250},
    "porsche": {"name": "Porsche 911 Carrera", "emoji": "🏎", "price": 90000, "speed": 293},
    "g63": {"name": "Mercedes-Benz G 63 AMG", "emoji": "🚙", "price": 120000, "speed": 220},
    "urus": {"name": "Lamborghini Urus", "emoji": "🏎", "price": 150000, "speed": 305},
    "phantom": {"name": "Rolls-Royce Phantom", "emoji": "👑", "price": 400000, "speed": 250},
}

PLANES = {
    "an2": {"name": "Ан-2 «Кукурузник»", "emoji": "🛩", "price": 80000, "speed": 258},
    "cessna172": {"name": "Cessna 172 Skyhawk", "emoji": "🛩", "price": 150000, "speed": 302},
    "r44": {"name": "Robinson R44", "emoji": "🚁", "price": 250000, "speed": 240},
    "malibu": {"name": "Piper PA-46 Malibu", "emoji": "🛩", "price": 500000, "speed": 360},
    "h125": {"name": "Airbus H125", "emoji": "🚁", "price": 900000, "speed": 287},
    "pc12": {"name": "Pilatus PC-12", "emoji": "✈️", "price": 1800000, "speed": 528},
    "cj4": {"name": "Cessna Citation CJ4", "emoji": "✈️", "price": 4000000, "speed": 835},
    "s76": {"name": "Sikorsky S-76", "emoji": "🚁", "price": 7000000, "speed": 296},
    "g650er": {"name": "Gulfstream G650ER", "emoji": "🛫", "price": 20000000, "speed": 982},
    "bbj": {"name": "Boeing BBJ 747-8", "emoji": "🛫", "price": 60000000, "speed": 988},
}

BOATS = {
    "ufimka": {"name": "ПВХ-лодка «Уфимка»", "emoji": "🛶", "price": 500, "speed": 25},
    "kazanka": {"name": "«Казанка» / «Прогресс»", "emoji": "🚤", "price": 3000, "speed": 50},
    "ar195": {"name": "Yamaha AR195", "emoji": "🚤", "price": 25000, "speed": 85},
    "vr6": {"name": "Bayliner VR6", "emoji": "🚤", "price": 60000, "speed": 80},
    "aquarama": {"name": "Riva Aquarama", "emoji": "⛵", "price": 250000, "speed": 80},
    "axopar": {"name": "Axopar 37 Sun-Top", "emoji": "🚤", "price": 400000, "speed": 93},
    "predator65": {"name": "Sunseeker Predator 65", "emoji": "🛥", "price": 2500000, "speed": 80},
    "y85": {"name": "Princess Y85", "emoji": "🛥", "price": 8000000, "speed": 44},
    "oasis40": {"name": "Benetti Oasis 40M", "emoji": "🛳", "price": 30000000, "speed": 31},
    "azzam": {"name": "Azzam / Dilbar (мегаяхта)", "emoji": "🛳", "price": 500000000, "speed": 58},
}

SUPERCARS = {
    "gtr": {"name": "Nissan GT-R R35", "emoji": "🏎", "price": 200000, "speed": 315},
    "r8": {"name": "Audi R8 V10", "emoji": "🏎", "price": 280000, "speed": 331},
    "f8": {"name": "Ferrari F8 Tributo", "emoji": "🏎", "price": 520000, "speed": 340},
    "huracan": {"name": "Lamborghini Huracán Evo", "emoji": "🏎", "price": 640000, "speed": 325},
    "mclaren720s": {"name": "McLaren 720S", "emoji": "🏎", "price": 900000, "speed": 341},
    "svj": {"name": "Lamborghini Aventador SVJ", "emoji": "🏎", "price": 1500000, "speed": 350},
    "sf90": {"name": "Ferrari SF90 Stradale", "emoji": "🏎", "price": 2200000, "speed": 340},
    "chiron": {"name": "Bugatti Chiron", "emoji": "🏎", "price": 4000000, "speed": 420},
    "jesko": {"name": "Koenigsegg Jesko", "emoji": "🏎", "price": 6000000, "speed": 480},
    "chironss": {"name": "Bugatti Chiron Super Sport 300+", "emoji": "🏎", "price": 8000000, "speed": 490},
}

ALL_VEHICLES = {**CARS, **PLANES, **BOATS, **SUPERCARS}

# Разделы салонов. tune — названия улучшений (в БД это колонки engine / ecu / tires)
KINDS = {
    "cars": {
        "catalog": CARS,
        "title": "🚗 Автомир",
        "shop": "🏪 Автосалон",
        "garage": "🅿️ Мой гараж",
        "market": "🛒 Рынок машин",
        "storage_in": "в гараже",
        "tune": {"engine": "🔧 Двигатель", "ecu": "💾 Чип-тюнинг", "tires": "🛞 Шины"},
    },
    "planes": {
        "catalog": PLANES,
        "title": "✈️ Самолёты и вертолёты",
        "shop": "🏪 Авиасалон",
        "garage": "🛩 Мой ангар",
        "market": "🛒 Рынок авиации",
        "storage_in": "в ангаре",
        "tune": {"engine": "🔧 Двигатель", "ecu": "🧭 Авионика", "tires": "🪶 Аэродинамика"},
    },
    "boats": {
        "catalog": BOATS,
        "title": "🛥 Лодки и яхты",
        "shop": "⚓ Яхт-салон",
        "garage": "⚓ Мой причал",
        "market": "🛒 Рынок лодок и яхт",
        "storage_in": "на причале",
        "tune": {"engine": "🔧 Мотор", "ecu": "⚙️ Винт", "tires": "🌊 Обводы корпуса"},
    },
    "supers": {
        "catalog": SUPERCARS,
        "title": "🏁 Суперкары",
        "shop": "🏪 Суперкар-салон",
        "garage": "🅿️ Мой гараж суперкаров",
        "market": "🛒 Рынок суперкаров",
        "storage_in": "в гараже суперкаров",
        "tune": {"engine": "🔧 Двигатель", "ecu": "💾 Чип-тюнинг", "tires": "🛞 Гоночные шины"},
    },
}
KIND_BY_KEY = {key: kind for kind, k in KINDS.items() for key in k["catalog"]}

# cost — доля цены за 1 уровень (уровень N стоит cost * price * N)
# speed — прибавка к скорости стока за каждый уровень
TUNING = {
    "engine": {"cost": 0.10, "speed": 0.05},
    "ecu": {"cost": 0.05, "speed": 0.03},
    "tires": {"cost": 0.04, "speed": 0.02},
}
MAX_TUNE_LEVEL = 3
CAR_SELL_RATE = 0.6  # дилер выкупает за 60% (цена + вложенное в тюнинг)
MARKET_FEE = 0.05  # комиссия рынка с продавца
MAX_CARS = 15  # максимум единиц транспорта в каждом разделе
MARKET_PAGE_SIZE = 8
MAX_LIST_PRICE = 1_000_000_000

# --- НАСТРОЙКИ ГОНОК (участвуют только суперкары) ---
RACE_FEE = 0.05  # комиссия с банка в гонках игрок против игрока
MAX_OPEN_RACES = 3  # сколько заездов игрок может держать открытыми
RACE_PAGE_SIZE = 8
RACE_STAKES = [1000, 5000, 25000, 100000, 500000, 2000000]
SPEED_JITTER = 0.10  # итоговая скорость в заезде = скорость * (0.9 .. 1.1)
# Заезд с ботом: честные коэффициенты (выплата считается от шанса победы)
BOT_STAKES = [1000, 5000, 25000, 100000, 500000]
BOT_EDGE = 0.05  # преимущество казино: ожидаемая выплата = 95% от ставки
BOT_MIN_WIN = 0.03  # соперник слишком сильный / слишком слабый — заезд недоступен
BOT_MAX_WIN = 0.97
BOT_TIERS = {
    "novice": ("🟢 Новичок", 300),
    "pro": ("🟡 Профи", 360),
    "legend": ("🔴 Легенда", 430),
    "mythic": ("⚫ Миф", 500),
}

# --- УРОВНИ И РАБОТЫ ---
# Уровень растёт от опыта: для уровня N нужно 100 * (N-1)^2 XP.
MAX_LEVEL = 30
# level — с какого уровня доступна, cooldown — откат в секундах
JOBS = {
    "factory": {"name": "Завод", "emoji": "🏭", "level": 1, "reward": 15, "xp": 5, "cooldown": 10},
    "construction": {"name": "Стройка", "emoji": "🏗", "level": 1, "reward": 35, "xp": 8, "cooldown": 10},
    "office": {"name": "Офис", "emoji": "🏢", "level": 1, "reward": 70, "xp": 10, "cooldown": 10},
    "taxi": {"name": "Таксист", "emoji": "🚕", "level": 2, "reward": 120, "xp": 12, "cooldown": 15},
    "trucker": {"name": "Дальнобойщик", "emoji": "🚚", "level": 3, "reward": 250, "xp": 18, "cooldown": 20},
    "chef": {"name": "Повар", "emoji": "👨‍🍳", "level": 4, "reward": 450, "xp": 25, "cooldown": 25},
    "programmer": {"name": "Программист", "emoji": "💻", "level": 6, "reward": 900, "xp": 35, "cooldown": 30},
    "mechanic": {"name": "Автомеханик", "emoji": "🔧", "level": 8, "reward": 1600, "xp": 45, "cooldown": 40},
    "doctor": {"name": "Врач", "emoji": "🩺", "level": 10, "reward": 3000, "xp": 60, "cooldown": 50},
    "pilot": {"name": "Пилот", "emoji": "✈️", "level": 13, "reward": 6000, "xp": 80, "cooldown": 60},
    "lawyer": {"name": "Адвокат", "emoji": "⚖️", "level": 16, "reward": 10000, "xp": 100, "cooldown": 75},
    "broker": {"name": "Брокер", "emoji": "📈", "level": 20, "reward": 20000, "xp": 130, "cooldown": 90},
    "engineer": {"name": "Инженер космодрома", "emoji": "🚀", "level": 25, "reward": 40000, "xp": 180, "cooldown": 120},
    "ceo": {"name": "Директор корпорации", "emoji": "👑", "level": 30, "reward": 80000, "xp": 250, "cooldown": 180},
}

# --- НАСТРОЙКИ БАЗЫ ДАННЫХ SQLite ---
conn = sqlite3.connect("game.db")
cursor = conn.cursor()
cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        nickname TEXT,
        password TEXT,
        balance INTEGER DEFAULT 0,
        last_work REAL DEFAULT 0
    )
""")
cursor.execute("""
    CREATE TABLE IF NOT EXISTS businesses (
        user_id INTEGER,
        biz_key TEXT,
        last_collect REAL,
        PRIMARY KEY (user_id, biz_key)
    )
""")
cursor.execute("""
    CREATE TABLE IF NOT EXISTS cars (
        car_id INTEGER PRIMARY KEY AUTOINCREMENT,
        owner_id INTEGER NOT NULL,
        car_key TEXT NOT NULL,
        engine INTEGER DEFAULT 0,
        ecu INTEGER DEFAULT 0,
        tires INTEGER DEFAULT 0,
        listed_price INTEGER
    )
""")
cursor.execute("""
    CREATE TABLE IF NOT EXISTS races (
        race_id INTEGER PRIMARY KEY AUTOINCREMENT,
        creator_id INTEGER NOT NULL,
        car_id INTEGER NOT NULL,
        stake INTEGER NOT NULL,
        created REAL
    )
""")
cursor.execute("""
    CREATE TABLE IF NOT EXISTS banks (
        owner_id INTEGER PRIMARY KEY,
        vault INTEGER NOT NULL DEFAULT 500000,
        created REAL NOT NULL
    )
""")
cursor.execute("CREATE TABLE IF NOT EXISTS bank_workers (user_id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL, last_shift REAL NOT NULL DEFAULT 0)")
cursor.execute("CREATE TABLE IF NOT EXISTS bank_loans (user_id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL, principal INTEGER NOT NULL, created REAL NOT NULL)")
cursor.execute("CREATE TABLE IF NOT EXISTS player_items (user_id INTEGER NOT NULL, item_key TEXT NOT NULL, amount INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(user_id, item_key))")
cursor.execute("CREATE TABLE IF NOT EXISTS user_bans (user_id INTEGER PRIMARY KEY, reason TEXT)")
cursor.execute("CREATE TABLE IF NOT EXISTS business_permits (user_id INTEGER PRIMARY KEY, granted_by INTEGER NOT NULL, granted_at REAL NOT NULL)")
cursor.execute("CREATE TABLE IF NOT EXISTS casino_owners (slot INTEGER PRIMARY KEY CHECK(slot = 1), owner_id INTEGER UNIQUE NOT NULL, created REAL NOT NULL)")
cursor.execute("CREATE TABLE IF NOT EXISTS homes (user_id INTEGER NOT NULL, home_key TEXT NOT NULL, guard_level INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(user_id, home_key))")
cursor.execute("CREATE TABLE IF NOT EXISTS techcenter_owners (slot INTEGER PRIMARY KEY CHECK(slot = 1), owner_id INTEGER UNIQUE NOT NULL, created REAL NOT NULL)")
cursor.execute("CREATE TABLE IF NOT EXISTS techcenter_mods (car_id INTEGER PRIMARY KEY, paint TEXT NOT NULL DEFAULT '', bodykit INTEGER NOT NULL DEFAULT 0)")
cursor.execute("PRAGMA table_info(banks)")
if "security" not in [col[1] for col in cursor.fetchall()]:
    cursor.execute("ALTER TABLE banks ADD COLUMN security INTEGER NOT NULL DEFAULT 0")
# миграция: колонка опыта для старых баз
cursor.execute("PRAGMA table_info(users)")
if "xp" not in [col[1] for col in cursor.fetchall()]:
    cursor.execute("ALTER TABLE users ADD COLUMN xp INTEGER DEFAULT 0")
conn.commit()


def get_user(user_id: int):
    cursor.execute(
        "SELECT user_id, nickname, password, balance, last_work FROM users WHERE user_id = ?",
        (user_id,),
    )
    return cursor.fetchone()


def create_user(user_id: int, nickname: str, password: str):
    cursor.execute(
        "INSERT INTO users (user_id, nickname, password, balance, last_work) VALUES (?, ?, ?, 0, 0)",
        (user_id, nickname, password),
    )
    conn.commit()


def update_balance(user_id: int, amount: int):
    cursor.execute(
        "UPDATE users SET balance = balance + ? WHERE user_id = ?",
        (amount, user_id),
    )
    conn.commit()
def casino_owner_id():
    cursor.execute("SELECT owner_id FROM casino_owners WHERE slot = 1")
    row = cursor.fetchone()
    return row[0] if row else None


def charge_game_stake(user_id: int, amount: int) -> bool:
    if amount <= 0:
        return False
    conn.execute("BEGIN IMMEDIATE")
    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?", (amount, user_id, amount))
    if cursor.rowcount != 1:
        conn.rollback()
        return False
    owner_id = casino_owner_id()
    if owner_id is not None:
        cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, owner_id))
    conn.commit()
    return True


def refund_game_stake(user_id: int, amount: int) -> bool:
    owner_id = casino_owner_id()
    if owner_id is None or owner_id == user_id:
        update_balance(user_id, amount)
        return True
    conn.execute("BEGIN IMMEDIATE")
    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?", (amount, owner_id, amount))
    if cursor.rowcount == 1:
        cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
        conn.commit()
        return True
    conn.rollback()
    update_balance(user_id, amount)
    return False


def update_work_time(user_id: int, timestamp: float):
    cursor.execute(
        "UPDATE users SET last_work = ? WHERE user_id = ?",
        (timestamp, user_id),
    )
    conn.commit()


# ---------- ФУНКЦИИ БИЗНЕСА ----------
def get_businesses(user_id: int) -> dict:
    """Возвращает {biz_key: last_collect} для всех бизнесов игрока."""
    cursor.execute(
        "SELECT biz_key, last_collect FROM businesses WHERE user_id = ?",
        (user_id,),
    )
    return {key: last for key, last in cursor.fetchall() if key in BUSINESSES}


def pending_income(biz_key: str, last_collect: float, now: float) -> int:
    hours = min((now - last_collect) / 3600, MAX_ACCUMULATE_HOURS)
    return int(max(hours, 0) * BUSINESSES[biz_key]["income"])


def sell_price(biz_key: str) -> int:
    return int(BUSINESSES[biz_key]["price"] * SELL_RATE)



def can_access_business(user_id: int, biz_key: str) -> bool:
    biz = BUSINESSES.get(biz_key)
    if not biz:
        return False
    access = biz.get("access")
    if access == "admin":
        return user_id in ADMIN_IDS
    if access == "permit" and user_id not in ADMIN_IDS:
        cursor.execute("SELECT 1 FROM business_permits WHERE user_id = ?", (user_id,))
        return cursor.fetchone() is not None
    return True

def techcenter_owner_id():
    cursor.execute("SELECT owner_id FROM techcenter_owners WHERE slot = 1")
    row = cursor.fetchone()
    return row[0] if row else None


def buy_business_db(user_id: int, biz_key: str) -> str:
    """Возвращает код результата покупки бизнеса."""
    if biz_key not in BUSINESSES:
        return "bad_key"
    if not can_access_business(user_id, biz_key):
        return "no_permission"
    price = BUSINESSES[biz_key]["price"]
    if biz_key in {"casino", "techcenter"}:
        conn.execute("BEGIN IMMEDIATE")
        owner_id = casino_owner_id() if biz_key == "casino" else techcenter_owner_id()
        if owner_id is not None:
            conn.rollback()
            return "owned" if owner_id == user_id else ("casino_owned" if biz_key == "casino" else "techcenter_owned")
        cursor.execute("SELECT 1 FROM businesses WHERE user_id = ? AND biz_key = ?", (user_id, biz_key))
        if cursor.fetchone():
            conn.rollback()
            return "owned"
        cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?", (price, user_id, price))
        if cursor.rowcount != 1:
            conn.rollback()
            return "no_money"
        cursor.execute("INSERT INTO businesses(user_id, biz_key, last_collect) VALUES (?, ?, ?)", (user_id, biz_key, time.time()))
        if biz_key == "casino":
            cursor.execute("INSERT INTO casino_owners(slot, owner_id, created) VALUES (1, ?, ?)", (user_id, time.time()))
        else:
            cursor.execute("INSERT INTO techcenter_owners(slot, owner_id, created) VALUES (1, ?, ?)", (user_id, time.time()))
        conn.commit()
        return "ok"

    cursor.execute("SELECT 1 FROM businesses WHERE user_id = ? AND biz_key = ?", (user_id, biz_key))
    if cursor.fetchone():
        return "owned"
    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?", (price, user_id, price))
    if cursor.rowcount == 0:
        conn.rollback()
        return "no_money"
    cursor.execute("INSERT INTO businesses (user_id, biz_key, last_collect) VALUES (?, ?, ?)", (user_id, biz_key, time.time()))
    conn.commit()
    return "ok"

def sell_business_db(user_id: int, biz_key: str):
    """Продаёт бизнес. Возвращает (выручка, накопленный доход) или None, если бизнеса нет."""
    cursor.execute(
        "SELECT last_collect FROM businesses WHERE user_id = ? AND biz_key = ?",
        (user_id, biz_key),
    )
    row = cursor.fetchone()
    if not row:
        return None

    cursor.execute(
        "DELETE FROM businesses WHERE user_id = ? AND biz_key = ?",
        (user_id, biz_key),
    )
    if cursor.rowcount == 0:
        conn.rollback()
        return None

    income = pending_income(biz_key, row[0], time.time())
    price = sell_price(biz_key)
    cursor.execute(
        "UPDATE users SET balance = balance + ? WHERE user_id = ?",
        (price + income, user_id),
    )
    if biz_key == "casino":
        cursor.execute("DELETE FROM casino_owners WHERE slot = 1 AND owner_id = ?", (user_id,))
    elif biz_key == "techcenter":
        cursor.execute("DELETE FROM techcenter_owners WHERE slot = 1 AND owner_id = ?", (user_id,))
    conn.commit()
    return price, income


def collect_income_db(user_id: int) -> int:
    """Собирает доход со всех бизнесов. Возвращает собранную сумму."""
    now = time.time()
    owned = get_businesses(user_id)
    total = sum(pending_income(key, last, now) for key, last in owned.items())
    if total <= 0:
        return 0

    cursor.execute(
        "UPDATE businesses SET last_collect = ? WHERE user_id = ?",
        (now, user_id),
    )
    cursor.execute(
        "UPDATE users SET balance = balance + ? WHERE user_id = ?",
        (total, user_id),
    )
    conn.commit()
    return total


# ---------- ФУНКЦИИ ТРАНСПОРТА ----------
CAR_COLS = "car_id, owner_id, car_key, engine, ecu, tires, listed_price"
TUNE_INDEX = {"engine": 3, "ecu": 4, "tires": 5}


def fmt(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def kind_of(car_key: str) -> str:
    return KIND_BY_KEY[car_key]


def tune_label(car_key: str, cat: str) -> str:
    return KINDS[kind_of(car_key)]["tune"][cat]


def tune_cost(car_key: str, cat: str, level: int) -> int:
    return int(ALL_VEHICLES[car_key]["price"] * TUNING[cat]["cost"] * level)


def car_speed(car_key: str, engine: int, ecu: int, tires: int) -> int:
    bonus = (
        engine * TUNING["engine"]["speed"]
        + ecu * TUNING["ecu"]["speed"]
        + tires * TUNING["tires"]["speed"]
    )
    return int(round(ALL_VEHICLES[car_key]["speed"] * (1 + bonus)))


def speed_of(car) -> int:
    return car_speed(car[2], car[3], car[4], car[5])


def car_value(car) -> int:
    """За сколько дилер выкупит транспорт."""
    key = car[2]
    spent = 0
    for cat, idx in TUNE_INDEX.items():
        for lvl in range(1, car[idx] + 1):
            spent += tune_cost(key, cat, lvl)
    return int((ALL_VEHICLES[key]["price"] + spent) * CAR_SELL_RATE)


def get_car(car_id: int):
    cursor.execute(f"SELECT {CAR_COLS} FROM cars WHERE car_id = ?", (car_id,))
    row = cursor.fetchone()
    return row if row and row[2] in ALL_VEHICLES else None


def _kind_filter(kind):
    """Кусок SQL и параметры для фильтра по разделу (kind=None — без фильтра)."""
    if kind is None:
        return "", ()
    keys = tuple(KINDS[kind]["catalog"])
    return f" AND car_key IN ({','.join('?' * len(keys))})", keys


def get_user_cars(user_id: int, kind=None) -> list:
    flt, params = _kind_filter(kind)
    cursor.execute(
        f"SELECT {CAR_COLS} FROM cars WHERE owner_id = ?{flt} ORDER BY car_id",
        (user_id, *params),
    )
    return [r for r in cursor.fetchall() if r[2] in ALL_VEHICLES]


def count_user_cars(user_id: int, kind=None) -> int:
    flt, params = _kind_filter(kind)
    cursor.execute(
        f"SELECT COUNT(*) FROM cars WHERE owner_id = ?{flt}",
        (user_id, *params),
    )
    return cursor.fetchone()[0]


def buy_car_db(user_id: int, car_key: str) -> str:
    """'ok', 'full' или 'no_money'. Списание и выдача — атомарно."""
    if count_user_cars(user_id, kind_of(car_key)) >= MAX_CARS:
        return "full"
    price = ALL_VEHICLES[car_key]["price"]
    cursor.execute(
        "UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?",
        (price, user_id, price),
    )
    if cursor.rowcount == 0:
        conn.rollback()
        return "no_money"
    cursor.execute(
        "INSERT INTO cars (owner_id, car_key) VALUES (?, ?)",
        (user_id, car_key),
    )
    conn.commit()
    return "ok"


def sell_car_db(user_id: int, car_id: int):
    """Продажа дилеру. Возвращает (статус, сумма): 'ok', 'none' или 'listed'."""
    car = get_car(car_id)
    if not car or car[1] != user_id:
        return "none", 0
    if car[6] is not None:
        return "listed", 0
    if car_in_race(car_id):
        return "inrace", 0
    value = car_value(car)
    cursor.execute(
        "DELETE FROM cars WHERE car_id = ? AND owner_id = ? AND listed_price IS NULL",
        (car_id, user_id),
    )
    if cursor.rowcount == 0:
        conn.rollback()
        return "none", 0
    cursor.execute(
        "UPDATE users SET balance = balance + ? WHERE user_id = ?",
        (value, user_id),
    )
    conn.commit()
    return "ok", value


def tune_car_db(user_id: int, car_id: int, cat: str):
    """Апгрейд на 1 уровень. Возвращает (статус, стоимость)."""
    if cat not in TUNING:
        return "none", 0
    car = get_car(car_id)
    if not car or car[1] != user_id:
        return "none", 0
    if car[6] is not None:
        return "listed", 0
    level = car[TUNE_INDEX[cat]]
    if level >= MAX_TUNE_LEVEL:
        return "max", 0
    cost = tune_cost(car[2], cat, level + 1)
    cursor.execute(
        "UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?",
        (cost, user_id, cost),
    )
    if cursor.rowcount == 0:
        conn.rollback()
        return "no_money", cost
    # cat проверен по белому списку TUNING выше
    cursor.execute(
        f"UPDATE cars SET {cat} = {cat} + 1 WHERE car_id = ? AND owner_id = ?",
        (car_id, user_id),
    )
    conn.commit()
    return "ok", cost


def list_car_db(user_id: int, car_id: int, price: int) -> bool:
    if car_in_race(car_id):
        return False
    cursor.execute(
        "UPDATE cars SET listed_price = ? WHERE car_id = ? AND owner_id = ? AND listed_price IS NULL",
        (price, car_id, user_id),
    )
    ok = cursor.rowcount > 0
    conn.commit()
    return ok


def unlist_car_db(user_id: int, car_id: int) -> bool:
    cursor.execute(
        "UPDATE cars SET listed_price = NULL WHERE car_id = ? AND owner_id = ? AND listed_price IS NOT NULL",
        (car_id, user_id),
    )
    ok = cursor.rowcount > 0
    conn.commit()
    return ok


def market_count(kind: str) -> int:
    flt, params = _kind_filter(kind)
    cursor.execute(
        f"SELECT COUNT(*) FROM cars WHERE listed_price IS NOT NULL{flt}", params
    )
    return cursor.fetchone()[0]


def market_rows(kind: str, page: int) -> list:
    flt, params = _kind_filter(kind)
    cursor.execute(
        f"SELECT {CAR_COLS} FROM cars WHERE listed_price IS NOT NULL{flt} "
        "ORDER BY listed_price ASC, car_id ASC LIMIT ? OFFSET ?",
        (*params, MARKET_PAGE_SIZE, page * MARKET_PAGE_SIZE),
    )
    return [r for r in cursor.fetchall() if r[2] in ALL_VEHICLES]


def market_buy_db(buyer_id: int, car_id: int):
    """Покупка с рынка. Возвращает (статус, цена, выплата продавцу, id продавца)."""
    cursor.execute(
        "SELECT owner_id, listed_price, car_key FROM cars WHERE car_id = ?", (car_id,)
    )
    row = cursor.fetchone()
    if not row or row[1] is None or row[2] not in ALL_VEHICLES:
        return "gone", 0, 0, 0
    seller_id, price, car_key = row
    if seller_id == buyer_id:
        return "own", price, 0, seller_id
    if count_user_cars(buyer_id, kind_of(car_key)) >= MAX_CARS:
        return "full", price, 0, seller_id

    cursor.execute(
        "UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?",
        (price, buyer_id, price),
    )
    if cursor.rowcount == 0:
        conn.rollback()
        return "no_money", price, 0, seller_id

    cursor.execute(
        "UPDATE cars SET owner_id = ?, listed_price = NULL "
        "WHERE car_id = ? AND owner_id = ? AND listed_price = ?",
        (buyer_id, car_id, seller_id, price),
    )
    if cursor.rowcount == 0:
        conn.rollback()
        return "gone", 0, 0, 0

    payout = price - int(price * MARKET_FEE)
    cursor.execute(
        "UPDATE users SET balance = balance + ? WHERE user_id = ?",
        (payout, seller_id),
    )
    conn.commit()
    return "ok", price, payout, seller_id


# ---------- ОПЫТ И УРОВНИ ----------
def level_from_xp(xp: int) -> int:
    return min(MAX_LEVEL, math.isqrt(max(xp, 0) // 100) + 1)


def xp_for_level(level: int) -> int:
    return 100 * (level - 1) ** 2


def get_xp(user_id: int) -> int:
    cursor.execute("SELECT xp FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    return (row[0] or 0) if row else 0


def add_xp(user_id: int, amount: int):
    cursor.execute(
        "UPDATE users SET xp = COALESCE(xp, 0) + ? WHERE user_id = ?",
        (amount, user_id),
    )
    conn.commit()


def xp_line(user_id: int) -> str:
    xp = get_xp(user_id)
    level = level_from_xp(xp)
    if level >= MAX_LEVEL:
        return f"⭐ Уровень: <b>{level}</b> (максимальный, {fmt(xp)} XP)"
    return f"⭐ Уровень: <b>{level}</b> ({fmt(xp)}/{fmt(xp_for_level(level + 1))} XP)"


# ---------- ГОНКИ ----------
def race_score(speed: float) -> float:
    return speed * random.uniform(1 - SPEED_JITTER, 1 + SPEED_JITTER)


def win_prob(a: float, b: float) -> float:
    """Вероятность того, что a*U1 > b*U2, где U ~ равномерно [0.9; 1.1]."""
    n = 400
    lo, width = 1 - SPEED_JITTER, 2 * SPEED_JITTER
    total = 0.0
    for i in range(n):
        u1 = lo + width * (i + 0.5) / n
        t = a * u1 / b
        total += min(1.0, max(0.0, (t - lo) / width))
    return total / n


def bot_offer(speed: int, bot_speed: int):
    """(шанс победы, общий множитель выплаты, доступен ли заезд)."""
    p = win_prob(speed, bot_speed)
    allowed = BOT_MIN_WIN <= p <= BOT_MAX_WIN
    mult = min(25.0, max(1.0, round((1 - BOT_EDGE) / max(p, 0.0001), 2)))
    return p, mult, allowed


def car_in_race(car_id: int) -> bool:
    cursor.execute("SELECT 1 FROM races WHERE car_id = ?", (car_id,))
    return cursor.fetchone() is not None


def eligible_race_car(user_id: int, car_id: int):
    """Суперкар игрока, который не выставлен на рынок."""
    car = get_car(car_id)
    if (
        car
        and car[1] == user_id
        and kind_of(car[2]) == "supers"
        and car[6] is None
    ):
        return car
    return None


def count_open_races(user_id: int) -> int:
    cursor.execute("SELECT COUNT(*) FROM races WHERE creator_id = ?", (user_id,))
    return cursor.fetchone()[0]


def create_race_db(user_id: int, car_id: int, stake: int) -> str:
    """'ok', 'bad', 'no_car', 'limit' или 'no_money'. Ставка замораживается."""
    if not isinstance(stake, int) or stake <= 0:
        return "bad"
    if not eligible_race_car(user_id, car_id):
        return "no_car"
    if car_in_race(car_id) or count_open_races(user_id) >= MAX_OPEN_RACES:
        return "limit"
    cursor.execute(
        "UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?",
        (stake, user_id, stake),
    )
    if cursor.rowcount == 0:
        conn.rollback()
        return "no_money"
    cursor.execute(
        "INSERT INTO races (creator_id, car_id, stake, created) VALUES (?, ?, ?, ?)",
        (user_id, car_id, stake, time.time()),
    )
    conn.commit()
    return "ok"


def cancel_race_db(user_id: int, race_id: int):
    """Отмена своего заезда с возвратом ставки. Возвращает сумму или None."""
    cursor.execute(
        "SELECT stake FROM races WHERE race_id = ? AND creator_id = ?",
        (race_id, user_id),
    )
    row = cursor.fetchone()
    if not row:
        return None
    cursor.execute(
        "DELETE FROM races WHERE race_id = ? AND creator_id = ?", (race_id, user_id)
    )
    if cursor.rowcount == 0:
        conn.rollback()
        return None
    cursor.execute(
        "UPDATE users SET balance = balance + ? WHERE user_id = ?", (row[0], user_id)
    )
    conn.commit()
    return row[0]


def race_count() -> int:
    cursor.execute("SELECT COUNT(*) FROM races")
    return cursor.fetchone()[0]


def race_rows(page: int) -> list:
    """(race_id, creator_id, car_id, stake, car_key, engine, ecu, tires)"""
    cursor.execute(
        "SELECT r.race_id, r.creator_id, r.car_id, r.stake, c.car_key, c.engine, c.ecu, c.tires "
        "FROM races r JOIN cars c ON c.car_id = r.car_id "
        "ORDER BY r.stake ASC, r.race_id ASC LIMIT ? OFFSET ?",
        (RACE_PAGE_SIZE, page * RACE_PAGE_SIZE),
    )
    return [r for r in cursor.fetchall() if r[4] in ALL_VEHICLES]


def get_race(race_id: int):
    cursor.execute(
        "SELECT r.race_id, r.creator_id, r.car_id, r.stake, c.car_key, c.engine, c.ecu, c.tires "
        "FROM races r JOIN cars c ON c.car_id = r.car_id WHERE r.race_id = ?",
        (race_id,),
    )
    row = cursor.fetchone()
    return row if row and row[4] in ALL_VEHICLES else None


def join_race_db(joiner_id: int, race_id: int, car_id: int):
    """Участие в чужом заезде. Возвращает (статус, данные)."""
    cursor.execute(
        "SELECT creator_id, car_id, stake FROM races WHERE race_id = ?", (race_id,)
    )
    row = cursor.fetchone()
    if not row:
        return "gone", {}
    creator_id, creator_car_id, stake = row
    if creator_id == joiner_id:
        return "own", {}

    my_car = eligible_race_car(joiner_id, car_id)
    if not my_car:
        return "no_car", {}

    c_car = eligible_race_car(creator_id, creator_car_id)
    if not c_car:
        # у создателя пропал суперкар — заезд отменяется, ставка возвращается
        cursor.execute("DELETE FROM races WHERE race_id = ?", (race_id,))
        cursor.execute(
            "UPDATE users SET balance = balance + ? WHERE user_id = ?",
            (stake, creator_id),
        )
        conn.commit()
        return "invalid", {}

    cursor.execute("DELETE FROM races WHERE race_id = ?", (race_id,))
    if cursor.rowcount == 0:
        conn.rollback()
        return "gone", {}
    cursor.execute(
        "UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?",
        (stake, joiner_id, stake),
    )
    if cursor.rowcount == 0:
        conn.rollback()
        return "no_money", {"stake": stake}

    my_score = race_score(speed_of(my_car))
    c_score = race_score(speed_of(c_car))
    if my_score == c_score:
        joiner_wins = random.random() < 0.5
    else:
        joiner_wins = my_score > c_score

    pot = stake * 2
    payout = pot - int(pot * RACE_FEE)
    winner_id = joiner_id if joiner_wins else creator_id
    cursor.execute(
        "UPDATE users SET balance = balance + ? WHERE user_id = ?",
        (payout, winner_id),
    )
    conn.commit()
    return "ok", {
        "stake": stake,
        "payout": payout,
        "creator_id": creator_id,
        "winner_id": winner_id,
        "my_car": my_car,
        "c_car": c_car,
        "my_score": my_score,
        "c_score": c_score,
    }


def bot_race_db(user_id: int, car_id: int, tier: str, stake: int):
    """Заезд против бота. Возвращает (статус, данные)."""
    if tier not in BOT_TIERS or not isinstance(stake, int) or stake <= 0:
        return "bad", {}
    car = eligible_race_car(user_id, car_id)
    if not car:
        return "no_car", {}
    speed = speed_of(car)
    bot_speed = BOT_TIERS[tier][1]
    p, mult, allowed = bot_offer(speed, bot_speed)
    if not allowed:
        return "bad", {}

    cursor.execute(
        "UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?",
        (stake, user_id, stake),
    )
    if cursor.rowcount == 0:
        conn.rollback()
        return "no_money", {}

    my_score = race_score(speed)
    bot_score = race_score(bot_speed)
    win = my_score > bot_score
    payout = int(stake * mult) if win else 0
    if payout:
        cursor.execute(
            "UPDATE users SET balance = balance + ? WHERE user_id = ?",
            (payout, user_id),
        )
    conn.commit()
    return "ok", {
        "car": car,
        "my_score": my_score,
        "bot_score": bot_score,
        "win": win,
        "payout": payout,
        "mult": mult,
        "stake": stake,
        "tier": tier,
    }


class Registration(StatesGroup):
    waiting_for_nickname = State()
    waiting_for_password = State()


class DepositStates(StatesGroup):
    waiting_for_amount = State()


class BankStates(StatesGroup):
    waiting_for_deposit = State()
    waiting_for_loan = State()


class MiniGameStates(StatesGroup):
    waiting_stake = State()
    blackjack = State()
    durak = State()


class TransferStates(StatesGroup):
    waiting_for_recipient_and_amount = State()


class AdminStates(StatesGroup):
    waiting_for_give_money = State()
    waiting_for_action = State()


class CarStates(StatesGroup):
    waiting_for_price = State()


def main_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="👤 Инфо о себе", callback_data="me")
    builder.button(text="🔨 Заработать деньги", callback_data="work")
    builder.button(text="🎉 Развлечения", callback_data="fun")
    builder.button(text="💰 Посмотреть баланс", callback_data="balance")
    builder.button(text="💸 Перевести деньги", callback_data="transfer_start") 
    builder.button(text="🏢 Бизнес", callback_data="business")
    builder.button(text="🏠 Дома", callback_data="homes")
    builder.button(text="🏬 Салоны", callback_data="salons")
    builder.adjust(2)
    return builder.as_markup()


def work_menu(level: int = 1):
    builder = InlineKeyboardBuilder()
    for key, job in JOBS.items():
        if level >= job["level"]:
            text = f"{job['emoji']} {job['name']} (+{fmt(job['reward'])}$, {job['cooldown']}с)"
        else:
            text = f"🔒 {job['name']} — ур. {job['level']}"
        builder.button(text=text, callback_data=f"work_{key}")
    builder.button(text="🔙 Назад", callback_data="back_to_main")
    builder.adjust(1)
    return builder.as_markup()


def deposit_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="Депнуть 10$", callback_data="deposit_10")
    builder.button(text="Депнуть 50$", callback_data="deposit_50")
    builder.button(text="Депнуть 100$", callback_data="deposit_100")
    builder.button(text="Депнуть 500$", callback_data="deposit_500")
    builder.button(text="Депнуть 1000$", callback_data="deposit_1000")
    builder.button(text="Депнуть весь баланс", callback_data="deposit_all")
    builder.button(text="Ввести свою сумму", callback_data="deposit_custom")
    builder.button(text="🔙 Назад", callback_data="fun")
    builder.adjust(2)
    return builder.as_markup()


def business_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="📈 Купить бизнес", callback_data="buy_business")
    builder.button(text="💼 Продать бизнес", callback_data="sell_business")
    builder.button(text="💵 Собрать доход", callback_data="get_money_from_business")
    builder.button(text="📊 Статистика бизнеса", callback_data="business_stats")
    builder.button(text="🏦 Банк и кредиты", callback_data="bank")
    builder.button(text="🔙 Назад", callback_data="back_to_main")
    builder.adjust(1)
    return builder.as_markup()


def buy_business_menu(owned: dict, user_id: int):
    builder = InlineKeyboardBuilder()
    current_casino_owner = casino_owner_id()
    for key, biz in BUSINESSES.items():
        if biz.get("access") == "admin" and user_id not in ADMIN_IDS:
            continue
        if key == "casino" and current_casino_owner is not None and current_casino_owner != user_id:
            builder.button(text="🔒 Казино уже куплено другим игроком", callback_data="noop")
            continue
        current_techcenter_owner = techcenter_owner_id() if key == "techcenter" else None
        if key == "techcenter" and current_techcenter_owner is not None and current_techcenter_owner != user_id:
            builder.button(text="🔒 Техцентр уже куплен другим игроком", callback_data="noop")
            continue
        permitted = can_access_business(user_id, key)
        mark = "✅ " if key in owned else ("🔒 " if not permitted else "")
        builder.button(text=f"{mark}{biz['emoji']} {biz['name']} ({fmt(biz['price'])}$)", callback_data=f"bizbuy_{key}")
    builder.button(text="🔙 Назад", callback_data="business")
    builder.adjust(1)
    return builder.as_markup()

def sell_business_menu(owned: dict):
    builder = InlineKeyboardBuilder()
    for key in owned:
        biz = BUSINESSES[key]
        builder.button(
            text=f"{biz['emoji']} {biz['name']} (+{sell_price(key)}$)",
            callback_data=f"bizsell_{key}",
        )
    builder.button(text="🔙 Назад", callback_data="business")
    builder.adjust(1)
    return builder.as_markup()


def admin_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="📊 Список игроков", callback_data="admin_users")
    builder.button(text="💸 Выдать деньги", callback_data="admin_give_money")
    builder.button(text="⭐ Выдать опыт", callback_data="admin_give_xp")
    builder.button(text="🚪 Исключить игрока", callback_data="admin_kick")
    builder.button(text="⛔ Заблокировать игрока", callback_data="admin_ban")
    builder.button(text="✅ Снять блокировку", callback_data="admin_unban")
    builder.button(text="🏢 Выдать лицензию на бизнес", callback_data="admin_business_permit")
    builder.button(text="🔙 Выйти в меню игрока", callback_data="back_to_main")
    builder.adjust(1)
    return builder.as_markup()


@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    user = get_user(message.from_user.id)

    if user:
        await state.clear()
        _, nickname, _, balance, _ = user
        await message.answer(
            f"С возвращением, <b>{html.escape(nickname)}</b>!\n"
            f"💰 Твой баланс: <b>{balance}$</b>",
            reply_markup=main_menu(),
            parse_mode="HTML",
        )
    else:
        await message.answer(
            "Привет! Я игра, где ты можешь работать и депать всё, что заработал.\n\n"
            "Шаг 1/2: Напиши свой игровой ник:"
        )
        await state.set_state(Registration.waiting_for_nickname)


@dp.message(Registration.waiting_for_nickname)
async def process_nickname(message: Message, state: FSMContext):
    nickname = message.text.strip()

    if len(nickname) < 2 or len(nickname) > 20:
        await message.answer("Ник должен быть от 2 до 20 символов. Попробуй еще раз:")
        return

    await state.update_data(nickname=nickname)
    await message.answer("Шаг 2/2: Придумай и введи пароль для аккаунта (от 4 символов):")
    await state.set_state(Registration.waiting_for_password)


@dp.message(Registration.waiting_for_password)
async def process_password(message: Message, state: FSMContext):
    password = message.text.strip()

    if len(password) < 4:
        await message.answer("Пароль слишком короткий (минимум 4 символа). Попробуй еще раз:")
        return

    data = await state.get_data()
    nickname = data["nickname"]
    user_id = message.from_user.id

    create_user(user_id, nickname, password)
    await state.clear()

    try:
        await message.delete()
    except Exception:
        pass

    await message.answer(
        f"✅ Регистрация завершена!\n"
        f"👤 Твой ник: <b>{html.escape(nickname)}</b>\n"
        f"🔑 Пароль: <tg-spoiler>{html.escape(password)}</tg-spoiler>\n"
        f"💰 Баланс: <b>0$</b>",
        reply_markup=main_menu(),
        parse_mode="HTML",
    )


@dp.callback_query(F.data == "work")
async def work_callback(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала пройди регистрацию через /start", show_alert=True)
        return

    level = level_from_xp(get_xp(callback.from_user.id))
    await callback.message.edit_text(
        f"🔨 <b>Работа</b>\n"
        f"{xp_line(callback.from_user.id)}\n"
        f"💰 Баланс: <b>{fmt(user[3])}$</b>\n\n"
        f"Выбери смену. Чем выше уровень, тем лучше работы. "
        f"Откат между сменами зависит от работы.",
        reply_markup=work_menu(level),
        parse_mode="HTML",
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("work_"))
async def process_work(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала пройди регистрацию через /start", show_alert=True)
        return

    key = callback.data.removeprefix("work_")
    job = JOBS.get(key)
    if not job:
        await callback.answer("❌ Неизвестная работа.", show_alert=True)
        return

    uid = callback.from_user.id
    _, _, _, balance, ready_at = user
    old_level = level_from_xp(get_xp(uid))
    if old_level < job["level"]:
        await callback.answer(
            f"🔒 Нужен {job['level']} уровень, у тебя {old_level}.", show_alert=True
        )
        return

    now = time.time()
    if now < ready_at:
        wait = math.ceil(ready_at - now)
        await callback.answer(f"⏳ Ты устал! Отдохни еще {wait} сек.", show_alert=True)
        return

    reward = job["reward"]
    update_balance(uid, reward)
    update_work_time(uid, now + job["cooldown"])  # время, когда снова можно работать
    add_xp(uid, job["xp"])
    new_balance = balance + reward
    new_level = level_from_xp(get_xp(uid))

    text = (
        f"🔨 Ты отработал смену: <b>{job['emoji']} {job['name']}</b>\n"
        f"💵 Заработано: <b>+{fmt(reward)}$</b>   ⭐ Опыт: <b>+{job['xp']} XP</b>\n"
        f"💰 Текущий баланс: <b>{fmt(new_balance)}$</b>\n"
        f"{xp_line(uid)}"
    )
    if new_level > old_level:
        unlocked = [
            j["emoji"] + " " + j["name"]
            for j in JOBS.values()
            if old_level < j["level"] <= new_level
        ]
        text += f"\n\n🎉 <b>Новый уровень: {new_level}!</b>"
        if unlocked:
            text += "\n🔓 Открыты работы: " + ", ".join(unlocked)

    await callback.message.edit_text(
        text,
        reply_markup=work_menu(new_level),
        parse_mode="HTML",
    )
    await callback.answer()


@dp.callback_query(F.data == "deposit")
async def deposit_callback(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    balance = user[3] if user else 0
    await callback.message.edit_text(
        f"🎰 Выбери сумму для депа (шанс победы 45%, выигрыш x2):\n"
        f"💰 Твой баланс: <b>{balance}$</b>",
        reply_markup=deposit_menu(),
        parse_mode="HTML",
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("deposit_"))
async def process_deposit(callback: CallbackQuery, state: FSMContext):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала пройди регистрацию через /start", show_alert=True)
        return

    option = callback.data.removeprefix("deposit_")
    if option == "custom":
        await state.set_state(DepositStates.waiting_for_amount)
        await callback.message.answer("Введи сумму ставки целым числом (например, 250):")
        await callback.answer()
        return

    bet = user[3] if option == "all" else int(option)
    await resolve_deposit(callback, bet, user[3])


@dp.message(DepositStates.waiting_for_amount)
async def process_custom_deposit(message: Message, state: FSMContext):
    raw_amount = (message.text or "").strip()
    if not raw_amount.isdigit() or int(raw_amount) <= 0:
        await message.answer("Введи положительную сумму целым числом. Например: 250")
        return

    user = get_user(message.from_user.id)
    if not user:
        await state.clear()
        await message.answer("Сначала пройди регистрацию через /start")
        return

    await state.clear()
    bet = int(raw_amount)
    if bet > user[3]:
        await message.answer(f"❌ Недостаточно средств. Твой баланс: {fmt(user[3])}$")
        return

    if not charge_game_stake(message.from_user.id, bet):
        await message.answer("Недостаточно денег для ставки.")
        return
    current = get_user(message.from_user.id)
    text = play_deposit(message.from_user.id, bet, current[3])
    await message.answer(text, reply_markup=deposit_menu(), parse_mode="HTML")


def play_deposit(user_id: int, bet: int, balance: int) -> str:
    is_win = random.random() < 0.45
    if is_win:
        update_balance(user_id, bet * 2)
        return (
            f"🎉 <b>ПОБЕДА!</b> Ставка {fmt(bet)}$ сыграла (x2)!\n"
            f"📈 Выплата: <b>{fmt(bet * 2)}$</b>\n"
            f"💰 Новый баланс: <b>{fmt(balance + bet * 2)}$</b>"
        )
    return f"💥 <b>ПРОИГРЫШ!</b> Ставка {fmt(bet)}$ проиграла.\n💰 Баланс после ставки: <b>{fmt(balance)}$</b>"

async def resolve_deposit(callback: CallbackQuery, bet: int, balance: int):
    if bet <= 0:
        await callback.answer("На балансе нет денег для ставки.", show_alert=True)
        return
    if not charge_game_stake(callback.from_user.id, bet):
        user = get_user(callback.from_user.id)
        await callback.answer(f"❌ Недостаточно средств! Баланс: {fmt(user[3] if user else 0)}$", show_alert=True)
        return
    current = get_user(callback.from_user.id)
    text = play_deposit(callback.from_user.id, bet, current[3])
    await callback.message.edit_text(text, reply_markup=deposit_menu(), parse_mode="HTML")
    await callback.answer()

# ---------- БАНК И ЧЁРНЫЙ РЫНОК ----------
BANK_PRICE = 1_000_000
BANK_START_VAULT = 500_000
BANK_MAX_OWNERS = 3
BANK_WORK_REWARD = 5_000
BANK_WORK_COOLDOWN = 3600
BANK_LOAN_AMOUNT = 100_000
BANK_LOAN_REPAY = 125_000
BANK_SECURITY = {
    1: {"name": "Дешёвая охрана", "price": 100_000, "protection": 10},
    2: {"name": "Обычная охрана", "price": 500_000, "protection": 20},
    3: {"name": "Элитная охрана", "price": 2_000_000, "protection": 35},
}

BLACK_MARKET_ITEMS = {
    "pistol": {"name": "Игровой пистолет", "emoji": "🔫", "price": 100_000, "chance": 5},
    "rifle": {"name": "Игровой автомат", "emoji": "🪖", "price": 500_000, "chance": 15},
    "armor": {"name": "Броня", "emoji": "🦺", "price": 300_000, "chance": 10},
    "kit": {"name": "Полный комплект", "emoji": "🎒", "price": 1_000_000, "chance": 25},
}


def close_empty_bank(owner_id: int) -> bool:
    cursor.execute("SELECT vault FROM banks WHERE owner_id = ?", (owner_id,))
    row = cursor.fetchone()
    if not row or row[0] > 0:
        return False
    cursor.execute("DELETE FROM banks WHERE owner_id = ?", (owner_id,))
    cursor.execute("DELETE FROM bank_workers WHERE owner_id = ?", (owner_id,))
    conn.commit()
    return True


async def notify_bank_closed(bot: Bot, owner_id: int, reason: str):
    owner = get_user(owner_id)
    if not owner:
        return
    try:
        await bot.send_message(
            owner_id,
            f"🏦 <b>Банк обанкротился</b>\nРезерв опустел, поэтому ты потерял владение банком. {html.escape(reason)}",
            parse_mode="HTML",
        )
    except Exception:
        pass


def bank_menu(user_id: int):
    builder = InlineKeyboardBuilder()
    cursor.execute("SELECT owner_id, vault FROM banks ORDER BY created")
    banks = cursor.fetchall()
    cursor.execute("SELECT vault, security FROM banks WHERE owner_id = ?", (user_id,))
    own_bank = cursor.fetchone()
    if not own_bank and len(banks) < BANK_MAX_OWNERS:
        builder.button(text=f"🏦 Купить банк ({fmt(BANK_PRICE)}$)", callback_data="bank_buy")
    if own_bank:
        builder.button(text="➕ Пополнить резерв", callback_data="bank_deposit")
        builder.button(text="🛡 Охрана банка", callback_data="bank_security")
    cursor.execute("SELECT 1 FROM bank_workers WHERE user_id = ?", (user_id,))
    if cursor.fetchone():
        builder.button(text="👷 Отработать смену", callback_data="bank_work")
    cursor.execute("SELECT principal FROM bank_loans WHERE user_id = ?", (user_id,))
    loan = cursor.fetchone()
    if loan:
        builder.button(text=f"💳 Погасить кредит ({fmt(int(loan[0] * 1.25))}$)", callback_data="bank_repay")
        builder.button(text=f"✅ Закрыть досрочно ({fmt(loan[0])}$)", callback_data="bank_repay_early")
    for owner_id, vault in banks:
        if owner_id != user_id:
            owner = get_user(owner_id)
            owner_name = html.escape(owner[1]) if owner else str(owner_id)
            builder.button(text=f"🏦 Банк {owner_name} • кредит", callback_data=f"bank_loan_{owner_id}")
            builder.button(text=f"👷 Устроиться в банк {owner_name}", callback_data=f"bank_job_{owner_id}")
    builder.button(text="🔙 Назад", callback_data="business")
    builder.adjust(1)
    return builder.as_markup(), banks

@dp.callback_query(F.data == "bank")
async def bank_home(callback: CallbackQuery):
    keyboard, banks = bank_menu(callback.from_user.id)
    lines = ["🏦 <b>Банки игроков</b>", f"Владельцев: {len(banks)}/{BANK_MAX_OWNERS}"]
    cursor.execute("SELECT vault, security FROM banks WHERE owner_id = ?", (callback.from_user.id,))
    own_bank = cursor.fetchone()
    if own_bank:
        security_name = BANK_SECURITY[own_bank[1]]["name"] if own_bank[1] else "Нет"
        lines.append(f"Твой резерв: {fmt(own_bank[0])}$ • охрана: {security_name}")
    for owner_id, vault in banks:
        owner = get_user(owner_id)
        name = html.escape(owner[1]) if owner else str(owner_id)
        lines.append(f"• {name}: резерв {fmt(vault)}$")
    cursor.execute("SELECT principal FROM bank_loans WHERE user_id = ?", (callback.from_user.id,))
    loan = cursor.fetchone()
    if loan:
        lines.append(f"Твой кредит: {fmt(loan[0])}$; обычное погашение {fmt(int(loan[0] * 1.25))}$, досрочное {fmt(loan[0])}$.")
    await callback.message.edit_text("\n".join(lines), reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@dp.callback_query(F.data == "bank_deposit")
async def bank_deposit_start(callback: CallbackQuery, state: FSMContext):
    cursor.execute("SELECT 1 FROM banks WHERE owner_id = ?", (callback.from_user.id,))
    if not cursor.fetchone():
        await callback.answer("Пополнить можно только свой банк.", show_alert=True)
        return
    await state.set_state(BankStates.waiting_for_deposit)
    await callback.message.answer("Введи сумму для перевода с личного баланса в резерв банка:")
    await callback.answer()


@dp.message(BankStates.waiting_for_deposit)
async def bank_deposit_process(message: Message, state: FSMContext):
    raw_amount = (message.text or "").strip()
    if not raw_amount.isdigit() or int(raw_amount) <= 0:
        await message.answer("Введи положительную сумму целым числом.")
        return
    amount = int(raw_amount)
    uid = message.from_user.id
    conn.execute("BEGIN IMMEDIATE")
    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?", (amount, uid, amount))
    if cursor.rowcount != 1:
        conn.rollback()
        user = get_user(uid)
        balance = user[3] if user else 0
        await state.clear()
        await message.answer(f"На личном балансе недостаточно денег. Баланс: {fmt(balance)}$", reply_markup=bank_menu(uid)[0])
        return
    cursor.execute("UPDATE banks SET vault = vault + ? WHERE owner_id = ?", (amount, uid))
    if cursor.rowcount != 1:
        conn.rollback()
        await state.clear()
        await message.answer("Банк уже закрыт, перевод отменён.", reply_markup=bank_menu(uid)[0])
        return
    conn.commit()
    await state.clear()
    cursor.execute("SELECT vault FROM banks WHERE owner_id = ?", (uid,))
    vault = cursor.fetchone()[0]
    await message.answer(f"✅ В резерв банка переведено {fmt(amount)}$. Новый резерв: {fmt(vault)}$.", reply_markup=bank_menu(uid)[0])


@dp.callback_query(F.data == "bank_security")
async def bank_security_menu(callback: CallbackQuery):
    cursor.execute("SELECT security FROM banks WHERE owner_id = ?", (callback.from_user.id,))
    row = cursor.fetchone()
    if not row:
        await callback.answer("Охрану можно поставить только в своём банке.", show_alert=True)
        return
    current = row[0]
    builder = InlineKeyboardBuilder()
    current_name = BANK_SECURITY[current]["name"] if current else "нет"
    if current < max(BANK_SECURITY):
        next_level = current + 1
        option = BANK_SECURITY[next_level]
        builder.button(text=f"🛡 {option['name']} — {fmt(option['price'])}$", callback_data=f"bank_security_{next_level}")
    builder.button(text="🔙 В банк", callback_data="bank")
    builder.adjust(1)
    protection = BANK_SECURITY[current]["protection"] if current else 0
    await callback.message.edit_text(
        f"🛡 <b>Охрана банка</b>\nСейчас: {current_name}.\nОна снижает шанс успешного ограбления на {protection} процентных пунктов.",
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("bank_security_"))
async def bank_security_buy(callback: CallbackQuery):
    raw_level = callback.data.removeprefix("bank_security_")
    if not raw_level.isdigit() or int(raw_level) not in BANK_SECURITY:
        await callback.answer("Уровень охраны недоступен.", show_alert=True)
        return
    uid, level = callback.from_user.id, int(raw_level)
    option = BANK_SECURITY[level]
    conn.execute("BEGIN IMMEDIATE")
    cursor.execute("SELECT security FROM banks WHERE owner_id = ?", (uid,))
    bank = cursor.fetchone()
    if not bank or level != bank[0] + 1:
        conn.rollback()
        await callback.answer("Сначала поставь предыдущий уровень охраны.", show_alert=True)
        return
    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?", (option["price"], uid, option["price"]))
    if cursor.rowcount != 1:
        conn.rollback()
        await callback.answer(f"Для охраны нужно {fmt(option['price'])}$ личных средств.", show_alert=True)
        return
    cursor.execute("UPDATE banks SET security = ? WHERE owner_id = ?", (level, uid))
    conn.commit()
    await callback.answer(f"Установлена: {option['name']}.", show_alert=True)
    await callback.message.edit_text(
        f"🛡 Установлена охрана: <b>{option['name']}</b>.\nОна снижает шанс ограбления на {option['protection']} процентных пунктов.",
        reply_markup=bank_menu(uid)[0],
        parse_mode="HTML",
    )

@dp.callback_query(F.data == "bank_buy")
async def bank_buy(callback: CallbackQuery):
    uid = callback.from_user.id
    user = get_user(uid)
    cursor.execute("SELECT COUNT(*) FROM banks")
    count = cursor.fetchone()[0]
    cursor.execute("SELECT 1 FROM banks WHERE owner_id = ?", (uid,))
    if cursor.fetchone():
        await callback.answer("У тебя уже есть банк.", show_alert=True)
        return
    if count >= BANK_MAX_OWNERS:
        await callback.answer("Уже куплено максимальное число банков.", show_alert=True)
        return
    if not user or user[3] < BANK_PRICE:
        await callback.answer(f"Для покупки нужно {fmt(BANK_PRICE)}$.", show_alert=True)
        return
    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?", (BANK_PRICE, uid, BANK_PRICE))
    if cursor.rowcount:
        cursor.execute("INSERT INTO banks(owner_id, vault, created) VALUES (?, ?, ?)", (uid, BANK_START_VAULT, time.time()))
        conn.commit()
        await callback.answer("Банк куплен!")
    else:
        conn.rollback()
        await callback.answer("Недостаточно средств.", show_alert=True)
    keyboard, _ = bank_menu(uid)
    await callback.message.edit_text("🏦 Банк: управление и вакансии", reply_markup=keyboard)


@dp.callback_query(F.data.startswith("bank_job_"))
async def bank_job(callback: CallbackQuery):
    owner_id = int(callback.data.removeprefix("bank_job_"))
    uid = callback.from_user.id
    if owner_id == uid:
        await callback.answer("Это твой банк.", show_alert=True)
        return
    cursor.execute("SELECT 1 FROM banks WHERE owner_id = ?", (owner_id,))
    if not cursor.fetchone():
        await callback.answer("Банк больше не работает.", show_alert=True)
        return
    cursor.execute("INSERT INTO bank_workers(user_id, owner_id) VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET owner_id=excluded.owner_id", (uid, owner_id))
    conn.commit()
    await callback.answer("Ты устроился в банк. Смена оплачивается раз в час.")


@dp.callback_query(F.data == "bank_work")
async def bank_work(callback: CallbackQuery):
    uid = callback.from_user.id
    cursor.execute("SELECT owner_id, last_shift FROM bank_workers WHERE user_id = ?", (uid,))
    row = cursor.fetchone()
    if not row:
        await callback.answer("Сначала устройся на работу в чужом банке.", show_alert=True)
        return
    now = time.time()
    if now - row[1] < BANK_WORK_COOLDOWN:
        await callback.answer(f"Смена будет доступна через {math.ceil(BANK_WORK_COOLDOWN - (now-row[1]))} сек.", show_alert=True)
        return
    cursor.execute("UPDATE banks SET vault = vault - ? WHERE owner_id = ? AND vault >= ?", (BANK_WORK_REWARD, row[0], BANK_WORK_REWARD))
    if not cursor.rowcount:
        await callback.answer("В резерве банка не хватает денег на зарплату.", show_alert=True)
        return
    cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (BANK_WORK_REWARD, uid))
    cursor.execute("UPDATE bank_workers SET last_shift = ? WHERE user_id = ?", (now, uid))
    conn.commit()
    closed = close_empty_bank(row[0])
    if closed:
        await notify_bank_closed(callback.bot, row[0], "Резерв ушёл на последнюю зарплату.")
    await callback.answer(f"Смена завершена: +{fmt(BANK_WORK_REWARD)}$", show_alert=True)

@dp.callback_query(F.data.startswith("bank_loan_"))
async def bank_loan(callback: CallbackQuery, state: FSMContext):
    owner_id = int(callback.data.removeprefix("bank_loan_"))
    if owner_id == callback.from_user.id:
        await callback.answer("Нельзя брать кредит в своём банке.", show_alert=True)
        return
    cursor.execute("SELECT vault FROM banks WHERE owner_id = ?", (owner_id,))
    bank = cursor.fetchone()
    if not bank:
        await callback.answer("Банк больше не работает.", show_alert=True)
        return
    cursor.execute("SELECT 1 FROM bank_loans WHERE user_id = ?", (callback.from_user.id,))
    if cursor.fetchone():
        await callback.answer("Сначала погаси текущий кредит.", show_alert=True)
        return
    await state.set_state(BankStates.waiting_for_loan)
    await state.update_data(loan_owner_id=owner_id)
    await callback.message.answer(f"Введи сумму кредита от 1 до {fmt(bank[0])}$ (не больше резерва банка). Обычное погашение — сумма кредита + 25%; досрочное — только сумма кредита.")
    await callback.answer()


@dp.message(BankStates.waiting_for_loan)
async def bank_loan_amount_process(message: Message, state: FSMContext):
    raw_amount = (message.text or "").strip()
    if not raw_amount.isdigit() or int(raw_amount) <= 0:
        await message.answer("Введи положительную сумму целым числом.")
        return
    amount = int(raw_amount)
    uid = message.from_user.id
    data = await state.get_data()
    owner_id = data.get("loan_owner_id")
    if not owner_id:
        await state.clear()
        await message.answer("Заявка на кредит устарела. Открой раздел банка ещё раз.")
        return
    conn.execute("BEGIN IMMEDIATE")
    cursor.execute("SELECT vault FROM banks WHERE owner_id = ?", (owner_id,))
    bank = cursor.fetchone()
    cursor.execute("SELECT 1 FROM bank_loans WHERE user_id = ?", (uid,))
    has_loan = cursor.fetchone() is not None
    if not bank or has_loan or amount > bank[0]:
        conn.rollback()
        if has_loan:
            await state.clear()
            await message.answer("У тебя уже есть активный кредит.", reply_markup=bank_menu(uid)[0])
        elif not bank:
            await state.clear()
            await message.answer("Банк уже закрылся.", reply_markup=bank_menu(uid)[0])
        else:
            await message.answer(f"Сумма выше резерва. Максимум сейчас {fmt(bank[0])}$.")
        return
    cursor.execute("UPDATE banks SET vault = vault - ? WHERE owner_id = ? AND vault >= ?", (amount, owner_id, amount))
    if cursor.rowcount != 1:
        conn.rollback()
        await message.answer("Резерв изменился. Введи сумму не больше текущего резерва.")
        return
    cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, uid))
    cursor.execute("INSERT INTO bank_loans(user_id, owner_id, principal, created) VALUES (?, ?, ?, ?)", (uid, owner_id, amount, time.time()))
    conn.commit()
    closed = close_empty_bank(owner_id)
    if closed:
        await notify_bank_closed(message.bot, owner_id, "Банк закрылся после выдачи последнего кредита.")
    await state.clear()
    await message.answer(f"✅ Выдан кредит {fmt(amount)}$. Обычное погашение: {fmt(int(amount * 1.25))}$; досрочное: {fmt(amount)}$.", reply_markup=bank_menu(uid)[0])

@dp.callback_query(F.data == "transfer_start")
async def transfer_start(callback: CallbackQuery, state: FSMContext):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала зарегистрируйся через /start.", show_alert=True)
        return
    await state.set_state(TransferStates.waiting_for_recipient_and_amount)
    await callback.message.answer(
        "Введи ID или игровой ник получателя и сумму через пробел.\n"
        "Пример: 123456789 500 или Player 500"
    )
    await callback.answer()


@dp.message(TransferStates.waiting_for_recipient_and_amount)
async def transfer_process(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    match = re.fullmatch(r"(.+?)\s+(\d+)", text)
    if not match:
        await message.answer("Формат: ID или игровой ник, затем сумма. Например: Player 500")
        return

    recipient_ref, amount_text = match.groups()
    amount = int(amount_text)
    if amount <= 0:
        await message.answer("Сумма перевода должна быть больше нуля.")
        return

    if recipient_ref.isdigit():
        recipient = get_user(int(recipient_ref))
    else:
        cursor.execute("SELECT user_id, nickname, password, balance, last_work FROM users WHERE nickname = ? COLLATE NOCASE", (recipient_ref,))
        recipient = cursor.fetchone()
    if not recipient:
        await message.answer("Игрок с таким ID или ником не найден.")
        return

    sender_id = message.from_user.id
    recipient_id = recipient[0]
    if recipient_id == sender_id:
        await message.answer("Нельзя переводить деньги самому себе.")
        return

    conn.execute("BEGIN IMMEDIATE")
    cursor.execute(
        "UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?",
        (amount, sender_id, amount),
    )
    if cursor.rowcount != 1:
        conn.rollback()
        user = get_user(sender_id)
        balance = user[3] if user else 0
        await state.clear()
        await message.answer(f"Недостаточно денег для перевода. Баланс: {fmt(balance)}$", reply_markup=main_menu())
        return
    cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, recipient_id))
    if cursor.rowcount != 1:
        conn.rollback()
        await state.clear()
        await message.answer("Не удалось выполнить перевод: получатель недоступен.", reply_markup=main_menu())
        return
    conn.commit()

    sender = get_user(sender_id)
    await state.clear()
    await message.answer(
        f"✅ Переведено <b>{fmt(amount)}$</b> игроку <b>{html.escape(recipient[1])}</b>.\n"
        f"Твой баланс: <b>{fmt(sender[3])}$</b>",
        reply_markup=main_menu(),
        parse_mode="HTML",
    )
    try:
        await message.bot.send_message(
            recipient_id,
            f"💸 Игрок <b>{html.escape(sender[1] if sender else 'Игрок')}</b> перевёл тебе <b>{fmt(amount)}$</b>.",
            parse_mode="HTML",
        )
    except Exception:
        pass

@dp.callback_query(F.data == "bank_repay")
async def bank_repay(callback: CallbackQuery):
    await repay_bank_loan(callback, early=False)


@dp.callback_query(F.data == "bank_repay_early")
async def bank_repay_early(callback: CallbackQuery):
    await repay_bank_loan(callback, early=True)


async def repay_bank_loan(callback: CallbackQuery, early: bool):
    uid = callback.from_user.id
    cursor.execute("SELECT owner_id, principal FROM bank_loans WHERE user_id = ?", (uid,))
    loan = cursor.fetchone()
    user = get_user(uid)
    if not loan:
        await callback.answer("У тебя нет активного кредита.", show_alert=True)
        return
    amount = loan[1] if early else int(loan[1] * 1.25)
    if not user or user[3] < amount:
        await callback.answer(f"Для погашения нужно {fmt(amount)}$.", show_alert=True)
        return
    conn.execute("BEGIN IMMEDIATE")
    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?", (amount, uid, amount))
    if cursor.rowcount != 1:
        conn.rollback()
        await callback.answer("Недостаточно средств.", show_alert=True)
        return
    cursor.execute("UPDATE banks SET vault = vault + ? WHERE owner_id = ?", (amount, loan[0]))
    if cursor.rowcount != 1:
        cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, loan[0]))
    cursor.execute("DELETE FROM bank_loans WHERE user_id = ?", (uid,))
    conn.commit()
    await callback.answer("Кредит закрыт досрочно без процентов." if early else "Кредит погашен с процентами.", show_alert=True)

@dp.callback_query(F.data == "blackmarket")
async def black_market(callback: CallbackQuery):
    builder = InlineKeyboardBuilder()
    for key, item in BLACK_MARKET_ITEMS.items():
        builder.button(text=f"{item['emoji']} {item['name']} — {fmt(item['price'])}$ (+{item['chance']}%)", callback_data=f"bm_buy_{key}")
    builder.button(text="🏦 Попытаться ограбить банк", callback_data="bank_rob")
    builder.button(text="🔙 Назад", callback_data="fun")
    builder.adjust(1)
    cursor.execute("SELECT item_key, amount FROM player_items WHERE user_id = ?", (callback.from_user.id,))
    owned = {key: amount for key, amount in cursor.fetchall()}
    chance = min(50, sum(BLACK_MARKET_ITEMS[k]['chance'] * n for k, n in owned.items() if k in BLACK_MARKET_ITEMS))
    inventory = ", ".join(f"{BLACK_MARKET_ITEMS[k]['name']} ×{n}" for k, n in owned.items() if k in BLACK_MARKET_ITEMS) or "пусто"
    await callback.message.edit_text(f"🌑 <b>Чёрный рынок</b>\nЭкипировка повышает шанс успеха ограбления, максимум 50%.\nТвой шанс: <b>{chance}%</b>\nИнвентарь: {html.escape(inventory)}", reply_markup=builder.as_markup(), parse_mode="HTML")
    await callback.answer()


@dp.callback_query(F.data.startswith("bm_buy_"))
async def black_market_buy(callback: CallbackQuery):
    uid = callback.from_user.id
    key = callback.data.removeprefix("bm_buy_")
    item = BLACK_MARKET_ITEMS.get(key)
    user = get_user(uid)
    if not item or not user or user[3] < item["price"]:
        await callback.answer("Не хватает денег или товар недоступен.", show_alert=True)
        return
    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?", (item["price"], uid, item["price"]))
    if cursor.rowcount:
        cursor.execute("INSERT INTO player_items(user_id, item_key, amount) VALUES (?, ?, 1) ON CONFLICT(user_id, item_key) DO UPDATE SET amount=amount+1", (uid, key))
        conn.commit()
        await callback.answer(f"Куплено: {item['name']}")
    else:
        conn.rollback()
        await callback.answer("Недостаточно денег.", show_alert=True)


@dp.callback_query(F.data == "bank_rob")
async def bank_rob(callback: CallbackQuery):
    uid = callback.from_user.id
    cursor.execute("SELECT owner_id, vault, security FROM banks WHERE owner_id != ? ORDER BY RANDOM() LIMIT 1", (uid,))
    target = cursor.fetchone()
    if not target:
        await callback.answer("Нет доступных банков для ограбления.", show_alert=True)
        return
    cursor.execute("SELECT item_key, amount FROM player_items WHERE user_id = ?", (uid,))
    gear_chance = min(50, sum(BLACK_MARKET_ITEMS[k]["chance"] * n for k, n in cursor.fetchall() if k in BLACK_MARKET_ITEMS))
    if gear_chance <= 0:
        await callback.answer("Без экипировки шанс ограбления равен 0%. Купи предметы на рынке.", show_alert=True)
        return

    owner_id, vault, security_level = target
    protection = BANK_SECURITY[security_level]["protection"] if security_level else 0
    chance = max(0, gear_chance - protection)
    if chance <= 0:
        await callback.answer("Охрана банка отбила ограбление: шанс успеха 0%.", show_alert=True)
        return

    if random.randint(1, 100) <= chance:
        stolen = vault // 2
        if stolen <= 0:
            await callback.answer("В хранилище банка пока нет денег.", show_alert=True)
            return
        cursor.execute("UPDATE banks SET vault = vault - ? WHERE owner_id = ? AND vault >= ?", (stolen, owner_id, stolen))
        if cursor.rowcount != 1:
            conn.rollback()
            await callback.answer("Не удалось ограбить банк. Попробуй позже.", show_alert=True)
            return
        cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (stolen, uid))
        cursor.execute("UPDATE users SET balance = MAX(0, balance - ?) WHERE user_id = ?", (stolen, owner_id))
        owner_notice = f"🚨 <b>Твой банк ограбили!</b>\nУкрадена половина резерва: <b>{fmt(stolen)}$</b>. Эти деньги перечислены грабителю. Из личного баланса списано до {fmt(stolen)}$; охрана снизила шанс ограбления на {protection}%."
        result = f"Успех! Украденные 50% резерва ({fmt(stolen)}$) зачислены тебе."
    else:
        owner_notice = "🚨 <b>На твой банк напали!</b>\nОграбление не удалось. Банк и твой личный баланс не пострадали."
        result = "Ограбление не удалось. Деньги владельца и банка не списаны."

    conn.commit()
    closed = close_empty_bank(owner_id)
    await callback.answer(result, show_alert=True)
    try:
        await callback.bot.send_message(owner_id, owner_notice, parse_mode="HTML")
    except Exception:
        pass
    if closed:
        await notify_bank_closed(callback.bot, owner_id, "Последнее ограбление опустошило резерв.")

class BanMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        user = getattr(event, "from_user", None)
        if user and user.id not in ADMIN_IDS:
            cursor.execute("SELECT 1 FROM user_bans WHERE user_id = ?", (user.id,))
            if cursor.fetchone():
                if isinstance(event, CallbackQuery):
                    await event.answer("Доступ к игре заблокирован.", show_alert=True)
                elif isinstance(event, Message):
                    await event.answer("Доступ к игре заблокирован.")
                return None
        return await handler(event, data)


dp.message.middleware(BanMiddleware())
dp.callback_query.middleware(BanMiddleware())

# ---------- ДОМА ----------
def homes_menu(user_id: int):
    builder = InlineKeyboardBuilder()
    for key, home in HOUSES.items():
        cursor.execute("SELECT 1 FROM homes WHERE user_id = ? AND home_key = ?", (user_id, key))
        owned = cursor.fetchone() is not None
        builder.button(text=f"{'✅' if owned else '🏠'} {home['name']} • {fmt(home['price'])}$", callback_data=f"homebuy_{key}" if not owned else "noop")
    builder.button(text="🛡️ Мои дома и охрана", callback_data="my_homes")
    builder.button(text="🚨 Ограбить дом", callback_data="home_rob")
    builder.button(text="🔙 Назад", callback_data="back_to_main")
    builder.adjust(1)
    return builder.as_markup()


def my_homes_text(user_id: int):
    cursor.execute("SELECT home_key, guard_level FROM homes WHERE user_id = ? ORDER BY home_key", (user_id,))
    rows = cursor.fetchall()
    if not rows:
        return "У тебя пока нет домов.", None
    builder = InlineKeyboardBuilder()
    lines = []
    for key, guard_level in rows:
        home = HOUSES.get(key)
        guard = HOME_GUARDS.get(guard_level, HOME_GUARDS[0])
        if not home:
            continue
        lines.append(f"{home['emoji']} <b>{home['name']}</b> — охрана: {guard['emoji']} {guard['name']} (шанс ограбления до {15 - guard['protection']}%)")
        if guard_level < 3:
            next_level = guard_level + 1
            next_guard = HOME_GUARDS[next_level]
            builder.button(text=f"Усилить охрану: {home['name']} → {next_guard['name']} ({fmt(next_guard['price'])}$)", callback_data=f"homeguard_{key}_{next_level}")
    builder.button(text="🔙 К домам", callback_data="homes")
    builder.adjust(1)
    return "🏠 <b>Твои дома</b>\n" + "\n".join(lines), builder.as_markup()


@dp.callback_query(F.data == "homes")
async def homes_callback(callback: CallbackQuery):
    await callback.message.edit_text("🏠 <b>Недвижимость</b>\nВыбери дом для покупки. Владелец может поставить собаку, обычную или элитную охрану. Без охраны шанс ограбления — 15%, элитная охрана снижает его до 0%.", reply_markup=homes_menu(callback.from_user.id), parse_mode="HTML")
    await callback.answer()


@dp.callback_query(F.data == "my_homes")
async def my_homes_callback(callback: CallbackQuery):
    text, markup = my_homes_text(callback.from_user.id)
    await callback.message.edit_text(text, reply_markup=markup or homes_menu(callback.from_user.id), parse_mode="HTML")
    await callback.answer()


@dp.callback_query(F.data.startswith("homebuy_"))
async def home_buy_callback(callback: CallbackQuery):
    key = callback.data.removeprefix("homebuy_")
    home = HOUSES.get(key)
    user = get_user(callback.from_user.id)
    if not home or not user:
        await callback.answer("Дом недоступен.", show_alert=True)
        return
    conn.execute("BEGIN IMMEDIATE")
    cursor.execute("SELECT 1 FROM homes WHERE user_id = ? AND home_key = ?", (callback.from_user.id, key))
    if cursor.fetchone():
        conn.rollback()
        await callback.answer("Этот дом уже куплен.", show_alert=True)
        return
    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?", (home["price"], callback.from_user.id, home["price"]))
    if cursor.rowcount != 1:
        conn.rollback()
        await callback.answer(f"Не хватает денег. Дом стоит {fmt(home['price'])}$.", show_alert=True)
        return
    cursor.execute("INSERT INTO homes(user_id, home_key, guard_level) VALUES (?, ?, 0)", (callback.from_user.id, key))
    conn.commit()
    await callback.answer(f"Куплен дом: {home['name']}!")
    await callback.message.edit_text(f"🏠 Ты купил: <b>{home['name']}</b> за {fmt(home['price'])}$. Сейчас шанс ограбления — 15%. Можно поставить охрану в разделе «Мои дома и охрана».", reply_markup=homes_menu(callback.from_user.id), parse_mode="HTML")


@dp.callback_query(F.data.startswith("homeguard_"))
async def home_guard_callback(callback: CallbackQuery):
    payload = callback.data.removeprefix("homeguard_")
    try:
        key, level_text = payload.rsplit("_", 1)
    except ValueError:
        await callback.answer("Охрана недоступна.", show_alert=True)
        return
    if level_text not in {"1", "2", "3"}:
        await callback.answer("Охрана недоступна.", show_alert=True)
        return
    level = int(level_text)
    guard = HOME_GUARDS[level]
    conn.execute("BEGIN IMMEDIATE")
    cursor.execute("SELECT guard_level FROM homes WHERE user_id = ? AND home_key = ?", (callback.from_user.id, key))
    row = cursor.fetchone()
    if not row or row[0] != level - 1:
        conn.rollback()
        await callback.answer("Сначала купи предыдущий уровень охраны.", show_alert=True)
        return
    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?", (guard["price"], callback.from_user.id, guard["price"]))
    if cursor.rowcount != 1:
        conn.rollback()
        await callback.answer(f"Для установки нужно {fmt(guard['price'])}$.", show_alert=True)
        return
    cursor.execute("UPDATE homes SET guard_level = ? WHERE user_id = ? AND home_key = ?", (level, callback.from_user.id, key))
    conn.commit()
    text, markup = my_homes_text(callback.from_user.id)
    await callback.message.edit_text(text, reply_markup=markup, parse_mode="HTML")
    await callback.answer(f"Установлена охрана: {guard['name']}.")


@dp.callback_query(F.data == "home_rob")
async def home_rob_callback(callback: CallbackQuery):
    uid = callback.from_user.id
    cursor.execute("SELECT h.user_id, h.home_key, h.guard_level FROM homes h WHERE h.user_id != ? ORDER BY RANDOM() LIMIT 1", (uid,))
    target = cursor.fetchone()
    if not target:
        await callback.answer("Пока нет домов других игроков для ограбления.", show_alert=True)
        return
    owner_id, key, guard_level = target
    guard = HOME_GUARDS.get(guard_level, HOME_GUARDS[0])
    chance = max(0, 15 - guard['protection'])
    if random.randint(1, 100) <= chance:
        owner = get_user(owner_id)
        if not owner or owner[3] <= 0:
            await callback.answer("В доме ничего ценного не нашли.", show_alert=True)
            return
        stolen = max(1, owner[3] // 10)
        conn.execute("BEGIN IMMEDIATE")
        cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?", (stolen, owner_id, stolen))
        if cursor.rowcount != 1:
            conn.rollback()
            await callback.answer("Не удалось завершить ограбление.", show_alert=True)
            return
        cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (stolen, uid))
        conn.commit()
        await callback.answer(f"Удача! Забрано {fmt(stolen)}$; шанс был {chance}%.", show_alert=True)
        try:
            await callback.bot.send_message(owner_id, f"🚨 Твой дом «{HOUSES[key]['name']}» ограбили! Украдено {fmt(stolen)}$. Охрана: {guard['name']}.")
        except Exception:
            pass
    else:
        await callback.answer(f"Ограбление не удалось. Охрана «{guard['name']}» остановила тебя (шанс был {chance}%).", show_alert=True)
    await callback.message.edit_text("🏠 <b>Недвижимость</b>\nОграбление завершено. Здесь можно купить дома и улучшить охрану.", reply_markup=homes_menu(uid), parse_mode="HTML")

# ---------- БИЗНЕС ----------
@dp.callback_query(F.data == "business")
async def business_callback(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return

    balance = user[3]
    owned = get_businesses(callback.from_user.id)
    now = time.time()
    per_hour = sum(BUSINESSES[k]["income"] for k in owned)
    pending = sum(pending_income(k, last, now) for k, last in owned.items())

    await callback.message.edit_text(
        f"🏢 <b>Бизнес-меню</b>\n"
        f"💰 Баланс: <b>{balance}$</b>\n"
        f"🏷 Бизнесов: <b>{len(owned)}/{len(BUSINESSES)}</b>\n"
        f"📈 Доход: <b>{per_hour}$/час</b>\n"
        f"💵 Накоплено к сбору: <b>{pending}$</b>\n\n"
        f"Выберите действие:",
        reply_markup=business_menu(),
        parse_mode="HTML",
    )
    await callback.answer()


@dp.callback_query(F.data == "buy_business")
async def buy_business_callback(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return
    balance = user[3]
    owned = get_businesses(callback.from_user.id)
    casino_owner = casino_owner_id()
    lines = []
    for key, biz in BUSINESSES.items():
        if biz.get("access") == "admin" and callback.from_user.id not in ADMIN_IDS:
            continue
        if key == "casino" and casino_owner is not None and casino_owner != callback.from_user.id:
            status = " 🔒 <i>уже куплено</i>"
        elif key in owned:
            status = " ✅ <i>куплено</i>"
        elif not can_access_business(callback.from_user.id, key):
            status = " 🔒 <i>нужно разрешение администратора</i>"
        else:
            status = ""
        extra = " • все ставки в развлечениях идут владельцу" if key == "casino" else (" • оплата тюнинга и услуг идёт владельцу" if key == "techcenter" else (" • 100× дохода обычного бизнеса" if biz.get("access") else ""))
        income_text = "доход от ставок" if key == "casino" else ("оплата услуг от игроков" if key == "techcenter" else f"{fmt(biz['income'])}$/час")
        lines.append(f"{biz['emoji']} <b>{biz['name']}</b> — {fmt(biz['price'])}$ (доход: {income_text}){extra}{status}")
    await callback.message.edit_text(
        "📈 <b>Выберите бизнес для покупки:</b>\n\n" + "\n".join(lines) + f"\n\n💰 Ваш баланс: <b>{fmt(balance)}$</b>",
        reply_markup=buy_business_menu(owned, callback.from_user.id),
        parse_mode="HTML",
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("bizbuy_"))
async def process_buy_business(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return

    biz_key = callback.data.removeprefix("bizbuy_")
    if biz_key not in BUSINESSES:
        await callback.answer("❌ Неизвестный бизнес.", show_alert=True)
        return

    biz = BUSINESSES[biz_key]
    result = buy_business_db(callback.from_user.id, biz_key)

    if result == "owned":
        await callback.answer(f"У вас уже есть {biz['name']}!", show_alert=True)
        return
    if result == "no_permission":
        await callback.answer("Для покупки нужно разрешение администратора.", show_alert=True)
        return
    if result == "casino_owned":
        await callback.answer("Казино может принадлежать только одному игроку.", show_alert=True)
        return
    if result == "techcenter_owned":
        await callback.answer("Техцентр может принадлежать только одному игроку.", show_alert=True)
        return
    if result == "no_money":
        balance = get_user(callback.from_user.id)[3]
        await callback.answer(
            f"❌ Недостаточно средств! Нужно {biz['price']}$, у тебя {balance}$",
            show_alert=True,
        )
        return

    new_balance = get_user(callback.from_user.id)[3]
    income_description = "Оплата услуг игроков поступает владельцу техцентра" if biz_key == "techcenter" else f"{biz['income']}$/час (копится до {MAX_ACCUMULATE_HOURS} ч)"
    await callback.message.edit_text(
        f"🎉 Вы купили <b>{biz['emoji']} {biz['name']}</b> за <b>{biz['price']}$</b>!\n"
        f"📈 Доход: <b>{income_description}</b>\n"
        f"💰 Новый баланс: <b>{new_balance}$</b>",
        reply_markup=business_menu(),
        parse_mode="HTML",
    )
    await callback.answer()


@dp.callback_query(F.data == "get_money_from_business")
async def get_money_from_business(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return

    if not get_businesses(callback.from_user.id):
        await callback.answer("У вас пока нет бизнесов. Купите первый!", show_alert=True)
        return

    earned = collect_income_db(callback.from_user.id)
    if earned <= 0:
        await callback.answer("⏳ Пока нечего собирать — доход ещё копится.", show_alert=True)
        return

    new_balance = get_user(callback.from_user.id)[3]
    await callback.message.edit_text(
        f"💵 Вы собрали <b>{earned}$</b> со своих бизнесов!\n"
        f"💰 Новый баланс: <b>{new_balance}$</b>",
        reply_markup=business_menu(),
        parse_mode="HTML",
    )
    await callback.answer()


@dp.callback_query(F.data == "sell_business")
async def sell_business_callback(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return

    owned = get_businesses(callback.from_user.id)
    if not owned:
        await callback.answer("У вас нет бизнесов для продажи.", show_alert=True)
        return

    await callback.message.edit_text(
        f"💼 <b>Выберите бизнес для продажи</b>\n"
        f"Возвращается {int(SELL_RATE * 100)}% цены + накопленный доход.\n"
        f"💰 Ваш баланс: <b>{user[3]}$</b>",
        reply_markup=sell_business_menu(owned),
        parse_mode="HTML",
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("bizsell_"))
async def process_sell_business(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return

    biz_key = callback.data.removeprefix("bizsell_")
    if biz_key not in BUSINESSES:
        await callback.answer("❌ Неизвестный бизнес.", show_alert=True)
        return

    result = sell_business_db(callback.from_user.id, biz_key)
    if result is None:
        await callback.answer("❌ У вас нет такого бизнеса.", show_alert=True)
        return

    price, income = result
    biz = BUSINESSES[biz_key]
    new_balance = get_user(callback.from_user.id)[3]
    text = (
        f"💼 Вы продали <b>{biz['emoji']} {biz['name']}</b> за <b>{price}$</b>"
    )
    if income > 0:
        text += f" + накопленный доход <b>{income}$</b>"
    text += f"\n💰 Новый баланс: <b>{new_balance}$</b>"

    await callback.message.edit_text(
        text,
        reply_markup=business_menu(),
        parse_mode="HTML",
    )
    await callback.answer()


@dp.callback_query(F.data == "business_stats")
async def business_stats_callback(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return

    owned = get_businesses(callback.from_user.id)
    if not owned:
        await callback.answer("У вас пока нет бизнесов.", show_alert=True)
        return

    now = time.time()
    lines = []
    total_hour = 0
    total_pending = 0
    total_value = 0
    for key, last in owned.items():
        biz = BUSINESSES[key]
        pending = pending_income(key, last, now)
        full = " (заполнено!)" if (now - last) / 3600 >= MAX_ACCUMULATE_HOURS else ""
        total_hour += biz["income"]
        total_pending += pending
        total_value += biz["price"]
        lines.append(
            f"{biz['emoji']} <b>{biz['name']}</b>: {biz['income']}$/час, "
            f"накоплено {pending}${full}"
        )

    await callback.message.edit_text(
        "📊 <b>Статистика бизнеса</b>\n\n"
        + "\n".join(lines)
        + f"\n\n📈 Общий доход: <b>{total_hour}$/час</b>"
        f"\n💵 К сбору: <b>{total_pending}$</b>"
        f"\n🏦 Стоимость активов: <b>{total_value}$</b>",
        reply_markup=business_menu(),
        parse_mode="HTML",
    )
    await callback.answer()


# ---------- САЛОНЫ (машины, самолёты, лодки) ----------
def parse_kind(data: str, prefix: str):
    kind = data.removeprefix(prefix)
    return kind if kind in KINDS else None


def salons_menu():
    builder = InlineKeyboardBuilder()
    for kind, k in KINDS.items():
        builder.button(text=k["title"], callback_data=f"sec_{kind}")
    builder.button(text="🔙 Назад", callback_data="back_to_main")
    builder.adjust(1)
    builder.button(text="🛠️ Техцентр", callback_data="techcenter")
    return builder.as_markup()


def section_menu(kind: str):
    k = KINDS[kind]
    builder = InlineKeyboardBuilder()
    builder.button(text=k["shop"], callback_data=f"shop_{kind}")
    builder.button(text=k["garage"], callback_data=f"garage_{kind}")
    builder.button(text=k["market"], callback_data=f"market_{kind}")
    builder.button(text="🔙 К салонам", callback_data="salons")
    builder.adjust(1)
    return builder.as_markup()


def shop_menu(kind: str):
    builder = InlineKeyboardBuilder()
    for key, item in KINDS[kind]["catalog"].items():
        builder.button(
            text=f"{item['emoji']} {item['name']} ({fmt(item['price'])}$)",
            callback_data=f"cbuy_{key}",
        )
    builder.button(text="🔙 Назад", callback_data=f"sec_{kind}")
    builder.adjust(1)
    return builder.as_markup()


def garage_menu(cars: list, kind: str):
    builder = InlineKeyboardBuilder()
    for car in cars:
        info = ALL_VEHICLES[car[2]]
        tag = " 🏷" if car[6] is not None else ""
        builder.button(
            text=f"{info['emoji']} {info['name']} • {speed_of(car)} км/ч{tag}",
            callback_data=f"cdet_{car[0]}",
        )
    builder.button(text="🔙 Назад", callback_data=f"sec_{kind}")
    builder.adjust(1)
    return builder.as_markup()


def car_menu(car):
    car_id = car[0]
    builder = InlineKeyboardBuilder()
    if car[6] is not None:
        builder.button(text="❌ Снять с рынка", callback_data=f"cunlist_{car_id}")
    else:
        builder.button(text="🛠 Тюнинг", callback_data=f"ctune_{car_id}")
        builder.button(text="🏷 Выставить на рынок", callback_data=f"clist_{car_id}")
        builder.button(
            text=f"💰 Продать дилеру (+{fmt(car_value(car))}$)",
            callback_data=f"csell_{car_id}",
        )
    builder.button(text="🔙 Назад", callback_data=f"garage_{kind_of(car[2])}")
    builder.adjust(1)
    return builder.as_markup()


def tune_menu(car):
    car_id = car[0]
    builder = InlineKeyboardBuilder()
    for cat in TUNING:
        label = tune_label(car[2], cat)
        level = car[TUNE_INDEX[cat]]
        if level >= MAX_TUNE_LEVEL:
            builder.button(text=f"{label} — МАКС ✅", callback_data="noop")
        else:
            cost = tune_cost(car[2], cat, level + 1)
            builder.button(
                text=f"{label} {level}→{level + 1} ({fmt(cost)}$)",
                callback_data=f"cup_{car_id}_{cat}",
            )
    builder.button(text="🔙 Назад", callback_data=f"cdet_{car_id}")
    builder.adjust(1)
    return builder.as_markup()


def market_menu(rows: list, page: int, total_pages: int, kind: str):
    builder = InlineKeyboardBuilder()
    for car in rows:
        info = ALL_VEHICLES[car[2]]
        builder.button(
            text=f"#{car[0]} {info['emoji']} {info['name']} • {fmt(car[6])}$",
            callback_data=f"mview_{car[0]}",
        )
    if page > 0:
        builder.button(text="◀️ Пред. страница", callback_data=f"mpage_{kind}_{page - 1}")
    if page < total_pages - 1:
        builder.button(text="▶️ След. страница", callback_data=f"mpage_{kind}_{page + 1}")
    builder.button(text="🔙 Назад", callback_data=f"sec_{kind}")
    builder.adjust(1)
    return builder.as_markup()


def car_text(car) -> str:
    car_id, _, key, engine, ecu, tires, listed = car[:7]
    info = ALL_VEHICLES[key]
    text = (
        f"{info['emoji']} <b>{info['name']}</b> <i>#{car_id}</i>\n"
        f"🏁 Макс. скорость: <b>{speed_of(car)} км/ч</b> (сток {info['speed']})\n"
        f"{tune_label(key, 'engine')}: {engine}/{MAX_TUNE_LEVEL}\n"
        f"{tune_label(key, 'ecu')}: {ecu}/{MAX_TUNE_LEVEL}\n"
        f"{tune_label(key, 'tires')}: {tires}/{MAX_TUNE_LEVEL}\n"
        f"💰 Дилер выкупит за: {fmt(car_value(car))}$"
    )
    if listed is not None:
        text += f"\n🏷 На рынке за <b>{fmt(listed)}$</b>"
    return text


async def safe_edit(callback: CallbackQuery, text: str, markup=None):
    try:
        await callback.message.edit_text(text, reply_markup=markup, parse_mode="HTML")
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            raise


@dp.callback_query(F.data == "noop")
async def noop_callback(callback: CallbackQuery):
    await callback.answer("Уже максимальный уровень!")


TECHCENTER_PAINTS = {"red": ("Красный металлик", 150_000), "blue": ("Синий металлик", 150_000), "black": ("Чёрный матовый", 200_000), "white": ("Белый перламутр", 200_000), "gold": ("Золотой", 1_000_000), "custom": ("Авторский цвет", 2_500_000)}
TECHCENTER_MAX_TUNE = 6


def techcenter_charge(user_id: int, amount: int) -> bool:
    owner_id = techcenter_owner_id()
    if owner_id is None:
        return False
    conn.execute("BEGIN IMMEDIATE")
    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?", (amount, user_id, amount))
    if cursor.rowcount != 1:
        conn.rollback()
        return False
    cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, owner_id))
    conn.commit()
    return True


def techcenter_menu(user_id: int):
    builder = InlineKeyboardBuilder()
    for car in get_user_cars(user_id):
        info = ALL_VEHICLES[car[2]]
        builder.button(text=f"{info['emoji']} {info['name']} #{car[0]}", callback_data=f"techcar_{car[0]}")
    builder.button(text="🔙 К салонам", callback_data="salons")
    builder.adjust(1)
    return builder.as_markup()


def techcenter_car_menu(car):
    builder = InlineKeyboardBuilder()
    for cat in TUNING:
        level = car[TUNE_INDEX[cat]]
        if level < TECHCENTER_MAX_TUNE:
            cost = tune_cost(car[2], cat, level + 1) * 10
            builder.button(text=f"Усиленный {tune_label(car[2], cat)} {level}→{level + 1} • {fmt(cost)}$", callback_data=f"techtune_{car[0]}_{cat}")
    cursor.execute("SELECT paint, bodykit FROM techcenter_mods WHERE car_id = ?", (car[0],))
    row = cursor.fetchone() or ("", 0)
    if row[1] < 3:
        level = row[1] + 1
        cost = ALL_VEHICLES[car[2]]["price"] * (level * 75) // 100
        builder.button(text=f"Установить обвес уровня {level} • {fmt(cost)}$", callback_data=f"techkit_{car[0]}")
    builder.button(text="🎨 Перекрасить", callback_data=f"techpaint_{car[0]}")
    builder.button(text="🔙 К списку транспорта", callback_data="techcenter")
    builder.adjust(1)
    return builder.as_markup()


@dp.callback_query(F.data == "techcenter")
async def techcenter_callback(callback: CallbackQuery):
    owner_id = techcenter_owner_id()
    if owner_id is None:
        await callback.answer("Техцентр ещё не куплен. Его можно приобрести в разделе «Бизнес».", show_alert=True)
        return
    user = get_user(callback.from_user.id)
    cars = get_user_cars(callback.from_user.id)
    if not cars:
        await safe_edit(callback, "🛠️ <b>Техцентр</b>\nУ тебя пока нет транспорта. Купи машину, самолёт или яхту в салонах.", techcenter_menu(callback.from_user.id))
    else:
        await safe_edit(callback, f"🛠️ <b>Техцентр</b>\nВыбери транспорт для услуг. Усиленный тюнинг, покраска и обвесы оплачиваются владельцу техцентра.\nБаланс: {fmt(user[3])}$", techcenter_menu(callback.from_user.id))
    await callback.answer()

@dp.callback_query(F.data.startswith("techcar_"))
async def techcenter_car_callback(callback: CallbackQuery):
    raw_id = callback.data.removeprefix("techcar_")
    car = get_car(int(raw_id)) if raw_id.isdigit() else None
    if not car or car[1] != callback.from_user.id:
        await callback.answer("Этот транспорт тебе не принадлежит.", show_alert=True)
        return
    cursor.execute("SELECT paint, bodykit FROM techcenter_mods WHERE car_id = ?", (car[0],))
    mods = cursor.fetchone() or ("заводской", 0)
    await safe_edit(callback, f"🛠️ <b>{ALL_VEHICLES[car[2]]['name']}</b> #{car[0]}\nСкорость: {speed_of(car)} км/ч\nУровни двигателя / блока / шин: {car[3]} / {car[4]} / {car[5]} (до {TECHCENTER_MAX_TUNE})\nЦвет: {html.escape(mods[0] or 'заводской')}\nОбвес: уровень {mods[1]} из 3", techcenter_car_menu(car))
    await callback.answer()

@dp.callback_query(F.data.startswith("techtune_"))
async def techcenter_tune_callback(callback: CallbackQuery):
    parts = callback.data.split("_")
    if len(parts) != 3 or not parts[1].isdigit() or parts[2] not in TUNING:
        await callback.answer("Услуга недоступна.", show_alert=True)
        return
    car_id, cat = int(parts[1]), parts[2]
    car = get_car(car_id)
    if not car or car[1] != callback.from_user.id or car[6] is not None:
        await callback.answer("Транспорт недоступен для тюнинга.", show_alert=True)
        return
    level = car[TUNE_INDEX[cat]]
    if level >= TECHCENTER_MAX_TUNE:
        await callback.answer("Достигнут максимум техцентра.", show_alert=True)
        return
    cost = tune_cost(car[2], cat, level + 1) * 10
    owner_id = techcenter_owner_id()
    if owner_id is None or not techcenter_charge(callback.from_user.id, cost):
        await callback.answer("Техцентр закрыт или не хватает денег.", show_alert=True)
        return
    cursor.execute(f"UPDATE cars SET {cat} = {cat} + 1 WHERE car_id = ? AND owner_id = ?", (car_id, callback.from_user.id))
    conn.commit()
    car = get_car(car_id)
    cursor.execute("SELECT paint, bodykit FROM techcenter_mods WHERE car_id = ?", (car_id,))
    mods = cursor.fetchone() or ("заводской", 0)
    await safe_edit(callback, f"🛠️ <b>Улучшение установлено</b> за {fmt(cost)}$. Оплата переведена владельцу техцентра.\n{ALL_VEHICLES[car[2]]['name']} • скорость {speed_of(car)} км/ч\nЦвет: {html.escape(mods[0] or 'заводской')} • обвес {mods[1]}/3", techcenter_car_menu(car))
    await callback.answer()


@dp.callback_query(F.data.startswith("techkit_"))
async def techcenter_bodykit_callback(callback: CallbackQuery):
    raw_id = callback.data.removeprefix("techkit_")
    car = get_car(int(raw_id)) if raw_id.isdigit() else None
    if not car or car[1] != callback.from_user.id or car[6] is not None:
        await callback.answer("Транспорт недоступен.", show_alert=True)
        return
    cursor.execute("SELECT bodykit FROM techcenter_mods WHERE car_id = ?", (car[0],))
    current = cursor.fetchone()
    level = (current[0] if current else 0) + 1
    if level > 3:
        await callback.answer("Уже установлен максимальный обвес.", show_alert=True)
        return
    cost = ALL_VEHICLES[car[2]]["price"] * (level * 75) // 100
    if not techcenter_charge(callback.from_user.id, cost):
        await callback.answer("Техцентр закрыт или не хватает денег.", show_alert=True)
        return
    cursor.execute("INSERT INTO techcenter_mods(car_id, bodykit) VALUES (?, ?) ON CONFLICT(car_id) DO UPDATE SET bodykit=excluded.bodykit", (car[0], level))
    conn.commit()
    car = get_car(car[0])
    await safe_edit(callback, f"🧰 Обвес уровня {level} установлен за {fmt(cost)}$. Вся оплата ушла владельцу техцентра.", techcenter_car_menu(car))
    await callback.answer()


@dp.callback_query(F.data.startswith("techpaint_"))
async def techcenter_paint_menu(callback: CallbackQuery):
    raw_id = callback.data.removeprefix("techpaint_")
    car = get_car(int(raw_id)) if raw_id.isdigit() else None
    if not car or car[1] != callback.from_user.id or car[6] is not None:
        await callback.answer("Транспорт недоступен.", show_alert=True)
        return
    builder = InlineKeyboardBuilder()
    for paint_key, (name, cost) in TECHCENTER_PAINTS.items():
        builder.button(text=f"{name} • {fmt(cost)}$", callback_data=f"techcolor_{car[0]}_{paint_key}")
    builder.button(text="🔙 Назад", callback_data=f"techcar_{car[0]}")
    builder.adjust(1)
    await safe_edit(callback, "🎨 <b>Выбери цвет</b>", builder.as_markup())
    await callback.answer()


@dp.callback_query(F.data.startswith("techcolor_"))
async def techcenter_paint_callback(callback: CallbackQuery):
    parts = callback.data.split("_")
    if len(parts) != 3 or not parts[1].isdigit() or parts[2] not in TECHCENTER_PAINTS:
        await callback.answer("Цвет недоступен.", show_alert=True)
        return
    car_id, paint_key = int(parts[1]), parts[2]
    car = get_car(car_id)
    if not car or car[1] != callback.from_user.id or car[6] is not None:
        await callback.answer("Транспорт недоступен.", show_alert=True)
        return
    paint, cost = TECHCENTER_PAINTS[paint_key]
    if not techcenter_charge(callback.from_user.id, cost):
        await callback.answer("Техцентр закрыт или не хватает денег.", show_alert=True)
        return
    cursor.execute("INSERT INTO techcenter_mods(car_id, paint) VALUES (?, ?) ON CONFLICT(car_id) DO UPDATE SET paint=excluded.paint", (car_id, paint))
    conn.commit()
    car = get_car(car_id)
    await safe_edit(callback, f"🎨 Транспорт перекрашен: {paint}, стоимость {fmt(cost)}$. Оплата владельцу техцентра.", techcenter_car_menu(car))
    await callback.answer()


@dp.callback_query(F.data == "salons")
async def salons_callback(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return

    lines = [
        f"{k['title']}: <b>{count_user_cars(callback.from_user.id, kind)}</b> шт."
        for kind, k in KINDS.items()
    ]
    await safe_edit(
        callback,
        f"🏬 <b>Салоны</b>\n"
        f"💰 Баланс: <b>{fmt(user[3])}$</b>\n\n"
        + "\n".join(lines)
        + "\n\nВыберите раздел:",
        salons_menu(),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("sec_"))
async def section_callback(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return
    kind = parse_kind(callback.data, "sec_")
    if not kind:
        await callback.answer("❌ Неизвестный раздел.", show_alert=True)
        return

    k = KINDS[kind]
    cars = get_user_cars(callback.from_user.id, kind)
    best = max((speed_of(c) for c in cars), default=0)
    text = (
        f"<b>{k['title']}</b>\n"
        f"💰 Баланс: <b>{fmt(user[3])}$</b>\n"
        f"📦 Транспорта {k['storage_in']}: <b>{len(cars)}/{MAX_CARS}</b>\n"
    )
    if best:
        text += f"🏁 Лучшая скорость: <b>{best} км/ч</b>\n"
    await safe_edit(callback, text, section_menu(kind))
    await callback.answer()


@dp.callback_query(F.data.startswith("shop_"))
async def shop_callback(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return
    kind = parse_kind(callback.data, "shop_")
    if not kind:
        await callback.answer("❌ Неизвестный раздел.", show_alert=True)
        return

    k = KINDS[kind]
    lines = [
        f"{c['emoji']} <b>{c['name']}</b> — {fmt(c['price'])}$ • {c['speed']} км/ч"
        for c in k["catalog"].values()
    ]
    await safe_edit(
        callback,
        f"<b>{k['shop']}</b> (скорость указана для стока)\n\n"
        + "\n".join(lines)
        + f"\n\n💰 Ваш баланс: <b>{fmt(user[3])}$</b>",
        shop_menu(kind),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("cbuy_"))
async def process_buy_car(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return

    key = callback.data.removeprefix("cbuy_")
    if key not in ALL_VEHICLES:
        await callback.answer("❌ Неизвестная модель.", show_alert=True)
        return

    info = ALL_VEHICLES[key]
    kind = kind_of(key)
    k = KINDS[kind]
    result = buy_car_db(callback.from_user.id, key)
    if result == "full":
        await callback.answer(
            f"📦 Места {k['storage_in']} закончились ({MAX_CARS}). Продайте что-нибудь.",
            show_alert=True,
        )
        return
    if result == "no_money":
        balance = get_user(callback.from_user.id)[3]
        await callback.answer(
            f"❌ Недостаточно средств! Нужно {fmt(info['price'])}$, у тебя {fmt(balance)}$",
            show_alert=True,
        )
        return

    new_balance = get_user(callback.from_user.id)[3]
    await safe_edit(
        callback,
        f"🎉 Вы купили <b>{info['emoji']} {info['name']}</b> за <b>{fmt(info['price'])}$</b>!\n"
        f"🏁 Макс. скорость: <b>{info['speed']} км/ч</b>\n"
        f"💰 Новый баланс: <b>{fmt(new_balance)}$</b>\n\n"
        f"Покупка уже {k['storage_in']} — можно затюнить или продать.",
        section_menu(kind),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("garage_"))
async def garage_callback(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    if not get_user(callback.from_user.id):
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return
    kind = parse_kind(callback.data, "garage_")
    if not kind:
        await callback.answer("❌ Неизвестный раздел.", show_alert=True)
        return

    k = KINDS[kind]
    cars = get_user_cars(callback.from_user.id, kind)
    if not cars:
        await callback.answer(f"📦 Здесь пусто. Загляните: {k['shop']}!", show_alert=True)
        return

    await safe_edit(
        callback,
        f"<b>{k['garage']}</b> ({len(cars)}/{MAX_CARS})\n"
        f"🏷 — выставлено на рынок",
        garage_menu(cars, kind),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("cdet_"))
async def car_detail_callback(callback: CallbackQuery):
    car = get_car(int(callback.data.removeprefix("cdet_")))
    if not car or car[1] != callback.from_user.id:
        await callback.answer("❌ Это вам не принадлежит.", show_alert=True)
        return
    await safe_edit(callback, car_text(car), car_menu(car))
    await callback.answer()


async def show_tune(callback: CallbackQuery, car, notice: str = ""):
    lines = [
        f"{tune_label(car[2], cat)}: {car[TUNE_INDEX[cat]]}/{MAX_TUNE_LEVEL} "
        f"(+{int(info['speed'] * 100)}% скорости за уровень)"
        for cat, info in TUNING.items()
    ]
    balance = get_user(callback.from_user.id)[3]
    text = (
        (notice + "\n\n" if notice else "")
        + "🛠 <b>Тюнинг</b>\n\n"
        + car_text(car)
        + "\n\n"
        + "\n".join(lines)
        + f"\n\n💰 Баланс: <b>{fmt(balance)}$</b>"
    )
    await safe_edit(callback, text, tune_menu(car))


@dp.callback_query(F.data.startswith("ctune_"))
async def tune_callback(callback: CallbackQuery):
    car = get_car(int(callback.data.removeprefix("ctune_")))
    if not car or car[1] != callback.from_user.id:
        await callback.answer("❌ Это вам не принадлежит.", show_alert=True)
        return
    if car[6] is not None:
        await callback.answer("Сначала снимите с рынка.", show_alert=True)
        return
    await show_tune(callback, car)
    await callback.answer()


@dp.callback_query(F.data.startswith("cup_"))
async def tune_upgrade_callback(callback: CallbackQuery):
    parts = callback.data.split("_")
    if len(parts) != 3 or not parts[1].isdigit():
        await callback.answer("❌ Ошибка запроса.", show_alert=True)
        return

    car_id, cat = int(parts[1]), parts[2]
    status, cost = tune_car_db(callback.from_user.id, car_id, cat)
    if status == "none":
        await callback.answer("❌ Это вам не принадлежит.", show_alert=True)
        return
    if status == "listed":
        await callback.answer("Сначала снимите с рынка.", show_alert=True)
        return
    if status == "max":
        await callback.answer("Уже максимальный уровень!", show_alert=True)
        return
    if status == "no_money":
        balance = get_user(callback.from_user.id)[3]
        await callback.answer(
            f"❌ Недостаточно средств! Нужно {fmt(cost)}$, у тебя {fmt(balance)}$",
            show_alert=True,
        )
        return

    car = get_car(car_id)
    await show_tune(
        callback,
        car,
        f"✅ <b>{tune_label(car[2], cat)}</b> улучшен(о) за {fmt(cost)}$!",
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("csell_"))
async def sell_car_callback(callback: CallbackQuery):
    car_id = int(callback.data.removeprefix("csell_"))
    car = get_car(car_id)
    status, value = sell_car_db(callback.from_user.id, car_id)
    if status == "none":
        await callback.answer("❌ Это вам не принадлежит.", show_alert=True)
        return
    if status == "listed":
        await callback.answer("Сначала снимите с рынка.", show_alert=True)
        return
    if status == "inrace":
        await callback.answer("Машина участвует в открытом заезде. Сначала отмените заезд.", show_alert=True)
        return

    info = ALL_VEHICLES[car[2]]
    new_balance = get_user(callback.from_user.id)[3]
    await safe_edit(
        callback,
        f"💰 Вы продали дилеру <b>{info['emoji']} {info['name']}</b> за <b>{fmt(value)}$</b>.\n"
        f"💰 Новый баланс: <b>{fmt(new_balance)}$</b>",
        section_menu(kind_of(car[2])),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("clist_"))
async def list_car_start(callback: CallbackQuery, state: FSMContext):
    car = get_car(int(callback.data.removeprefix("clist_")))
    if not car or car[1] != callback.from_user.id:
        await callback.answer("❌ Это вам не принадлежит.", show_alert=True)
        return
    if car[6] is not None:
        await callback.answer("Уже выставлено на рынок.", show_alert=True)
        return
    if car_in_race(car[0]):
        await callback.answer("Машина участвует в открытом заезде. Сначала отмените заезд.", show_alert=True)
        return

    await state.set_state(CarStates.waiting_for_price)
    await state.update_data(car_id=car[0])
    info = ALL_VEHICLES[car[2]]
    await callback.message.answer(
        f"🏷 Напишите цену для <b>{info['name']}</b> #{car[0]} "
        f"(целое число, от 1 до {fmt(MAX_LIST_PRICE)}$).\n"
        f"Комиссия рынка: {int(MARKET_FEE * 100)}% с продажи. "
        f"Дилер выкупает за {fmt(car_value(car))}$.\n"
        f"Отправьте 0 для отмены.",
        parse_mode="HTML",
    )
    await callback.answer()


@dp.message(CarStates.waiting_for_price)
async def list_car_price(message: Message, state: FSMContext):
    text = (message.text or "").replace(" ", "")
    if not text.isdigit():
        await message.answer("❌ Введите цену числом (или 0 для отмены):")
        return

    price = int(text)
    data = await state.get_data()
    car_id = data.get("car_id")
    car = get_car(car_id) if car_id is not None else None
    markup = section_menu(kind_of(car[2])) if car else salons_menu()

    if price == 0:
        await state.clear()
        await message.answer("Отменено.", reply_markup=markup)
        return
    if price > MAX_LIST_PRICE:
        await message.answer(f"❌ Максимальная цена — {fmt(MAX_LIST_PRICE)}$. Попробуйте ещё раз:")
        return

    await state.clear()
    if car is None or not list_car_db(message.from_user.id, car_id, price):
        await message.answer("❌ Не удалось выставить на рынок (уже продано или выставлено).", reply_markup=markup)
        return

    info = ALL_VEHICLES[car[2]]
    payout = price - int(price * MARKET_FEE)
    await message.answer(
        f"🏷 <b>{info['emoji']} {info['name']}</b> выставлен(а) на рынок за <b>{fmt(price)}$</b>.\n"
        f"Вы получите <b>{fmt(payout)}$</b> после комиссии.",
        reply_markup=markup,
        parse_mode="HTML",
    )


@dp.callback_query(F.data.startswith("cunlist_"))
async def unlist_car_callback(callback: CallbackQuery):
    car_id = int(callback.data.removeprefix("cunlist_"))
    if not unlist_car_db(callback.from_user.id, car_id):
        await callback.answer("❌ Уже продано или не на рынке.", show_alert=True)
        return

    car = get_car(car_id)
    await safe_edit(callback, "✅ Снято с рынка.\n\n" + car_text(car), car_menu(car))
    await callback.answer()


async def render_market(callback: CallbackQuery, kind: str, page: int):
    k = KINDS[kind]
    total = market_count(kind)
    total_pages = max(1, -(-total // MARKET_PAGE_SIZE))
    page = max(0, min(page, total_pages - 1))

    if total == 0:
        await safe_edit(
            callback,
            f"<b>{k['market']}</b>\n\nПока никто ничего не продаёт.",
            market_menu([], 0, 1, kind),
        )
        return

    rows = market_rows(kind, page)
    lines = []
    for car in rows:
        info = ALL_VEHICLES[car[2]]
        seller = get_user(car[1])
        nick = html.escape(seller[1]) if seller else "?"
        lines.append(
            f"#{car[0]} {info['emoji']} <b>{info['name']}</b> • "
            f"{speed_of(car)} км/ч • <b>{fmt(car[6])}$</b> • {nick}"
        )
    await safe_edit(
        callback,
        f"<b>{k['market']}</b> (страница {page + 1}/{total_pages}, сначала дешёвые)\n\n"
        + "\n".join(lines)
        + "\n\nНажмите на лот, чтобы посмотреть и купить.",
        market_menu(rows, page, total_pages, kind),
    )


@dp.callback_query(F.data.startswith("market_"))
async def market_callback(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    if not get_user(callback.from_user.id):
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return
    kind = parse_kind(callback.data, "market_")
    if not kind:
        await callback.answer("❌ Неизвестный раздел.", show_alert=True)
        return
    await render_market(callback, kind, 0)
    await callback.answer()


@dp.callback_query(F.data.startswith("mpage_"))
async def market_page_callback(callback: CallbackQuery):
    parts = callback.data.split("_")
    if len(parts) != 3 or parts[1] not in KINDS or not parts[2].isdigit():
        await callback.answer("❌ Ошибка запроса.", show_alert=True)
        return
    await render_market(callback, parts[1], int(parts[2]))
    await callback.answer()


@dp.callback_query(F.data.startswith("mview_"))
async def market_view_callback(callback: CallbackQuery):
    car = get_car(int(callback.data.removeprefix("mview_")))
    if not car or car[6] is None:
        await callback.answer("❌ Лот уже продан или снят с рынка.", show_alert=True)
        await render_market(callback, "cars", 0)
        return

    kind = kind_of(car[2])
    seller = get_user(car[1])
    nick = html.escape(seller[1]) if seller else "?"
    builder = InlineKeyboardBuilder()
    if car[1] != callback.from_user.id:
        builder.button(text=f"🛒 Купить за {fmt(car[6])}$", callback_data=f"mbuy_{car[0]}")
    builder.button(text="🔙 К рынку", callback_data=f"market_{kind}")
    builder.adjust(1)

    info = ALL_VEHICLES[car[2]]
    text = (
        f"{info['emoji']} <b>{info['name']}</b> <i>#{car[0]}</i>\n"
        f"🏁 Макс. скорость: <b>{speed_of(car)} км/ч</b> (сток {info['speed']})\n"
        f"{tune_label(car[2], 'engine')}: {car[3]}/{MAX_TUNE_LEVEL}\n"
        f"{tune_label(car[2], 'ecu')}: {car[4]}/{MAX_TUNE_LEVEL}\n"
        f"{tune_label(car[2], 'tires')}: {car[5]}/{MAX_TUNE_LEVEL}\n"
        f"👤 Продавец: <b>{nick}</b>\n"
        f"💵 Цена: <b>{fmt(car[6])}$</b>"
    )
    if car[1] == callback.from_user.id:
        text += "\n\n<i>Это ваш лот.</i>"
    await safe_edit(callback, text, builder.as_markup())
    await callback.answer()


@dp.callback_query(F.data.startswith("mbuy_"))
async def market_buy_callback(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return

    car_id = int(callback.data.removeprefix("mbuy_"))
    status, price, payout, seller_id = market_buy_db(callback.from_user.id, car_id)

    if status == "gone":
        await callback.answer("❌ Лот уже купили или сняли с рынка.", show_alert=True)
        await render_market(callback, "cars", 0)
        return
    if status == "own":
        await callback.answer("Это ваш лот.", show_alert=True)
        return
    if status == "full":
        await callback.answer(f"📦 Места закончились ({MAX_CARS}). Продайте что-нибудь.", show_alert=True)
        return
    if status == "no_money":
        balance = get_user(callback.from_user.id)[3]
        await callback.answer(
            f"❌ Недостаточно средств! Нужно {fmt(price)}$, у тебя {fmt(balance)}$",
            show_alert=True,
        )
        return

    car = get_car(car_id)
    info = ALL_VEHICLES[car[2]]
    new_balance = get_user(callback.from_user.id)[3]
    await safe_edit(
        callback,
        f"🎉 Вы купили <b>{info['emoji']} {info['name']}</b> за <b>{fmt(price)}$</b>!\n"
        f"🏁 Макс. скорость: <b>{speed_of(car)} км/ч</b>\n"
        f"💰 Новый баланс: <b>{fmt(new_balance)}$</b>",
        section_menu(kind_of(car[2])),
    )
    await callback.answer()

    try:
        await callback.bot.send_message(
            seller_id,
            f"💸 Ваш лот <b>{info['name']}</b> #{car_id} купили за <b>{fmt(price)}$</b>.\n"
            f"На счёт зачислено <b>{fmt(payout)}$</b> (комиссия {int(MARKET_FEE * 100)}%).",
            parse_mode="HTML",
        )
    except Exception:
        pass


# ---------- КАЗИНО-ИГРЫ ----------
MINIGAME_STAKES = [100, 500, 1_000, 5_000]
BJ_RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
CARD_SUITS = ["♠", "♥", "♦", "♣"]
DURAK_RANKS = ["6", "7", "8", "9", "10", "J", "Q", "K", "A"]
DURAK_SUITS = ["S", "H", "D", "C"]
SUIT_VIEW = {"S": "♠", "H": "♥", "D": "♦", "C": "♣"}


def minigame_stakes_menu(game: str):
    builder = InlineKeyboardBuilder()
    for amount in MINIGAME_STAKES:
        builder.button(text=f"Ставка {fmt(amount)}$", callback_data=f"mgstart_{game}_{amount}")
    builder.button(text="Ставить весь баланс", callback_data=f"mgall_{game}")
    builder.button(text="Ввести свою сумму", callback_data=f"mgcustom_{game}")
    builder.button(text="🔙 Назад", callback_data="fun")
    builder.adjust(2)
    return builder.as_markup()



BLACKJACK_TABLES = {}
BLACKJACK_TABLE_SEQ = 0
BLACKJACK_TABLE_LIMIT = 5


def multiplayer_tables_menu():
    builder = InlineKeyboardBuilder()
    for table_id, room in BLACKJACK_TABLES.items():
        if room["status"] == "waiting" and len(room["players"]) < BLACKJACK_TABLE_LIMIT:
            host = html.escape(room["players"][0]["name"])
            builder.button(text=f"Стол #{table_id} • {host} • {fmt(room['stake'])}$ • {len(room['players'])}/{BLACKJACK_TABLE_LIMIT}", callback_data=f"mpjoin_{table_id}")
    for stake in MINIGAME_STAKES:
        builder.button(text=f"➕ Создать стол • {fmt(stake)}$", callback_data=f"mpcreate_{stake}")
    builder.button(text="🔄 Обновить столы", callback_data="blackjack_multi")
    builder.button(text="🔙 Назад", callback_data="fun")
    builder.adjust(1)
    return builder.as_markup()


@dp.callback_query(F.data == "blackjack_multi")
async def blackjack_multi_menu(callback: CallbackQuery):
    await safe_edit(callback, "👥 <b>Блэкджек за столом</b>\nСоздай стол или подключись к открытому. Все играют против дилера-бота. Ставка списывается при создании стола или входе.", multiplayer_tables_menu())
    await callback.answer()


@dp.callback_query(F.data.startswith("mpcreate_"))
async def blackjack_multi_create(callback: CallbackQuery):
    global BLACKJACK_TABLE_SEQ
    stake_text = callback.data.removeprefix("mpcreate_")
    if not stake_text.isdigit() or int(stake_text) not in MINIGAME_STAKES:
        await callback.answer("Недопустимая ставка.", show_alert=True)
        return
    stake = int(stake_text)
    user = get_user(callback.from_user.id)
    if not user or user[3] < stake:
        await callback.answer("Недостаточно денег для этой ставки.", show_alert=True)
        return
    if not charge_game_stake(callback.from_user.id, stake):
        await callback.answer("Недостаточно денег.", show_alert=True)
        return
    BLACKJACK_TABLE_SEQ += 1
    table_id = BLACKJACK_TABLE_SEQ
    BLACKJACK_TABLES[table_id] = {
        "host": callback.from_user.id,
        "stake": stake,
        "status": "waiting",
        "players": [{"id": callback.from_user.id, "name": user[1], "stake": stake, "hand": [], "stood": False, "message_id": None}],
        "dealer": [],
        "deck": [],
    }
    await safe_edit(callback, f"✅ Стол #{table_id} создан. Ждём игроков, затем нажми «Начать игру». Ставка {fmt(stake)}$ уже внесена.", blackjack_lobby_menu(table_id, callback.from_user.id))
    await callback.answer()


def blackjack_lobby_menu(table_id: int, user_id: int):
    builder = InlineKeyboardBuilder()
    room = BLACKJACK_TABLES.get(table_id)
    if room and room["status"] == "waiting":
        builder.button(text="🔄 Обновить", callback_data="blackjack_multi")
        if room["host"] == user_id:
            builder.button(text="🃏 Начать игру", callback_data=f"mpstart_{table_id}")
            builder.button(text="❌ Отменить стол", callback_data=f"mpcancel_{table_id}")
    builder.button(text="🔙 К развлечениям", callback_data="fun")
    builder.adjust(1)
    return builder.as_markup()


@dp.callback_query(F.data.startswith("mpjoin_"))
async def blackjack_multi_join(callback: CallbackQuery):
    table_text = callback.data.removeprefix("mpjoin_")
    room = BLACKJACK_TABLES.get(int(table_text)) if table_text.isdigit() else None
    if not room or room["status"] != "waiting":
        await callback.answer("Этот стол уже недоступен.", show_alert=True)
        return
    uid = callback.from_user.id
    if any(player["id"] == uid for player in room["players"]):
        await callback.answer("Ты уже за этим столом.", show_alert=True)
        return
    if len(room["players"]) >= BLACKJACK_TABLE_LIMIT:
        await callback.answer("За столом уже нет мест.", show_alert=True)
        return
    user = get_user(uid)
    if not user or user[3] < room["stake"]:
        await callback.answer(f"Для входа нужно {fmt(room['stake'])}$.", show_alert=True)
        return
    if not charge_game_stake(uid, room["stake"]):
        await callback.answer("Недостаточно денег для ставки.", show_alert=True)
        return
    room["players"].append({"id": uid, "name": user[1], "stake": room["stake"], "hand": [], "stood": False, "message_id": None})
    await callback.answer("Ты присоединился к столу. Дождись начала игры.", show_alert=True)
    await safe_edit(callback, f"Стол #{int(table_text)} • игроков {len(room['players'])}/{BLACKJACK_TABLE_LIMIT}. Ожидаем, пока владелец начнёт игру.", blackjack_lobby_menu(int(table_text), uid))


@dp.callback_query(F.data.startswith("mpcancel_"))
async def blackjack_multi_cancel(callback: CallbackQuery):
    table_text = callback.data.removeprefix("mpcancel_")
    room = BLACKJACK_TABLES.get(int(table_text)) if table_text.isdigit() else None
    if not room or room["status"] != "waiting" or room["host"] != callback.from_user.id:
        await callback.answer("Стол нельзя отменить.", show_alert=True)
        return
    for player in room["players"]:
        refund_game_stake(player["id"], player["stake"])
        if player["id"] != callback.from_user.id:
            try:
                await callback.bot.send_message(player["id"], f"Стол #{table_text} отменён. Ставка {fmt(player['stake'])}$ возвращена.")
            except Exception:
                pass
    del BLACKJACK_TABLES[int(table_text)]
    await callback.answer("Стол отменён, ставки возвращены.", show_alert=True)
    await safe_edit(callback, "Стол отменён. Все ставки возвращены.", multiplayer_tables_menu())

@dp.callback_query(F.data.startswith("mpstart_"))
async def blackjack_multi_start(callback: CallbackQuery):
    table_text = callback.data.removeprefix("mpstart_")
    room = BLACKJACK_TABLES.get(int(table_text)) if table_text.isdigit() else None
    if not room or room["status"] != "waiting" or room["host"] != callback.from_user.id:
        await callback.answer("Стол нельзя запустить.", show_alert=True)
        return
    deck = blackjack_deck()
    room["deck"] = deck
    room["dealer"] = [deck.pop(), deck.pop()]
    for player in room["players"]:
        player["hand"] = [deck.pop(), deck.pop()]
        player["stood"] = blackjack_points(player["hand"]) == 21
    room["status"] = "playing"
    await callback.answer("Игра началась!")
    await blackjack_multi_update(callback.bot, int(table_text))


async def blackjack_multi_deliver(bot: Bot, player: dict, text: str, markup=None):
    message_id = player.get("message_id")
    if message_id:
        try:
            await bot.edit_message_text(text, chat_id=player["id"], message_id=message_id, reply_markup=markup, parse_mode="HTML")
            return
        except Exception:
            pass
    try:
        sent = await bot.send_message(player["id"], text, reply_markup=markup, parse_mode="HTML")
        player["message_id"] = sent.message_id
    except Exception:
        pass


async def blackjack_multi_update(bot: Bot, table_id: int):
    room = BLACKJACK_TABLES.get(table_id)
    if not room:
        return
    if all(player["stood"] for player in room["players"]):
        while blackjack_points(room["dealer"]) < 17 and room["deck"]:
            room["dealer"].append(room["deck"].pop())
        dealer_points = blackjack_points(room["dealer"])
        dealer_text = ", ".join(map(card_label, room["dealer"]))
        for player in room["players"]:
            points = blackjack_points(player["hand"])
            if points > 21:
                outcome, prize = "перебор — проигрыш", 0
            elif dealer_points > 21 or points > dealer_points:
                outcome, prize = "победа", player["stake"] * 2
            elif points == dealer_points:
                outcome, prize = "ничья — ставка возвращена", player["stake"]
            else:
                outcome, prize = "проигрыш", 0
            if prize:
                update_balance(player["id"], prize)
            final_balance = get_user(player["id"])
            final_text = (
                f"🃏 <b>Стол #{table_id} завершён</b>\nТвои карты: {', '.join(map(card_label, player['hand']))} — {points}\n"
                f"Дилер: {dealer_text} — {dealer_points}\nИтог: <b>{outcome}</b>\n"
                f"Баланс: {fmt(final_balance[3] if final_balance else 0)}$"
            )
            await blackjack_multi_deliver(bot, player, final_text)
        del BLACKJACK_TABLES[table_id]
        return

    dealer_up = card_label(room["dealer"][0])
    for player in room["players"]:
        builder = InlineKeyboardBuilder()
        if not player["stood"]:
            builder.button(text="➕ Ещё карту", callback_data=f"mphit_{table_id}")
            builder.button(text="✋ Хватит", callback_data=f"mpstand_{table_id}")
            builder.adjust(1)
        own_turn = "Твой ход." if not player["stood"] else "Ты остановился, ждём остальных."
        text = (
            f"👥 <b>Блэкджек за столом #{table_id}</b>\nТвои карты: {', '.join(map(card_label, player['hand']))} — <b>{blackjack_points(player['hand'])}</b>\n"
            f"Дилер: {dealer_up}, ❔\nИгроков за столом: {len(room['players'])}. {own_turn}"
        )
        await blackjack_multi_deliver(bot, player, text, builder.as_markup())

@dp.callback_query(F.data.startswith("mphit_"))
async def blackjack_multi_hit(callback: CallbackQuery):
    table_text = callback.data.removeprefix("mphit_")
    room = BLACKJACK_TABLES.get(int(table_text)) if table_text.isdigit() else None
    player = next((p for p in room["players"] if p["id"] == callback.from_user.id), None) if room else None
    if not room or room["status"] != "playing" or not player or player["stood"]:
        await callback.answer("Сейчас нельзя взять карту.", show_alert=True)
        return
    if not room["deck"]:
        await callback.answer("В колоде больше нет карт. Нажми «Хватит».", show_alert=True)
        return
    player["hand"].append(room["deck"].pop())
    if blackjack_points(player["hand"]) >= 21:
        player["stood"] = True
    await callback.answer("Перебор! Ты остановлен." if blackjack_points(player["hand"]) > 21 else "Карта добавлена.")
    await blackjack_multi_update(callback.bot, int(table_text))


@dp.callback_query(F.data.startswith("mpstand_"))
async def blackjack_multi_stand(callback: CallbackQuery):
    table_text = callback.data.removeprefix("mpstand_")
    room = BLACKJACK_TABLES.get(int(table_text)) if table_text.isdigit() else None
    player = next((p for p in room["players"] if p["id"] == callback.from_user.id), None) if room else None
    if not room or room["status"] != "playing" or not player or player["stood"]:
        await callback.answer("Сейчас нельзя завершить ход.", show_alert=True)
        return
    player["stood"] = True
    await callback.answer("Ты остановился. Ждём остальных игроков.")
    await blackjack_multi_update(callback.bot, int(table_text))

@dp.callback_query(F.data.startswith("minigame_"))
async def minigame_menu(callback: CallbackQuery):
    game = callback.data.removeprefix("minigame_")
    names = {"blackjack": "🃏 Блэкджек", "dice": "🎲 Кости", "durak": "🂡 Дурак с ботом"}
    if game not in names:
        await callback.answer("Игра не найдена.", show_alert=True)
        return
    await safe_edit(callback, f"{names[game]}\nВыбери ставку:", minigame_stakes_menu(game))
    await callback.answer()


def card_label(card: str) -> str:
    rank, suit = card.split("|")
    return f"{rank}{suit}"


def blackjack_points(hand: list[str]) -> int:
    total = 0
    aces = 0
    for card in hand:
        rank = card.split("|")[0]
        if rank == "A":
            total += 11
            aces += 1
        elif rank in {"J", "Q", "K"}:
            total += 10
        else:
            total += int(rank)
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total


def blackjack_deck() -> list[str]:
    deck = [f"{rank}|{suit}" for rank in BJ_RANKS for suit in CARD_SUITS]
    random.shuffle(deck)
    return deck


async def blackjack_show(callback: CallbackQuery, state: FSMContext, reveal_dealer: bool = False):
    data = await state.get_data()
    hand = data["bj_hand"]
    dealer = data["bj_dealer"]
    stake = data["bj_stake"]
    dealer_text = ", ".join(map(card_label, dealer)) if reveal_dealer else f"{card_label(dealer[0])}, ❔"
    body = (
        f"🃏 <b>Блэкджек</b> • ставка {fmt(stake)}$\n"
        f"Твои карты: {', '.join(map(card_label, hand))} — <b>{blackjack_points(hand)}</b>\n"
        f"Дилер: {dealer_text}"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Ещё карту", callback_data="bj_hit")
    builder.button(text="✋ Хватит", callback_data="bj_stand")
    builder.adjust(1)
    if isinstance(callback, Message):
        await callback.answer(body, reply_markup=builder.as_markup(), parse_mode="HTML")
    else:
        await safe_edit(callback, body, builder.as_markup())


async def blackjack_finish(callback: CallbackQuery, state: FSMContext, outcome: str, dealer: list[str] | None = None):
    data = await state.get_data()
    hand = data["bj_hand"]
    dealer = dealer or data["bj_dealer"]
    stake = data["bj_stake"]
    player_points, dealer_points = blackjack_points(hand), blackjack_points(dealer)
    if outcome == "win":
        update_balance(callback.from_user.id, stake * 2)
        result = f"🏆 Ты выиграл {fmt(stake)}$!"
    elif outcome == "push":
        refund_game_stake(callback.from_user.id, stake)
        result = "🤝 Ничья: ставка возвращена."
    else:
        result = f"💥 Ты проиграл {fmt(stake)}$."
    await state.clear()
    await safe_edit(
        callback,
        f"🃏 <b>Блэкджек — результат</b>\nТвои карты: {', '.join(map(card_label, hand))} — {player_points}\n"
        f"Дилер: {', '.join(map(card_label, dealer))} — {dealer_points}\n\n{result}",
        fun_menu(),
    )
    await callback.answer()


async def minigame_start(callback: CallbackQuery, game: str, stake: int, state: FSMContext):
    active_state = await state.get_state()
    if active_state in {MiniGameStates.waiting_stake.state, MiniGameStates.blackjack.state, MiniGameStates.durak.state}:
        await callback.answer("Сначала заверши текущую партию.", show_alert=True)
        return
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала зарегистрируйся через /start.", show_alert=True)
        return
    if stake <= 0:
        await callback.answer("Недопустимая ставка.", show_alert=True)
        return
    if user[3] < stake:
        await callback.answer(f"Недостаточно денег. Баланс: {fmt(user[3])}$", show_alert=True)
        return
    if not charge_game_stake(callback.from_user.id, stake):
        await callback.answer("Недостаточно денег.", show_alert=True)
        return

    if game == "dice":
        player_roll, bot_roll = random.randint(1, 6), random.randint(1, 6)
        if player_roll > bot_roll:
            update_balance(callback.from_user.id, stake * 2)
            result = f"🏆 Победа! Выигрыш: {fmt(stake)}$."
        elif player_roll == bot_roll:
            refund_game_stake(callback.from_user.id, stake)
            result = "🤝 Ничья: ставка возвращена."
        else:
            result = f"💥 Ты проиграл {fmt(stake)}$."
        new_balance = get_user(callback.from_user.id)[3]
        await safe_edit(callback, f"🎲 <b>Кости</b> • ставка {fmt(stake)}$\nТвой бросок: <b>{player_roll}</b>\nБросок бота: <b>{bot_roll}</b>\n\n{result}\nБаланс: {fmt(new_balance)}$", fun_menu())
        await callback.answer()
        return

    if game == "blackjack":
        deck = blackjack_deck()
        hand, dealer = [deck.pop(), deck.pop()], [deck.pop(), deck.pop()]
        await state.set_state(MiniGameStates.blackjack)
        await state.update_data(bj_stake=stake, bj_hand=hand, bj_dealer=dealer, bj_deck=deck)
        if blackjack_points(hand) == 21:
            outcome = "push" if blackjack_points(dealer) == 21 else "win"
            await blackjack_finish(callback, state, outcome)
        else:
            await blackjack_show(callback, state)
            await callback.answer()
        return

    if game == "durak":
        deck = [f"{rank}|{suit}" for suit in DURAK_SUITS for rank in DURAK_RANKS]
        random.shuffle(deck)
        player_hand = [deck.pop() for _ in range(6)]
        bot_hand = [deck.pop() for _ in range(6)]
        trump = deck[-1].split("|")[1]
        player_starts = random.choice([True, False])
        turn = "player_attack" if player_starts else "bot_attack"
        await state.set_state(MiniGameStates.durak)
        await state.update_data(dk_stake=stake, dk_player=player_hand, dk_bot=bot_hand, dk_deck=deck, dk_trump=trump, dk_turn=turn, dk_incoming=None)
        if turn == "bot_attack":
            await durak_bot_attack(state)
        await durak_show(callback, state)
        await callback.answer()
        return

    update_balance(callback.from_user.id, stake)
    await callback.answer("Игра не найдена.", show_alert=True)


@dp.callback_query(F.data.startswith("mgall_"))
async def minigame_all_balance(callback: CallbackQuery, state: FSMContext):
    game = callback.data.removeprefix("mgall_")
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала зарегистрируйся через /start.", show_alert=True)
        return
    await minigame_start(callback, game, user[3], state)


@dp.callback_query(F.data.startswith("mgcustom_"))
async def minigame_custom_start(callback: CallbackQuery, state: FSMContext):
    game = callback.data.removeprefix("mgcustom_")
    if game not in {"dice", "blackjack", "durak"}:
        await callback.answer("Игра недоступна.", show_alert=True)
        return
    await state.set_state(MiniGameStates.waiting_stake)
    await state.update_data(custom_game=game)
    await callback.message.answer("Введи целую сумму ставки:")
    await callback.answer()


@dp.message(MiniGameStates.waiting_stake)
async def minigame_custom_amount(message: Message, state: FSMContext):
    raw_amount = (message.text or "").strip()
    if not raw_amount.isdigit() or int(raw_amount) <= 0:
        await message.answer("Введи положительную сумму целым числом.")
        return
    amount = int(raw_amount)
    user = get_user(message.from_user.id)
    if not user or user[3] < amount:
        await state.clear()
        await message.answer("Недостаточно средств для ставки.", reply_markup=fun_menu())
        return
    game = (await state.get_data()).get("custom_game")
    if not charge_game_stake(message.from_user.id, amount):
        await state.clear()
        await message.answer("Недостаточно средств для ставки.", reply_markup=fun_menu())
        return
    if game == "dice":
        a, b = random.randint(1, 6), random.randint(1, 6)
        if a > b:
            update_balance(message.from_user.id, amount * 2)
            result = f"🏆 Победа! Выплата {fmt(amount * 2)}$."
        elif a == b:
            refund_game_stake(message.from_user.id, amount)
            result = "🤝 Ничья: ставка возвращена."
        else:
            result = f"💥 Проигрыш ставки {fmt(amount)}$."
        await state.clear()
        await message.answer(f"🎲 <b>Кости</b>\nТвой бросок: {a}, бросок бота: {b}.\n{result}", reply_markup=fun_menu(), parse_mode="HTML")
        return
    if game == "blackjack":
        deck = blackjack_deck()
        hand, dealer = [deck.pop(), deck.pop()], [deck.pop(), deck.pop()]
        await state.set_state(MiniGameStates.blackjack)
        await state.update_data(bj_stake=amount, bj_hand=hand, bj_dealer=dealer, bj_deck=deck)
        await blackjack_show(message, state)
        return
    if game == "durak":
        deck = [f"{rank}|{suit}" for suit in DURAK_SUITS for rank in DURAK_RANKS]
        random.shuffle(deck)
        player_hand, bot_hand = [deck.pop() for _ in range(6)], [deck.pop() for _ in range(6)]
        turn = "player_attack" if random.choice([True, False]) else "bot_attack"
        await state.set_state(MiniGameStates.durak)
        await state.update_data(dk_stake=amount, dk_player=player_hand, dk_bot=bot_hand, dk_deck=deck, dk_trump=deck[-1].split("|")[1], dk_turn=turn, dk_incoming=None)
        if turn == "bot_attack":
            await durak_bot_attack(state)
        await durak_show(message, state)

@dp.callback_query(F.data.startswith("mgstart_"))
async def minigame_start_callback(callback: CallbackQuery, state: FSMContext):
    parts = callback.data.split("_")
    if len(parts) != 3 or not parts[2].isdigit():
        await callback.answer("Ошибка ставки.", show_alert=True)
        return
    await minigame_start(callback, parts[1], int(parts[2]), state)


@dp.callback_query(F.data == "bj_hit")
async def blackjack_hit(callback: CallbackQuery, state: FSMContext):
    if await state.get_state() != MiniGameStates.blackjack.state:
        await callback.answer("Эта партия уже завершена.", show_alert=True)
        return
    data = await state.get_data()
    deck, hand = data["bj_deck"], data["bj_hand"]
    hand.append(deck.pop())
    await state.update_data(bj_deck=deck, bj_hand=hand)
    points = blackjack_points(hand)
    if points > 21:
        await blackjack_finish(callback, state, "loss")
    else:
        await blackjack_show(callback, state)
        await callback.answer()


@dp.callback_query(F.data == "bj_stand")
async def blackjack_stand(callback: CallbackQuery, state: FSMContext):
    if await state.get_state() != MiniGameStates.blackjack.state:
        await callback.answer("Эта партия уже завершена.", show_alert=True)
        return
    data = await state.get_data()
    deck, dealer = data["bj_deck"], data["bj_dealer"]
    while blackjack_points(dealer) < 17 and deck:
        dealer.append(deck.pop())
    player_points, dealer_points = blackjack_points(data["bj_hand"]), blackjack_points(dealer)
    outcome = "win" if dealer_points > 21 or player_points > dealer_points else "push" if player_points == dealer_points else "loss"
    await blackjack_finish(callback, state, outcome, dealer)


def durak_value(card: str) -> int:
    return DURAK_RANKS.index(card.split("|")[0])


def durak_beats(defense: str, attack: str, trump: str) -> bool:
    attack_rank, attack_suit = attack.split("|")
    defense_rank, defense_suit = defense.split("|")
    if defense_suit == attack_suit:
        return durak_value(defense) > durak_value(attack)
    return defense_suit == trump and attack_suit != trump


def durak_draw(data: dict):
    for key in ("dk_player", "dk_bot"):
        hand = data[key]
        while len(hand) < 6 and data["dk_deck"]:
            hand.append(data["dk_deck"].pop())


def durak_outcome(data: dict):
    if data["dk_deck"]:
        return None
    player_empty, bot_empty = not data["dk_player"], not data["dk_bot"]
    if player_empty and bot_empty:
        return "push"
    if player_empty:
        return "win"
    if bot_empty:
        return "loss"
    return None


async def durak_finish(callback: CallbackQuery, state: FSMContext, outcome: str):
    data = await state.get_data()
    stake = data["dk_stake"]
    if outcome == "win":
        update_balance(callback.from_user.id, stake * 2)
        result = f"🏆 Ты вышел из игры первым и выиграл {fmt(stake)}$!"
    elif outcome == "push":
        refund_game_stake(callback.from_user.id, stake)
        result = "🤝 Ничья: ставка возвращена."
    else:
        result = f"💥 Бот опустошил руку первым. Ты проиграл {fmt(stake)}$."
    await state.clear()
    await safe_edit(callback, f"🂡 <b>Дурак — результат</b>\n{result}", fun_menu())


async def durak_bot_attack(state: FSMContext):
    data = await state.get_data()
    if not data["dk_bot"]:
        return
    card = min(data["dk_bot"], key=durak_value)
    data["dk_bot"].remove(card)
    data["dk_incoming"] = card
    data["dk_turn"] = "player_defend"
    await state.update_data(**data)


async def durak_show(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    outcome = durak_outcome(data)
    if outcome:
        await durak_finish(callback, state, outcome)
        return
    hand = data["dk_player"]
    trump = SUIT_VIEW[data["dk_trump"]]
    builder = InlineKeyboardBuilder()
    if data["dk_turn"] == "player_attack":
        body = f"🂡 <b>Дурак против бота</b>\nУпрощённый ход: одна карта за атаку. Выбери карту. Козырь: {trump}\nРука: " + ", ".join(card_label(card).replace("S", "♠").replace("H", "♥").replace("D", "♦").replace("C", "♣") for card in hand)
        for i, card in enumerate(hand):
            label = card.replace("|S", "♠").replace("|H", "♥").replace("|D", "♦").replace("|C", "♣")
            builder.button(text=f"Атаковать {label}", callback_data=f"du_attack_{i}")
    else:
        incoming = data["dk_incoming"]
        incoming_label = incoming.replace("|S", "♠").replace("|H", "♥").replace("|D", "♦").replace("|C", "♣")
        body = f"🂡 <b>Дурак против бота</b>\nБот атакует картой <b>{incoming_label}</b>. Козырь: {trump}\nВыбери карту, чтобы покрыть, или возьми карту."
        for i, card in enumerate(hand):
            if durak_beats(card, incoming, data["dk_trump"]):
                label = card.replace("|S", "♠").replace("|H", "♥").replace("|D", "♦").replace("|C", "♣")
                builder.button(text=f"Покрыть {label}", callback_data=f"du_defend_{i}")
        builder.button(text="Взять карту", callback_data="du_take")
    builder.button(text="🔚 Выйти", callback_data="du_quit")
    builder.adjust(1)
    if isinstance(callback, Message):
        await callback.answer(body, reply_markup=builder.as_markup(), parse_mode="HTML")
    else:
        await safe_edit(callback, body, builder.as_markup())


@dp.callback_query(F.data.startswith("du_attack_"))
async def durak_attack(callback: CallbackQuery, state: FSMContext):
    if await state.get_state() != MiniGameStates.durak.state:
        await callback.answer("Партия уже завершена.", show_alert=True)
        return
    data = await state.get_data()
    if data["dk_turn"] != "player_attack":
        await callback.answer("Сейчас не твой ход.", show_alert=True)
        return
    index = int(callback.data.removeprefix("du_attack_"))
    hand = data["dk_player"]
    if index >= len(hand):
        await callback.answer("Эта карта уже недоступна.", show_alert=True)
        return
    attack = hand.pop(index)
    candidates = [card for card in data["dk_bot"] if durak_beats(card, attack, data["dk_trump"])]
    if candidates:
        defense = min(candidates, key=durak_value)
        data["dk_bot"].remove(defense)
        data["dk_turn"] = "bot_attack"
    else:
        data["dk_bot"].append(attack)
        data["dk_turn"] = "player_attack"
    durak_draw(data)
    await state.update_data(**data)
    outcome = durak_outcome(data)
    if not outcome and data["dk_turn"] == "bot_attack":
        await durak_bot_attack(state)
    await durak_show(callback, state)
    await callback.answer()


@dp.callback_query(F.data.startswith("du_defend_"))
async def durak_defend(callback: CallbackQuery, state: FSMContext):
    if await state.get_state() != MiniGameStates.durak.state:
        await callback.answer("Партия уже завершена.", show_alert=True)
        return
    data = await state.get_data()
    if data["dk_turn"] != "player_defend":
        await callback.answer("Сейчас не твой ход.", show_alert=True)
        return
    index = int(callback.data.removeprefix("du_defend_"))
    hand, incoming = data["dk_player"], data["dk_incoming"]
    if index >= len(hand) or not durak_beats(hand[index], incoming, data["dk_trump"]):
        await callback.answer("Этой картой нельзя покрыть.", show_alert=True)
        return
    hand.pop(index)
    data["dk_incoming"] = None
    data["dk_turn"] = "player_attack"
    durak_draw(data)
    await state.update_data(**data)
    await durak_show(callback, state)
    await callback.answer()


@dp.callback_query(F.data == "du_take")
async def durak_take(callback: CallbackQuery, state: FSMContext):
    if await state.get_state() != MiniGameStates.durak.state:
        await callback.answer("Партия уже завершена.", show_alert=True)
        return
    data = await state.get_data()
    if data["dk_turn"] != "player_defend":
        await callback.answer("Сейчас нельзя брать карту.", show_alert=True)
        return
    data["dk_player"].append(data["dk_incoming"])
    data["dk_incoming"] = None
    data["dk_turn"] = "bot_attack"
    durak_draw(data)
    await state.update_data(**data)
    outcome = durak_outcome(data)
    if not outcome:
        await durak_bot_attack(state)
    await durak_show(callback, state)
    await callback.answer()


@dp.callback_query(F.data == "du_quit")
async def durak_quit(callback: CallbackQuery, state: FSMContext):
    if await state.get_state() == MiniGameStates.durak.state:
        data = await state.get_data()
        refund_game_stake(callback.from_user.id, data.get("dk_stake", 0))
        await state.clear()
        await safe_edit(callback, "Партия в дурака отменена. Ставка возвращена.", fun_menu())
    await callback.answer()


# ---------- ДУРАК МЕЖДУ ИГРОКАМИ ----------
DURAK_TABLES = {}
DURAK_TABLE_SEQ = 0


def durak_multi_menu():
    builder = InlineKeyboardBuilder()
    for table_id, room in DURAK_TABLES.items():
        if room["status"] == "waiting" and len(room["players"]) < 5:
            builder.button(text=f"Стол #{table_id} • {html.escape(room['players'][0]['name'])} • {fmt(room['stake'])}$ • {len(room['players'])}/5", callback_data=f"dmpjoin_{table_id}")
    for stake in MINIGAME_STAKES:
        builder.button(text=f"➕ Создать стол • {fmt(stake)}$", callback_data=f"dmpcreate_{stake}")
    builder.button(text="➕ Создать стол • весь баланс", callback_data="dmpcreate_all")
    builder.button(text="🔄 Обновить", callback_data="durak_multi")
    builder.button(text="🔙 Назад", callback_data="fun")
    builder.adjust(1)
    return builder.as_markup()


@dp.callback_query(F.data == "durak_multi")
async def durak_multi_menu(callback: CallbackQuery):
    await safe_edit(callback, "👥 <b>Дурак до 5 игроков</b>\nСоздай стол или подключись к открытому. Победитель получает общий банк ставок.", durak_multi_menu())
    await callback.answer()


@dp.callback_query(F.data.startswith("dmpcreate_"))
async def durak_multi_create(callback: CallbackQuery):
    global DURAK_TABLE_SEQ
    raw_stake = callback.data.removeprefix("dmpcreate_")
    if not raw_stake.isdigit() or int(raw_stake) not in MINIGAME_STAKES:
        await callback.answer("Недопустимая ставка.", show_alert=True)
        return
    stake = int(raw_stake)
    user = get_user(callback.from_user.id)
    if not user or user[3] < stake:
        await callback.answer("Недостаточно денег для этой ставки.", show_alert=True)
        return
    if not charge_game_stake(callback.from_user.id, stake):
        await callback.answer("Недостаточно денег.", show_alert=True)
        return
    DURAK_TABLE_SEQ += 1
    table_id = DURAK_TABLE_SEQ
    DURAK_TABLES[table_id] = {
        "host": callback.from_user.id,
        "stake": stake,
        "status": "waiting",
        "players": [{"id": callback.from_user.id, "name": user[1], "hand": [], "message_id": None}],
        "deck": [],
        "trump": None,
        "attacker": None,
        "phase": "attack",
        "incoming": None,
    }
    builder = InlineKeyboardBuilder()
    builder.button(text="🔄 Обновить", callback_data="durak_multi")
    builder.button(text="▶️ Начать, когда соперник зайдёт", callback_data=f"dmpstart_{table_id}")
    builder.button(text="❌ Отменить и вернуть ставку", callback_data=f"dmpcancel_{table_id}")
    builder.adjust(1)
    await safe_edit(callback, f"Стол #{table_id} создан. Ждём соперника. Ставка {fmt(stake)}$ внесена.", builder.as_markup())
    await callback.answer()


@dp.callback_query(F.data.startswith("dmpjoin_"))
async def durak_multi_join(callback: CallbackQuery):
    raw_id = callback.data.removeprefix("dmpjoin_")
    room = DURAK_TABLES.get(int(raw_id)) if raw_id.isdigit() else None
    if not room or room["status"] != "waiting":
        await callback.answer("Стол уже недоступен.", show_alert=True)
        return
    uid = callback.from_user.id
    if room["host"] == uid:
        await callback.answer("Ты уже создал этот стол.", show_alert=True)
        return
    user = get_user(uid)
    if len(room["players"]) >= 5:
        await callback.answer("За столом уже 5 игроков.", show_alert=True)
        return
    if not user or user[3] < room["stake"]:
        await callback.answer(f"Для входа нужно {fmt(room['stake'])}$.", show_alert=True)
        return
    if not charge_game_stake(uid, room["stake"]):
        await callback.answer("Недостаточно денег для ставки.", show_alert=True)
        return
    room["players"].append({"id": uid, "name": user[1], "hand": [], "message_id": None})
    await callback.answer("Ты присоединился. Владелец стола может начать игру.", show_alert=True)
    await safe_edit(callback, f"Ты присоединился к столу #{raw_id}. Ожидай начала игры.", durak_multi_menu())


@dp.callback_query(F.data.startswith("dmpcancel_"))
async def durak_multi_cancel(callback: CallbackQuery):
    raw_id = callback.data.removeprefix("dmpcancel_")
    room = DURAK_TABLES.get(int(raw_id)) if raw_id.isdigit() else None
    if not room or room["status"] != "waiting" or room["host"] != callback.from_user.id:
        await callback.answer("Стол нельзя отменить.", show_alert=True)
        return
    for player in room["players"]:
        refund_game_stake(player["id"], room["stake"])
    del DURAK_TABLES[int(raw_id)]
    await callback.answer("Стол отменён, ставка возвращена.", show_alert=True)
    await safe_edit(callback, "Стол отменён. Ставка возвращена.", durak_multi_menu())


@dp.callback_query(F.data.startswith("dmpstart_"))
async def durak_multi_start(callback: CallbackQuery):
    raw_id = callback.data.removeprefix("dmpstart_")
    room = DURAK_TABLES.get(int(raw_id)) if raw_id.isdigit() else None
    if not room or room["host"] != callback.from_user.id or room["status"] != "waiting":
        await callback.answer("Стол нельзя запустить.", show_alert=True)
        return
    if len(room["players"]) < 2:
        await callback.answer("Подожди, пока присоединится хотя бы ещё один игрок.", show_alert=True)
        return
    deck = [f"{rank}|{suit}" for suit in DURAK_SUITS for rank in DURAK_RANKS]
    random.shuffle(deck)
    for player in room["players"]:
        player["hand"] = [deck.pop() for _ in range(6)]
    room["deck"] = deck
    room["trump"] = deck[-1].split("|")[1]
    room["attacker"] = random.choice([p["id"] for p in room["players"]])
    attacker_index = next(i for i, p in enumerate(room["players"]) if p["id"] == room["attacker"])
    room["defender"] = room["players"][(attacker_index + 1) % len(room["players"])]["id"]
    room["phase"] = "attack"
    room["status"] = "playing"
    await callback.answer("Игра началась!")
    await durak_multi_update(callback.bot, int(raw_id))


def durak_multi_draw(room: dict):
    players = room["players"]
    start = next(i for i, p in enumerate(players) if p["id"] == room["attacker"])
    for player in players[start:] + players[:start]:
        while len(player["hand"]) < 6 and room["deck"]:
            player["hand"].append(room["deck"].pop())


def durak_multi_outcome(room: dict):
    if room["deck"]:
        return None
    empty = [player for player in room["players"] if not player["hand"]]
    if len(empty) == len(room["players"]):
        return "draw"
    if len(empty) == len(room["players"]) - 1:
        return next(p["id"] for p in room["players"] if p not in empty)
    return None


async def durak_multi_update(bot: Bot, table_id: int):
    room = DURAK_TABLES.get(table_id)
    if not room:
        return
    outcome = durak_multi_outcome(room)
    if outcome:
        if outcome == "draw":
            for player in room["players"]:
                update_balance(player["id"], room["stake"])
        else:
            winner = next(p for p in room["players"] if p["id"] == outcome)
            update_balance(winner["id"], room["stake"] * len(room["players"]))
        for player in room["players"]:
            is_winner = outcome == player["id"]
            result = "Ничья, ставки возвращены." if outcome == "draw" else ("Ты вышел из игры первым и забрал банк!" if is_winner else "У тебя остались карты — ты дурак.")
            user = get_user(player["id"])
            await blackjack_multi_deliver(bot, player, f"🂡 <b>Дурак, стол #{table_id} завершён</b>\n{result}\nБаланс: {fmt(user[3] if user else 0)}$")
        del DURAK_TABLES[table_id]
        return

    attacker = next(p for p in room["players"] if p["id"] == room["attacker"])
    defender = next(p for p in room["players"] if p["id"] == room["defender"])
    for player in room["players"]:
        builder = InlineKeyboardBuilder()
        if room["phase"] == "attack" and player["id"] == room["attacker"]:
            body = f"Твой ход атаковать. Козырь: {SUIT_VIEW[room['trump']]}.\nТвои карты: " + ", ".join(card.replace("|S", "♠").replace("|H", "♥").replace("|D", "♦").replace("|C", "♣") for card in player["hand"])
            for i, card in enumerate(player["hand"]):
                label = card.replace("|S", "♠").replace("|H", "♥").replace("|D", "♦").replace("|C", "♣")
                builder.button(text=f"Атаковать {label}", callback_data=f"dmpattack_{table_id}_{i}")
        elif room["phase"] == "defend" and player["id"] == defender["id"]:
            incoming = room["incoming"]
            label = incoming.replace("|S", "♠").replace("|H", "♥").replace("|D", "♦").replace("|C", "♣")
            body = f"{html.escape(attacker['name'])} атакует картой {label}. Козырь: {SUIT_VIEW[room['trump']]}.\nТвои карты: " + ", ".join(card.replace("|S", "♠").replace("|H", "♥").replace("|D", "♦").replace("|C", "♣") for card in player["hand"])
            for i, card in enumerate(player["hand"]):
                if durak_beats(card, incoming, room["trump"]):
                    card_label_text = card.replace("|S", "♠").replace("|H", "♥").replace("|D", "♦").replace("|C", "♣")
                    builder.button(text=f"Покрыть {card_label_text}", callback_data=f"dmpdefend_{table_id}_{i}")
            builder.button(text="Взять карту", callback_data=f"dmptake_{table_id}")
        else:
            body = f"🂡 <b>Дурак, стол #{table_id}</b>\nИгроков: {len(room['players'])}. Твоя рука: {len(player['hand'])} карт.\n"
            if room["phase"] == "attack":
                body += "Соперник выбирает атаку."
            else:
                body += "Соперник решает, чем покрыть карту или брать её."
        builder.adjust(1)
        text = f"🂡 <b>Дурак, стол #{table_id}</b>\n{body}"
        await blackjack_multi_deliver(bot, player, text, builder.as_markup())


@dp.callback_query(F.data.startswith("dmpattack_"))
async def durak_multi_attack(callback: CallbackQuery):
    parts = callback.data.split("_")
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        await callback.answer("Некорректная карта.", show_alert=True)
        return
    table_id, index = int(parts[1]), int(parts[2])
    room = DURAK_TABLES.get(table_id)
    player = next((p for p in room["players"] if p["id"] == callback.from_user.id), None) if room else None
    if not room or room["status"] != "playing" or not player or room["attacker"] != callback.from_user.id or room["phase"] != "attack" or index >= len(player["hand"]):
        await callback.answer("Сейчас нельзя атаковать.", show_alert=True)
        return
    room["incoming"] = player["hand"].pop(index)
    attacker_index = next(i for i, p in enumerate(room["players"]) if p["id"] == room["attacker"])
    room["defender"] = room["players"][(attacker_index + 1) % len(room["players"])]["id"]
    room["phase"] = "defend"
    await callback.answer()
    await durak_multi_update(callback.bot, table_id)


@dp.callback_query(F.data.startswith("dmpdefend_"))
async def durak_multi_defend(callback: CallbackQuery):
    parts = callback.data.split("_")
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        await callback.answer("Некорректная карта.", show_alert=True)
        return
    table_id, index = int(parts[1]), int(parts[2])
    room = DURAK_TABLES.get(table_id)
    player = next((p for p in room["players"] if p["id"] == callback.from_user.id), None) if room else None
    if not room or room["status"] != "playing" or not player or room["defender"] != callback.from_user.id or room["phase"] != "defend" or index >= len(player["hand"]):
        await callback.answer("Сейчас нельзя покрыть.", show_alert=True)
        return
    card = player["hand"][index]
    if not durak_beats(card, room["incoming"], room["trump"]):
        await callback.answer("Этой картой нельзя покрыть.", show_alert=True)
        return
    player["hand"].pop(index)
    room["incoming"] = None
    room["attacker"] = player["id"]
    next_index = (next(i for i, p in enumerate(room["players"]) if p["id"] == player["id"]) + 1) % len(room["players"])
    room["defender"] = room["players"][next_index]["id"]
    room["phase"] = "attack"
    durak_multi_draw(room)
    await callback.answer()
    await durak_multi_update(callback.bot, table_id)


@dp.callback_query(F.data.startswith("dmptake_"))
async def durak_multi_take(callback: CallbackQuery):
    raw_id = callback.data.removeprefix("dmptake_")
    room = DURAK_TABLES.get(int(raw_id)) if raw_id.isdigit() else None
    player = next((p for p in room["players"] if p["id"] == callback.from_user.id), None) if room else None
    if not room or room["status"] != "playing" or not player or room["defender"] != callback.from_user.id or room["phase"] != "defend":
        await callback.answer("Сейчас нельзя взять карту.", show_alert=True)
        return
    player["hand"].append(room["incoming"])
    room["incoming"] = None
    current_index = next(i for i, p in enumerate(room["players"]) if p["id"] == player["id"])
    room["defender"] = room["players"][(current_index + 1) % len(room["players"])]["id"]
    room["phase"] = "attack"
    durak_multi_draw(room)
    await callback.answer()
    await durak_multi_update(callback.bot, int(raw_id))


# ---------- РАЗВЛЕЧЕНИЯ И ГОНКИ ----------
def fun_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="🎰 Депнуть деньги", callback_data="deposit")
    builder.button(text="🏁 Гонки суперкаров", callback_data="races")
    builder.button(text="🤖 Заезд с ботом", callback_data="rbot")
    builder.button(text="🌑 Чёрный рынок", callback_data="blackmarket")
    builder.button(text="🃏 Блэкджек с ботом", callback_data="minigame_blackjack")
    builder.button(text="👥 Блэкджек с игроками", callback_data="blackjack_multi")
    builder.button(text="🎲 Кости", callback_data="minigame_dice")
    builder.button(text="🂡 Дурак с ботом", callback_data="minigame_durak")
    builder.button(text="👥 Дурак с игроком", callback_data="durak_multi")
    builder.button(text="🔙 Назад", callback_data="back_to_main")
    builder.adjust(1)
    return builder.as_markup()


def races_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="🆕 Создать заезд", callback_data="rcreate")
    builder.button(text="🚦 Открытые заезды", callback_data="rlist")
    builder.button(text="🔙 Назад", callback_data="fun")
    builder.adjust(1)
    return builder.as_markup()


def race_cars(user_id: int) -> list:
    return [c for c in get_user_cars(user_id, "supers") if c[6] is None]


def race_car_buttons(cars: list, prefix: str, back: str):
    builder = InlineKeyboardBuilder()
    for car in cars:
        info = ALL_VEHICLES[car[2]]
        builder.button(
            text=f"{info['emoji']} {info['name']} • {speed_of(car)} км/ч",
            callback_data=f"{prefix}_{car[0]}",
        )
    builder.button(text="🔙 Назад", callback_data=back)
    builder.adjust(1)
    return builder.as_markup()


async def need_supercar(callback: CallbackQuery) -> bool:
    """True, если у игрока есть суперкар для заезда; иначе показывает подсказку."""
    if not get_user(callback.from_user.id):
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return False
    if not race_cars(callback.from_user.id):
        await callback.answer(
            "🏁 В гонках участвуют только суперкары. Купите свободный суперкар: "
            "Салоны → Суперкары.",
            show_alert=True,
        )
        return False
    return True


@dp.callback_query(F.data == "fun")
async def fun_callback(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return
    await safe_edit(
        callback,
        f"🎉 <b>Развлечения</b>\n💰 Баланс: <b>{fmt(user[3])}$</b>\n\nВыберите:",
        fun_menu(),
    )
    await callback.answer()


@dp.callback_query(F.data == "races")
async def races_callback(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return
    await safe_edit(
        callback,
        f"🏁 <b>Гонки суперкаров</b>\n"
        f"💰 Баланс: <b>{fmt(user[3])}$</b>\n"
        f"🚦 Открытых заездов: <b>{race_count()}</b>\n\n"
        f"• Участвуют только суперкары.\n"
        f"• Заезд против игрока: ставки равны, победитель забирает банк "
        f"(комиссия {int(RACE_FEE * 100)}%). Результат зависит от скорости машины "
        f"и удачи (±{int(SPEED_JITTER * 100)}%), так что тюнинг даёт преимущество.\n"
        f"• Заезд с ботом: выплата зависит от шанса победы.",
        races_menu(),
    )
    await callback.answer()


# --- создание заезда ---
@dp.callback_query(F.data == "rcreate")
async def race_create_callback(callback: CallbackQuery):
    if not await need_supercar(callback):
        return
    if count_open_races(callback.from_user.id) >= MAX_OPEN_RACES:
        await callback.answer(
            f"У вас уже {MAX_OPEN_RACES} открытых заезда. Отмените или дождитесь соперника.",
            show_alert=True,
        )
        return
    await safe_edit(
        callback,
        "🆕 <b>Создать заезд</b>\nВыберите суперкар:",
        race_car_buttons(race_cars(callback.from_user.id), "rcar", "races"),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("rcar_"))
async def race_pick_stake_callback(callback: CallbackQuery):
    car = eligible_race_car(callback.from_user.id, int(callback.data.removeprefix("rcar_")))
    if not car:
        await callback.answer("❌ Этот суперкар недоступен для гонок.", show_alert=True)
        return
    info = ALL_VEHICLES[car[2]]
    balance = get_user(callback.from_user.id)[3]
    builder = InlineKeyboardBuilder()
    for stake in RACE_STAKES:
        builder.button(text=f"{fmt(stake)}$", callback_data=f"rstake_{car[0]}_{stake}")
    builder.button(text="🔙 Назад", callback_data="rcreate")
    builder.adjust(2)
    await safe_edit(
        callback,
        f"🆕 <b>Создать заезд</b>\n"
        f"{info['emoji']} <b>{info['name']}</b> • {speed_of(car)} км/ч\n"
        f"💰 Баланс: <b>{fmt(balance)}$</b>\n\n"
        f"Выберите ставку (она замораживается, пока вы ждёте соперника):",
        builder.as_markup(),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("rstake_"))
async def race_create_confirm_callback(callback: CallbackQuery):
    parts = callback.data.split("_")
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        await callback.answer("❌ Ошибка запроса.", show_alert=True)
        return

    car_id, stake = int(parts[1]), int(parts[2])
    status = create_race_db(callback.from_user.id, car_id, stake)
    if status == "bad":
        await callback.answer("❌ Недопустимая ставка.", show_alert=True)
        return
    if status == "no_car":
        await callback.answer("❌ Этот суперкар недоступен для гонок.", show_alert=True)
        return
    if status == "limit":
        await callback.answer(
            f"❌ Эта машина уже в заезде или у вас {MAX_OPEN_RACES} открытых заезда.",
            show_alert=True,
        )
        return
    if status == "no_money":
        balance = get_user(callback.from_user.id)[3]
        await callback.answer(
            f"❌ Недостаточно средств! Нужно {fmt(stake)}$, у тебя {fmt(balance)}$",
            show_alert=True,
        )
        return

    car = get_car(car_id)
    info = ALL_VEHICLES[car[2]]
    await safe_edit(
        callback,
        f"✅ Заезд создан!\n"
        f"{info['emoji']} <b>{info['name']}</b> • ставка <b>{fmt(stake)}$</b>\n"
        f"Ждём соперника. Пока заезд открыт, машину нельзя продать или выставить на рынок. "
        f"Отменить заезд можно в «Открытые заезды».",
        races_menu(),
    )
    await callback.answer()


# --- список заездов ---
async def render_races(callback: CallbackQuery, page: int):
    total = race_count()
    total_pages = max(1, -(-total // RACE_PAGE_SIZE))
    page = max(0, min(page, total_pages - 1))

    builder = InlineKeyboardBuilder()
    if total == 0:
        builder.button(text="🔙 Назад", callback_data="races")
        await safe_edit(
            callback,
            "🚦 <b>Открытые заезды</b>\n\nПока никто не ждёт соперника. Создайте свой заезд!",
            builder.as_markup(),
        )
        return

    lines = []
    for row in race_rows(page):
        race_id, creator_id, _, stake, key, eng, ecu, tires = row
        info = ALL_VEHICLES[key]
        creator = get_user(creator_id)
        nick = html.escape(creator[1]) if creator else "?"
        mine = " (ваш)" if creator_id == callback.from_user.id else ""
        lines.append(
            f"#{race_id} 💵 <b>{fmt(stake)}$</b> • {info['emoji']} {info['name']} • "
            f"{car_speed(key, eng, ecu, tires)} км/ч • {nick}{mine}"
        )
        builder.button(
            text=f"#{race_id} • {fmt(stake)}$ • {info['name']}",
            callback_data=f"rview_{race_id}",
        )
    if page > 0:
        builder.button(text="◀️ Пред. страница", callback_data=f"rpage_{page - 1}")
    if page < total_pages - 1:
        builder.button(text="▶️ След. страница", callback_data=f"rpage_{page + 1}")
    builder.button(text="🔙 Назад", callback_data="races")
    builder.adjust(1)
    await safe_edit(
        callback,
        f"🚦 <b>Открытые заезды</b> (страница {page + 1}/{total_pages}, сначала с меньшей ставкой)\n\n"
        + "\n".join(lines)
        + "\n\nНажмите на заезд, чтобы посмотреть и принять вызов.",
        builder.as_markup(),
    )


@dp.callback_query(F.data == "rlist")
async def race_list_callback(callback: CallbackQuery):
    if not get_user(callback.from_user.id):
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return
    await render_races(callback, 0)
    await callback.answer()


@dp.callback_query(F.data.startswith("rpage_"))
async def race_page_callback(callback: CallbackQuery):
    await render_races(callback, int(callback.data.removeprefix("rpage_")))
    await callback.answer()


@dp.callback_query(F.data.startswith("rview_"))
async def race_view_callback(callback: CallbackQuery):
    race = get_race(int(callback.data.removeprefix("rview_")))
    if not race:
        await callback.answer("❌ Заезд уже недоступен.", show_alert=True)
        await render_races(callback, 0)
        return

    race_id, creator_id, _, stake, key, eng, ecu, tires = race
    info = ALL_VEHICLES[key]
    creator = get_user(creator_id)
    nick = html.escape(creator[1]) if creator else "?"
    pot = stake * 2
    builder = InlineKeyboardBuilder()
    if creator_id == callback.from_user.id:
        builder.button(text="❌ Отменить заезд (вернуть ставку)", callback_data=f"rcancel_{race_id}")
    else:
        builder.button(text="🏁 Принять вызов", callback_data=f"rjoin_{race_id}")
    builder.button(text="🔙 К заездам", callback_data="rlist")
    builder.adjust(1)
    await safe_edit(
        callback,
        f"🏁 <b>Заезд #{race_id}</b>\n"
        f"👤 Соперник: <b>{nick}</b>\n"
        f"{info['emoji']} {info['name']} • {car_speed(key, eng, ecu, tires)} км/ч\n"
        f"💵 Ставка: <b>{fmt(stake)}$</b>   🏆 Победитель получит: "
        f"<b>{fmt(pot - int(pot * RACE_FEE))}$</b>",
        builder.as_markup(),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("rcancel_"))
async def race_cancel_callback(callback: CallbackQuery):
    refunded = cancel_race_db(callback.from_user.id, int(callback.data.removeprefix("rcancel_")))
    if refunded is None:
        await callback.answer("❌ Заезд уже недоступен.", show_alert=True)
        return
    await safe_edit(
        callback,
        f"✅ Заезд отменён, ставка <b>{fmt(refunded)}$</b> возвращена.",
        races_menu(),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("rjoin_"))
async def race_join_callback(callback: CallbackQuery):
    race = get_race(int(callback.data.removeprefix("rjoin_")))
    if not race:
        await callback.answer("❌ Заезд уже недоступен.", show_alert=True)
        await render_races(callback, 0)
        return
    if race[1] == callback.from_user.id:
        await callback.answer("Нельзя участвовать в своём заезде.", show_alert=True)
        return
    if not await need_supercar(callback):
        return

    await safe_edit(
        callback,
        f"🏁 <b>Заезд #{race[0]}</b> • ставка <b>{fmt(race[3])}$</b>\n"
        f"Выберите свой суперкар:",
        race_car_buttons(race_cars(callback.from_user.id), f"rgo_{race[0]}", f"rview_{race[0]}"),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("rgo_"))
async def race_go_callback(callback: CallbackQuery):
    parts = callback.data.split("_")
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        await callback.answer("❌ Ошибка запроса.", show_alert=True)
        return

    race_id, car_id = int(parts[1]), int(parts[2])
    status, res = join_race_db(callback.from_user.id, race_id, car_id)
    if status == "gone":
        await callback.answer("❌ Заезд уже недоступен.", show_alert=True)
        await render_races(callback, 0)
        return
    if status == "own":
        await callback.answer("Нельзя участвовать в своём заезде.", show_alert=True)
        return
    if status == "no_car":
        await callback.answer("❌ Этот суперкар недоступен для гонок.", show_alert=True)
        return
    if status == "invalid":
        await callback.answer("❌ У соперника пропала машина, заезд отменён.", show_alert=True)
        await render_races(callback, 0)
        return
    if status == "no_money":
        balance = get_user(callback.from_user.id)[3]
        await callback.answer(
            f"❌ Недостаточно средств! Нужна ставка {fmt(res['stake'])}$, у тебя {fmt(balance)}$",
            show_alert=True,
        )
        return

    my_car, c_car = res["my_car"], res["c_car"]
    my_info, c_info = ALL_VEHICLES[my_car[2]], ALL_VEHICLES[c_car[2]]
    creator = get_user(res["creator_id"])
    nick = html.escape(creator[1]) if creator else "?"
    i_won = res["winner_id"] == callback.from_user.id
    new_balance = get_user(callback.from_user.id)[3]

    body = (
        f"🏁 <b>Заезд #{race_id} завершён!</b>\n"
        f"🔵 Вы: {my_info['emoji']} {my_info['name']} — <b>{res['my_score']:.0f} км/ч</b>\n"
        f"🔴 {nick}: {c_info['emoji']} {c_info['name']} — <b>{res['c_score']:.0f} км/ч</b>\n\n"
    )
    if i_won:
        body += f"🏆 <b>Вы победили!</b> Выигрыш: <b>+{fmt(res['payout'] - res['stake'])}$</b> (после комиссии)\n"
    else:
        body += f"💥 <b>Вы проиграли.</b> Потеряно: <b>-{fmt(res['stake'])}$</b>\n"
    body += f"💰 Баланс: <b>{fmt(new_balance)}$</b>"
    await safe_edit(callback, body, races_menu())
    await callback.answer()

    creator_won = res["winner_id"] == res["creator_id"]
    notice = (
        f"🏁 Ваш заезд #{race_id} состоялся!\n"
        f"🔵 Вы: {c_info['name']} — <b>{res['c_score']:.0f} км/ч</b>\n"
        f"🔴 Соперник: {my_info['name']} — <b>{res['my_score']:.0f} км/ч</b>\n\n"
        + (
            f"🏆 <b>Вы победили!</b> +{fmt(res['payout'] - res['stake'])}$ (после комиссии)"
            if creator_won
            else f"💥 <b>Вы проиграли.</b> -{fmt(res['stake'])}$"
        )
    )
    try:
        await callback.bot.send_message(res["creator_id"], notice, parse_mode="HTML")
    except Exception:
        pass


# --- заезд с ботом ---
@dp.callback_query(F.data == "rbot")
async def race_bot_callback(callback: CallbackQuery):
    if not await need_supercar(callback):
        return
    await safe_edit(
        callback,
        "🤖 <b>Заезд с ботом</b>\nВыберите суперкар:",
        race_car_buttons(race_cars(callback.from_user.id), "bcar", "races"),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("bcar_"))
async def race_bot_tier_callback(callback: CallbackQuery):
    car = eligible_race_car(callback.from_user.id, int(callback.data.removeprefix("bcar_")))
    if not car:
        await callback.answer("❌ Этот суперкар недоступен для гонок.", show_alert=True)
        return

    speed = speed_of(car)
    info = ALL_VEHICLES[car[2]]
    builder = InlineKeyboardBuilder()
    lines = []
    for tier, (name, bot_speed) in BOT_TIERS.items():
        p, mult, allowed = bot_offer(speed, bot_speed)
        if allowed:
            lines.append(f"{name} ({bot_speed} км/ч): шанс {p * 100:.0f}%, выплата x{mult:.2f}")
            builder.button(
                text=f"{name} • шанс {p * 100:.0f}% • x{mult:.2f}",
                callback_data=f"btier_{car[0]}_{tier}",
            )
        else:
            lines.append(f"{name} ({bot_speed} км/ч): недоступен (шанс {p * 100:.0f}%)")
    builder.button(text="🔙 Назад", callback_data="rbot")
    builder.adjust(1)
    await safe_edit(
        callback,
        f"🤖 <b>Заезд с ботом</b>\n"
        f"{info['emoji']} <b>{info['name']}</b> • {speed} км/ч\n\n"
        + "\n".join(lines)
        + "\n\nЧем сильнее соперник, тем больше выплата. Выберите соперника:",
        builder.as_markup(),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("btier_"))
async def race_bot_stake_callback(callback: CallbackQuery):
    parts = callback.data.split("_")
    if len(parts) != 3 or not parts[1].isdigit() or parts[2] not in BOT_TIERS:
        await callback.answer("❌ Ошибка запроса.", show_alert=True)
        return
    car = eligible_race_car(callback.from_user.id, int(parts[1]))
    if not car:
        await callback.answer("❌ Этот суперкар недоступен для гонок.", show_alert=True)
        return

    tier = parts[2]
    p, mult, allowed = bot_offer(speed_of(car), BOT_TIERS[tier][1])
    if not allowed:
        await callback.answer("❌ Этот соперник недоступен для вашей машины.", show_alert=True)
        return

    builder = InlineKeyboardBuilder()
    for stake in BOT_STAKES:
        builder.button(text=f"{fmt(stake)}$", callback_data=f"bgo_{car[0]}_{tier}_{stake}")
    builder.button(text="🔙 Назад", callback_data=f"bcar_{car[0]}")
    builder.adjust(2)
    balance = get_user(callback.from_user.id)[3]
    await safe_edit(
        callback,
        f"🤖 {BOT_TIERS[tier][0]} • шанс <b>{p * 100:.0f}%</b> • выплата <b>x{mult:.2f}</b>\n"
        f"💰 Баланс: <b>{fmt(balance)}$</b>\n\nВыберите ставку:",
        builder.as_markup(),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("bgo_"))
async def race_bot_go_callback(callback: CallbackQuery):
    parts = callback.data.split("_")
    if len(parts) != 4 or not parts[1].isdigit() or not parts[3].isdigit():
        await callback.answer("❌ Ошибка запроса.", show_alert=True)
        return

    car_id, tier, stake = int(parts[1]), parts[2], int(parts[3])
    status, res = bot_race_db(callback.from_user.id, car_id, tier, stake)
    if status == "bad":
        await callback.answer("❌ Недопустимая ставка или соперник.", show_alert=True)
        return
    if status == "no_car":
        await callback.answer("❌ Этот суперкар недоступен для гонок.", show_alert=True)
        return
    if status == "no_money":
        balance = get_user(callback.from_user.id)[3]
        await callback.answer(
            f"❌ Недостаточно средств! Нужно {fmt(stake)}$, у тебя {fmt(balance)}$",
            show_alert=True,
        )
        return

    info = ALL_VEHICLES[res["car"][2]]
    new_balance = get_user(callback.from_user.id)[3]
    body = (
        f"🏁 <b>Заезд завершён!</b>\n"
        f"🔵 Вы: {info['emoji']} {info['name']} — <b>{res['my_score']:.0f} км/ч</b>\n"
        f"🔴 {BOT_TIERS[res['tier']][0]}: <b>{res['bot_score']:.0f} км/ч</b>\n\n"
    )
    if res["win"]:
        body += f"🏆 <b>Победа!</b> Выплата: <b>{fmt(res['payout'])}$</b> (прибыль {fmt(res['payout'] - stake)}$)\n"
    else:
        body += f"💥 <b>Проигрыш.</b> Ставка <b>{fmt(stake)}$</b> потеряна.\n"
    body += f"💰 Баланс: <b>{fmt(new_balance)}$</b>"

    builder = InlineKeyboardBuilder()
    builder.button(text="🔁 Ещё заезд", callback_data=f"btier_{car_id}_{tier}")
    builder.button(text="🔙 В гонки", callback_data="races")
    builder.adjust(1)
    await safe_edit(callback, body, builder.as_markup())
    await callback.answer()


@dp.callback_query(F.data == "me")
async def me_callback(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Сначала нажмите /start", show_alert=True)
        return

    _, nickname, password, balance, _ = user
    owned = get_businesses(callback.from_user.id)
    await callback.message.edit_text(
        f"👤 <b>Информация о себе:</b>\n"
        f"Ник: <b>{html.escape(nickname)}</b>\n"
        f"Пароль: <tg-spoiler>{html.escape(password)}</tg-spoiler>\n"
        f"💰 Баланс: <b>{balance}$</b>\n"
        f"🏢 Бизнесов: <b>{len(owned)}</b>\n"
        f"🚘 Транспорта: <b>{count_user_cars(callback.from_user.id)}</b>\n"
        f"{xp_line(callback.from_user.id)}",
        reply_markup=main_menu(),
        parse_mode="HTML",
    )
    await callback.answer()


@dp.callback_query(F.data == "balance")
async def balance_callback(callback: CallbackQuery):
    user = get_user(callback.from_user.id)
    balance = user[3] if user else 0

    await callback.message.edit_text(
        f"💰 Твой текущий баланс: <b>{balance}$</b>",
        reply_markup=main_menu(),
        parse_mode="HTML",
    )
    await callback.answer()


@dp.callback_query(F.data == "back_to_main")
async def back_callback(callback: CallbackQuery):
    await callback.message.edit_text(
        "Главное меню:",
        reply_markup=main_menu(),
    )
    await callback.answer()


@dp.message(Command("admin"))
async def admin_panel(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("⛔ У вас нет прав администратора.")
        return
    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]
    await message.answer(
        f"🛠 Админ-панель\nВсего игроков в базе: {total_users}",
        reply_markup=admin_menu(),
        parse_mode="HTML",
    )


@dp.callback_query(F.data == "admin_users")
async def admin_users_list(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("⛔ У вас нет прав администратора.", show_alert=True)
        return
    cursor.execute("SELECT user_id, nickname, password, balance FROM users")
    rows = cursor.fetchall()
    if not rows:
        text = "Игроков пока нет."
    else:
        lines = ["📋 Список игроков:\n"]
        for uid, nick, pwd, bal in rows:
            lines.append(
                f"• {uid} | {html.escape(nick)} | Пароль: {html.escape(pwd)} — {bal}$"
            )
        text = "\n".join(lines)
    await callback.message.edit_text(
        text, reply_markup=admin_menu(), parse_mode="HTML"
    )
    await callback.answer()



@dp.callback_query(F.data.in_({"admin_give_xp", "admin_kick", "admin_ban", "admin_unban", "admin_business_permit"}))
async def admin_action_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("⛔ Нет прав администратора.", show_alert=True)
        return
    action = callback.data.removeprefix("admin_")
    prompts = {
        "give_xp": "Введи ID игрока и количество опыта через пробел. Пример: 123456789 500",
        "kick": "Введи ID игрока, чей аккаунт нужно удалить:",
        "ban": "Введи ID игрока для блокировки:",
        "unban": "Введи ID игрока для снятия блокировки:",
        "business_permit": "Введи ID игрока, которому выдать разрешение на покупку лицензированного бизнеса:",
    }
    await state.update_data(admin_action=action)
    await state.set_state(AdminStates.waiting_for_action)
    await callback.message.answer(prompts[action])
    await callback.answer()


@dp.message(AdminStates.waiting_for_action)
async def admin_action_process(message: Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        await state.clear()
        await message.answer("⛔ Нет прав администратора.")
        return
    data = await state.get_data()
    action = data.get("admin_action")
    parts = (message.text or "").split()
    wants_amount = action == "give_xp"
    if not parts or not parts[0].isdigit() or (wants_amount and (len(parts) != 2 or not parts[1].isdigit())) or (not wants_amount and len(parts) != 1):
        await message.answer("Неверный формат. Проверь ID и сумму, затем отправь ещё раз.")
        return
    uid = int(parts[0])
    target = get_user(uid)
    if action == "unban":
        cursor.execute("DELETE FROM user_bans WHERE user_id = ?", (uid,))
        conn.commit()
        result = "Блокировка снята." if cursor.rowcount else "У игрока нет блокировки."
    elif not target:
        result = "Игрок не найден."
    elif action == "give_xp":
        amount = int(parts[1])
        add_xp(uid, amount)
        result = f"Игроку {html.escape(target[1])} выдано {fmt(amount)} XP."
    elif action == "ban":
        conn.execute("BEGIN IMMEDIATE")
        cursor.execute("INSERT INTO user_bans(user_id, reason) VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET reason=excluded.reason", (uid, "Заблокирован администратором"))
        cursor.execute("DELETE FROM casino_owners WHERE slot = 1 AND owner_id = ?", (uid,))
        casino_released = cursor.rowcount > 0
        cursor.execute("DELETE FROM techcenter_owners WHERE slot = 1 AND owner_id = ?", (uid,))
        techcenter_released = cursor.rowcount > 0
        if casino_released:
            cursor.execute("DELETE FROM businesses WHERE user_id = ? AND biz_key = 'casino'", (uid,))
        if techcenter_released:
            cursor.execute("DELETE FROM businesses WHERE user_id = ? AND biz_key = 'techcenter'", (uid,))
        conn.commit()
        released = []
        if casino_released:
            released.append("казино")
        if techcenter_released:
            released.append("техцентр")
        extras = f" Освобождены: {', '.join(released)}." if released else ""
        result = f"Игрок {html.escape(target[1])} заблокирован.{extras}"
    elif action == "business_permit":
        cursor.execute("INSERT INTO business_permits(user_id, granted_by, granted_at) VALUES (?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET granted_by=excluded.granted_by, granted_at=excluded.granted_at", (uid, message.from_user.id, time.time()))
        conn.commit()
        result = f"Игроку {html.escape(target[1])} выдано разрешение на лицензированный бизнес."
    else:
        for table, col in (("businesses", "user_id"), ("cars", "owner_id"), ("bank_workers", "user_id"), ("bank_workers", "owner_id"), ("bank_loans", "user_id"), ("banks", "owner_id"), ("player_items", "user_id"), ("business_permits", "user_id"), ("races", "creator_id")):
            cursor.execute(f"DELETE FROM {table} WHERE {col} = ?", (uid,))
        cursor.execute("DELETE FROM users WHERE user_id = ?", (uid,))
        conn.commit()
        result = f"Аккаунт игрока {html.escape(target[1])} удалён."
    await state.clear()
    await message.answer("✅ " + result, reply_markup=admin_menu(), parse_mode="HTML")

@dp.callback_query(F.data == "admin_give_money")
async def admin_give_money_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("⛔ У вас нет прав администратора.", show_alert=True)
        return
    await callback.message.answer(
        "Введите ID игрока и сумму через пробел.\n"
        "Пример: 123456789 500",
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.waiting_for_give_money)
    await callback.answer()


@dp.message(AdminStates.waiting_for_give_money)
async def admin_give_money_process(message: Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("⛔ У вас нет прав администратора.")
        return
    parts = message.text.split()
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].lstrip("-").isdigit():
        await message.answer(
            "❌ Неверный формат. Напишите ID и сумму через пробел, например: 123456789 500",
            parse_mode="HTML",
        )
        return
    target_id = int(parts[0])
    amount = int(parts[1])
    target_user = get_user(target_id)
    if not target_user:
        await message.answer("❌ Игрок с таким ID не найден в базе.")
        await state.clear()
        return
    update_balance(target_id, amount)
    new_bal = target_user[3] + amount
    await state.clear()
    await message.answer(
        f"✅ Баланс игрока {html.escape(target_user[1])} изменен на {amount}$.\n"
        f"Новый баланс: {new_bal}$",
        reply_markup=admin_menu(),
        parse_mode="HTML",
    )


async def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Задайте переменную окружения BOT_TOKEN")

    bot = Bot(token=token)
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())