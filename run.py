"""
run.py — VK Weather Bot с расширенным режимом и качеством воздуха
"""

import os
import asyncio
from datetime import datetime
from dotenv import load_dotenv
from vkbottle import Bot
from vkbottle import Keyboard, KeyboardButtonColor, Text
from vkbottle import CtxStorage
import httpx

load_dotenv()
TOKEN = os.getenv("VK_BOT_TOKEN")
WEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

if not TOKEN:
    raise ValueError("❌ VK_BOT_TOKEN не найден в .env")
if not WEATHER_API_KEY:
    raise ValueError("❌ OPENWEATHER_API_KEY не найден в .env")

bot = Bot(token=TOKEN)
ctx = CtxStorage()


def get_keyboard():
    keyboard = Keyboard(one_time=False, inline=False)
    keyboard.add(Text("🌤 Погода сейчас"), color=KeyboardButtonColor.PRIMARY)
    keyboard.add(Text("📅 Прогноз 5 дней"), color=KeyboardButtonColor.PRIMARY)
    keyboard.row()
    keyboard.add(Text("📍 Геолокация"), color=KeyboardButtonColor.SECONDARY)
    keyboard.add(Text("🌫 Расширенный режим"), color=KeyboardButtonColor.SECONDARY)
    keyboard.row()
    keyboard.add(Text("ℹ️ Помощь"), color=KeyboardButtonColor.POSITIVE)
    keyboard.row()
    keyboard.add(Text("🏠 Главное меню"), color=KeyboardButtonColor.PRIMARY)
    return keyboard


def set_state(peer_id: int, state: str):
    ctx.set(f"state_{peer_id}", state)


def get_state(peer_id: int) -> str:
    return ctx.get(f"state_{peer_id}")


def delete_state(peer_id: int):
    ctx.delete(f"state_{peer_id}")


def is_button(text):
    buttons = ["🌤 Погода сейчас", "📅 Прогноз 5 дней", "📍 Геолокация", "🌫 Расширенный режим", "ℹ️ Помощь", "🏠 Главное меню"]
    return text in buttons


async def get_weather(city: str) -> dict:
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {
        "q": city,
        "appid": WEATHER_API_KEY,
        "units": "metric",
        "lang": "ru"
    }
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params, timeout=30)
        if resp.status_code == 200:
            return resp.json()
        return None


async def get_weather_by_coords(lat: float, lon: float) -> dict:
    """Получает погоду по координатам"""
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {
        "lat": lat,
        "lon": lon,
        "appid": WEATHER_API_KEY,
        "units": "metric",
        "lang": "ru"
    }
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params, timeout=30)
        if resp.status_code == 200:
            return resp.json()
        return None


async def get_forecast(city: str) -> dict:
    url = "https://api.openweathermap.org/data/2.5/forecast"
    params = {
        "q": city,
        "appid": WEATHER_API_KEY,
        "units": "metric",
        "lang": "ru"
    }
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params, timeout=30)
        if resp.status_code == 200:
            return resp.json()
        return None


async def get_air_pollution(lat: float, lon: float) -> dict:
    url = "https://api.openweathermap.org/data/2.5/air_pollution"
    params = {
        "lat": lat,
        "lon": lon,
        "appid": WEATHER_API_KEY
    }
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params, timeout=30)
        if resp.status_code == 200:
            return resp.json()
        return None


def format_weather(data: dict) -> str:
    if not data:
        return "❌ Не удалось получить данные о погоде"
    
    city = data.get("name", "Неизвестно")
    main = data.get("main", {})
    wind = data.get("wind", {})
    desc = data.get("weather", [{}])[0].get("description", "нет данных")
    
    temp = main.get("temp")
    feels = main.get("feels_like")
    humidity = main.get("humidity")
    wind_speed = wind.get("speed")
    
    if temp is None:
        return f"❌ Не удалось получить температуру для {city}"
    
    return (
        f"🌤 *{city}*\n\n"
        f"🌡 Температура: {temp:.1f}°C\n"
        f"🤔 Ощущается как: {feels:.1f}°C\n"
        f"💧 Влажность: {humidity}%\n"
        f"💨 Ветер: {wind_speed} м/с\n"
        f"📝 {desc.capitalize()}"
    )


def format_forecast(data: dict) -> str:
    if not data:
        return "❌ Не удалось получить прогноз"
    
    city = data.get("city", {}).get("name", "Неизвестно")
    items = data.get("list", [])
    
    if not items:
        return "❌ Нет данных о прогнозе"
    
    text = f"📅 *Прогноз на 5 дней: {city}*\n"
    text += "─" * 30 + "\n"
    
    current_day = ""
    for item in items[:16]:
        dt = item.get("dt_txt", "")
        day = dt[:10] if dt else ""
        time = dt[11:16] if dt else ""
        temp = item.get("main", {}).get("temp")
        desc = item.get("weather", [{}])[0].get("description", "нет данных")
        
        if day != current_day:
            current_day = day
            text += f"\n📆 *{day}*\n"
        
        if temp is not None:
            text += f"   🕐 {time} — 🌡 {temp:.1f}°C, {desc}\n"
    
    return text


def format_extended_weather(weather_data: dict, air_data: dict = None) -> str:
    if not weather_data:
        return "❌ Не удалось получить данные"

    city = weather_data.get("name", "Неизвестно")
    main = weather_data.get("main", {})
    wind = weather_data.get("wind", {})
    sys = weather_data.get("sys", {})
    visibility = weather_data.get("visibility")
    desc = weather_data.get("weather", [{}])[0].get("description", "нет данных")

    temp = main.get("temp")
    feels = main.get("feels_like")
    humidity = main.get("humidity")
    pressure = main.get("pressure")
    wind_speed = wind.get("speed")
    wind_gust = wind.get("gust")

    sunrise = datetime.fromtimestamp(sys.get("sunrise", 0)).strftime("%H:%M") if sys.get("sunrise") else "—"
    sunset = datetime.fromtimestamp(sys.get("sunset", 0)).strftime("%H:%M") if sys.get("sunset") else "—"
    visibility_km = visibility / 1000 if visibility else "—"

    text = (
        f"🌤 *{city}* — Расширенный режим\n\n"
        f"🌡 Температура: {temp:.1f}°C\n"
        f"🤔 Ощущается как: {feels:.1f}°C\n"
        f"💧 Влажность: {humidity}%\n"
        f"📊 Давление: {pressure} гПа\n"
        f"👁 Видимость: {visibility_km} км\n"
        f"💨 Ветер: {wind_speed} м/с" + (f" (порывы до {wind_gust} м/с)" if wind_gust else "") + "\n"
        f"🌅 Восход: {sunrise}\n"
        f"🌇 Закат: {sunset}\n"
        f"📝 {desc.capitalize()}"
    )

    if air_data:
        aqi_data = air_data.get("list", [{}])[0]
        aqi = aqi_data.get("main", {}).get("aqi")
        components = aqi_data.get("components", {})
        
        aqi_labels = {
            1: "🟢 Отличное",
            2: "🟡 Хорошее",
            3: "🟠 Умеренное",
            4: "🔴 Плохое",
            5: "⚫ Очень плохое"
        }
        
        if aqi:
            text += f"\n\n🌫 *Качество воздуха:* {aqi_labels.get(aqi, 'Неизвестно')}"
            details = []
            for key, label in [("pm2_5", "PM2.5"), ("pm10", "PM10"), ("no2", "NO₂"), ("so2", "SO₂"), ("o3", "O₃")]:
                if key in components and components[key] is not None:
                    details.append(f"{label}: {components[key]:.1f} мкг/м³")
            if details:
                text += "\n\n📊 *Компоненты:*\n" + "\n".join(f"   {d}" for d in details[:5])

    return text


@bot.on.message(text=["Начать", "🏠 Главное меню", "/start"])
async def start_handler(message):
    await message.answer(
        "🌤 Добро пожаловать в погодный бот!\nВыберите действие в меню ниже:",
        keyboard=get_keyboard()
    )


@bot.on.message(text="🌤 Погода сейчас")
async def weather_start_handler(message):
    set_state(message.peer_id, "weather")
    await message.answer("🌤 Введите город:")


@bot.on.message(text="📅 Прогноз 5 дней")
async def forecast_start_handler(message):
    set_state(message.peer_id, "forecast")
    await message.answer("📅 Введите город для прогноза:")


@bot.on.message(text="🌫 Расширенный режим")
async def extended_start_handler(message):
    set_state(message.peer_id, "extended")
    await message.answer("🌫 Введите город для расширенного прогноза:")


@bot.on.message(text="📍 Геолокация")
async def geo_start_handler(message):
    set_state(message.peer_id, "geo")
    await message.answer("📍 Отправьте координаты в формате: 55.7558, 37.6173")


@bot.on.message(text="ℹ️ Помощь")
async def help_handler(message):
    await message.answer(
        "ℹ️ *Помощь*\n\n"
        "🌤 *Погода сейчас* — текущая погода по городу\n"
        "📅 *Прогноз 5 дней* — прогноз на 5 дней (каждые 3 часа)\n"
        "📍 *Геолокация* — погода по координатам\n"
        "🌫 *Расширенный режим* — погода + видимость + давление + качество воздуха\n\n"
        "Вы всегда можете вернуться в главное меню кнопкой 🏠"
    )


@bot.on.message()
async def city_handler(message):
    text = message.text
    if text and not is_button(text):
        peer_id = message.peer_id
        state = get_state(peer_id)
        
        if state == "weather":
            weather = await get_weather(text)
            if weather:
                await message.answer(format_weather(weather), keyboard=get_keyboard())
            else:
                await message.answer(f"❌ Не удалось найти город '{text}'.", keyboard=get_keyboard())
            delete_state(peer_id)
        
        elif state == "forecast":
            forecast = await get_forecast(text)
            if forecast:
                await message.answer(format_forecast(forecast), keyboard=get_keyboard())
            else:
                await message.answer(f"❌ Не удалось найти прогноз для '{text}'.", keyboard=get_keyboard())
            delete_state(peer_id)
        
        elif state == "geo":
            try:
                # Убираем запятые и лишние пробелы
                clean_text = text.replace(",", " ").strip()
                parts = clean_text.split()
                
                if len(parts) == 2:
                    lat = float(parts[0])
                    lon = float(parts[1])
                    
                    # Проверяем, что координаты в допустимом диапазоне
                    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
                        await message.answer("❌ Координаты вне допустимого диапазона. Широта: -90..90, Долгота: -180..180", keyboard=get_keyboard())
                        delete_state(peer_id)
                        return
                    
                    weather = await get_weather_by_coords(lat, lon)
                    if weather:
                        await message.answer(format_weather(weather), keyboard=get_keyboard())
                    else:
                        await message.answer("❌ Не удалось получить погоду по координатам. Проверьте правильность ввода.", keyboard=get_keyboard())
                else:
                    await message.answer(
                        "❌ Неверный формат. Используйте:\n"
                        "55.7558, 37.6173\n"
                        "или\n"
                        "55.7558 37.6173",
                        keyboard=get_keyboard()
                    )
            except ValueError:
                await message.answer("❌ Неверный формат координат. Используйте числа с точкой (например: 55.7558, 37.6173)", keyboard=get_keyboard())
            delete_state(peer_id)


@bot.on.message(text=None)
async def default_handler(message):
    await message.answer(
        "👋 Привет! Я погодный бот.\n"
        "Нажми 'Начать' для главного меню.",
        keyboard=get_keyboard()
    )


if __name__ == "__main__":
    print("🚀 VK Weather Bot запущен!")
    asyncio.run(bot.run_polling())