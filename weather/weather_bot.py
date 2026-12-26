"""
10 kunlik ob-havo Telegram boti.

Lokal:   pip install -r requirements.txt && python weather_bot.py
Docker:  docker compose up -d --build
Token .env faylida: BOT_TOKEN=...
"""
import asyncio
import logging
import os
import time
from datetime import date
from html import escape

import aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from dotenv import load_dotenv

GEO_SEARCH_URL = "https://geocoding-api.open-meteo.com/v1/search"
GEO_GET_URL = "https://geocoding-api.open-meteo.com/v1/get"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
CACHE_TTL = 30 * 60 

DAILY_FIELDS = (
    "weather_code,temperature_2m_max,temperature_2m_min,"
    "apparent_temperature_max,apparent_temperature_min,"
    "precipitation_sum,precipitation_probability_max,precipitation_hours,"
    "rain_sum,showers_sum,snowfall_sum,"
    "wind_speed_10m_max,wind_gusts_10m_max,sunrise,sunset"
)

ALIASES = {
    "toshkent": "Tashkent", "samarqand": "Samarkand", "buxoro": "Bukhara",
    "andijon": "Andijan", "farg'ona": "Fergana", "fargona": "Fergana",
    "qarshi": "Karshi", "urganch": "Urgench", "jizzax": "Jizzakh",
    "navoiy": "Navoi", "guliston": "Gulistan", "termiz": "Termez",
    "xiva": "Khiva", "qo'qon": "Kokand", "qoqon": "Kokand",
    "marg'ilon": "Margilan",
}

WMO = {
    0: "☀️ Ochiq", 1: "🌤 Asosan ochiq", 2: "⛅ O'zgaruvchan bulutli", 3: "☁️ Bulutli",
    45: "🌫 Tuman", 48: "🌫 Qirovli tuman",
    51: "🌦 Yengil shivalama", 53: "🌦 Shivalama", 55: "🌧 Kuchli shivalama",
    56: "🌧 Muzlovchi shivalama", 57: "🌧 Kuchli muzlovchi shivalama",
    61: "🌦 Yengil yomg'ir", 63: "🌧 Yomg'ir", 65: "🌧 Kuchli yomg'ir",
    66: "🌧 Muzlovchi yomg'ir", 67: "🌧 Kuchli muzlovchi yomg'ir",
    71: "🌨 Yengil qor", 73: "🌨 Qor", 75: "❄️ Kuchli qor", 77: "🌨 Qor donalari",
    80: "🌦 Yengil jala", 81: "🌧 Jala", 82: "⛈ Kuchli jala",
    85: "🌨 Qisqa qor", 86: "❄️ Kuchli qisqa qor",
    95: "⛈ Momaqaldiroq", 96: "⛈ Momaqaldiroq va do'l", 99: "⛈ Kuchli do'l",
}
SNOW_CODES = {71, 73, 75, 77, 85, 86}
RAIN_CODES = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99}

WEEKDAYS = ["Du", "Se", "Chor", "Pay", "Ju", "Shan", "Yak"]

dp = Dispatcher()
cache: dict[int, tuple[float, dict, list[dict]]] = {}  # city_id -> (vaqt, shahar, kunlar)


# ---------- API ----------

async def get_json(session: aiohttp.ClientSession, url: str, params: dict) -> dict:
    async with session.get(url, params=params) as response:
        response.raise_for_status()
        return await response.json()


async def find_city(session: aiohttp.ClientSession, name: str) -> dict | None:
    key = name.lower().strip()
    for mark in ("’", "‘", "ʻ", "ʼ", "`"):
        key = key.replace(mark, "'")
    data = await get_json(session, GEO_SEARCH_URL, {"name": ALIASES.get(key, name), "count": 1})
    results = data.get("results")
    return results[0] if results else None


async def fetch_days(session: aiohttp.ClientSession, city: dict) -> list[dict]:
    data = await get_json(session, FORECAST_URL, {
        "latitude": city["latitude"],
        "longitude": city["longitude"],
        "daily": DAILY_FIELDS,
        "forecast_days": 10,
        "timezone": "auto",
    })
    daily = data["daily"]
    # {"time": [...], "weather_code": [...]} -> [{"time": ..., "weather_code": ...}, ...]
    return [dict(zip(daily.keys(), values)) for values in zip(*daily.values())]


async def load_forecast(session: aiohttp.ClientSession, city_id: int,
                        city: dict | None = None) -> tuple[dict, list[dict]]:
    cached = cache.get(city_id)
    if cached and time.monotonic() - cached[0] < CACHE_TTL:
        return cached[1], cached[2]
    if city is None:  # bot qayta ishga tushgan bo'lsa ham eski tugmalar ishlaydi
        city = cached[1] if cached else await get_json(session, GEO_GET_URL, {"id": city_id})
    days = await fetch_days(session, city)
    cache[city_id] = (time.monotonic(), city, days)
    return city, days


# ---------- Matn ----------

def num(value, unit: str = "") -> str:
    return "—" if value is None else f"{value:g}{unit}"


def day_title(day: dict) -> str:
    d = date.fromisoformat(day["time"])
    return f"{d:%d.%m} ({WEEKDAYS[d.weekday()]})"


def is_snowy(day: dict) -> bool:
    return (day["snowfall_sum"] or 0) > 0 or day["weather_code"] in SNOW_CODES


def is_rainy(day: dict) -> bool:
    rain = (day["rain_sum"] or 0) + (day["showers_sum"] or 0)
    return rain > 0 or day["weather_code"] in RAIN_CODES


def short_line(day: dict) -> str:
    return (
        f"<b>{day_title(day)}</b>  {WMO.get(day['weather_code'], '🌡 Nomaʼlum')}\n"
        f"      🌡 {num(day['temperature_2m_min'])}…{num(day['temperature_2m_max'], '°C')}"
        f"  💧 {num(day['precipitation_probability_max'], '%')}"
    )


def detailed_block(day: dict, kind: str) -> str:
    if kind == "snow":
        amount = f"❄️ Qor: {num(day['snowfall_sum'], ' sm')}"
    else:
        rain = round((day["rain_sum"] or 0) + (day["showers_sum"] or 0), 1)
        amount = f"🌧 Yomg'ir: {num(rain, ' mm')}"
    return "\n".join([
        f"📅 <b>{day_title(day)}</b> — {WMO.get(day['weather_code'], '🌡 Nomaʼlum')}",
        f"🌡 Harorat: {num(day['temperature_2m_min'])}…{num(day['temperature_2m_max'], '°C')}",
        f"🤔 His qilinishi: {num(day['apparent_temperature_min'])}…"
        f"{num(day['apparent_temperature_max'], '°C')}",
        amount,
        f"💧 Yog'in ehtimoli: {num(day['precipitation_probability_max'], '%')}",
        f"💦 Jami yog'in: {num(day['precipitation_sum'], ' mm')}",
        f"⏱ Yog'in davomiyligi: {num(day['precipitation_hours'], ' soat')}",
        f"💨 Shamol: {num(day['wind_speed_10m_max'], ' km/soat')} "
        f"(shiddati {num(day['wind_gusts_10m_max'], ' km/soat')})",
        f"🌅 {day['sunrise'][-5:]}   🌇 {day['sunset'][-5:]}",
    ])


def render(city: dict, days: list[dict], kind: str) -> str:
    place = escape(", ".join(p for p in (city["name"], city.get("country")) if p))
    if kind == "all":
        body = "\n\n".join(short_line(d) for d in days)
        return f"📍 <b>{place}</b> — 10 kunlik ob-havo\n\n{body}"

    check, title, empty = {
        "snow": (is_snowy, "❄️ Qorli kunlar", "Yaqin 10 kunda qor kutilmayapti."),
        "rain": (is_rainy, "🌧 Yomg'irli kunlar", "Yaqin 10 kunda yomg'ir kutilmayapti."),
    }[kind]
    selected = [d for d in days if check(d)]
    header = f"📍 <b>{place}</b> — {title}"
    if not selected:
        return f"{header}\n\n{empty}"
    body = "\n\n".join(detailed_block(d, kind) for d in selected)
    return f"{header}: {len(selected)} ta\n\n{body}"


def keyboard(city_id: int, active: str) -> InlineKeyboardMarkup:
    buttons = [("all", "📅 10 kun"), ("snow", "❄️ Qor"), ("rain", "🌧 Yomg'ir")]
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(
            text=f"✅ {text}" if kind == active else text,
            callback_data=f"w:{kind}:{city_id}",
        )
        for kind, text in buttons
    ]])


# ---------- Handlerlar ----------

@dp.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer("Salom! Shahar nomini yuboring, masalan: <b>Toshkent</b>")


@dp.message(F.text & ~F.text.startswith("/"))
async def city_handler(message: Message, session: aiohttp.ClientSession) -> None:
    try:
        city = await find_city(session, message.text.strip())
        if city is None:
            await message.answer("Shahar topilmadi. Nomini tekshiring yoki inglizcha yozib ko'ring.")
            return
        city, days = await load_forecast(session, city["id"], city)
    except (aiohttp.ClientError, asyncio.TimeoutError):
        logging.exception("Ob-havo API xatosi")
        await message.answer("Ob-havo xizmatiga ulanib bo'lmadi. Birozdan keyin urinib ko'ring.")
        return
    await message.answer(render(city, days, "all"), reply_markup=keyboard(city["id"], "all"))


@dp.callback_query(F.data.startswith("w:"))
async def filter_handler(callback: CallbackQuery, session: aiohttp.ClientSession) -> None:
    _, kind, city_id = callback.data.split(":")
    try:
        city, days = await load_forecast(session, int(city_id))
    except (aiohttp.ClientError, asyncio.TimeoutError):
        logging.exception("Ob-havo API xatosi")
        await callback.answer("Ma'lumot olib bo'lmadi, qayta urinib ko'ring.", show_alert=True)
        return
    try:
        await callback.message.edit_text(
            render(city, days, kind), reply_markup=keyboard(city["id"], kind)
        )
    except TelegramBadRequest as error:
        if "message is not modified" not in str(error):  # bir tugma ikki marta bosilsa
            raise
    await callback.answer()


async def main() -> None:
    load_dotenv()  # lokal ishga tushirishda .env faylini o'qiydi
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise SystemExit("BOT_TOKEN topilmadi. Uni .env fayliga yozing.")
    bot = Bot(token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
        await dp.start_polling(bot, session=session)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())

def send_daily_forecast(bot: Bot, session: aiohttp.ClientSession, city_id: int) -> None:
    """Har kuni soat 07:00 da foydalanuvchilarga ob-havo xabarini yuboradi."""
    async def send():
        try:
            city, days = await load_forecast(session, city_id)
            message = render(city, days, "all")
            await bot.send_message(chat_id=city_id, text=message, reply_markup=keyboard(city["id"], "all"))
        except Exception as e:
            logging.error(f"Xabar yuborishda xato: {e}")
    asyncio.create_task(send())

    