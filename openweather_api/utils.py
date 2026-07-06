"""
utils.py — Вспомогательные функции: форматирование, анализ воздуха
"""

from datetime import datetime
from typing import Dict


def format_weather_basic(weather_data: dict) -> str:
    """Форматирует базовую информацию о погоде"""
    temp = weather_data.get("main", {}).get("temp", "—")
    feels = weather_data.get("main", {}).get("feels_like", "—")
    humidity = weather_data.get("main", {}).get("humidity", "—")
    wind = weather_data.get("wind", {}).get("speed", "—")
    desc = weather_data.get("weather", [{}])[0].get("description", "нет данных")
    return (
        f"🌡️ Температура: {temp:.1f}°C\n"
        f"🤔 Ощущается как: {feels:.1f}°C\n"
        f"💧 Влажность: {humidity}%\n"
        f"💨 Ветер: {wind} м/с\n"
        f"📝 Описание: {desc}"
    )


def format_extended_weather(weather_data: dict) -> str:
    """Форматирует расширенную информацию о погоде"""
    sys = weather_data.get("sys", {})
    main = weather_data.get("main", {})
    visibility = weather_data.get("visibility")
    sunrise = datetime.fromtimestamp(sys.get("sunrise", 0)).strftime("%H:%M")
    sunset = datetime.fromtimestamp(sys.get("sunset", 0)).strftime("%H:%M")
    return (
        f"🌅 Восход: {sunrise}\n"
        f"🌇 Закат: {sunset}\n"
        f"📊 Давление: {main.get('pressure', '—')} гПа\n"
        f"🌊 Уровень моря: {main.get('sea_level', '—')} гПа\n"
        f"🏔️ Уровень земли: {main.get('grnd_level', '—')} гПа\n"
        f"👁️ Видимость: {visibility if visibility else '—'} м"
    )


def analyze_air_quality(air_data: dict) -> Dict:
    """
    Анализирует качество воздуха по шкале.
    Возвращает: AQI, уровень, описание, превышения
    """
    if not air_data or "list" not in air_data or not air_data["list"]:
        return {"error": "Нет данных о качестве воздуха"}

    data = air_data["list"][0]
    aqi = data.get("main", {}).get("aqi", 0)
    components = data.get("components", {})

    # Шкалы (нижние границы)
    thresholds = {
        "Good": {"SO2": 0, "NO2": 0, "PM10": 0, "PM2_5": 0, "O3": 0, "CO": 0},
        "Fair": {"SO2": 20, "NO2": 40, "PM10": 20, "PM2_5": 10, "O3": 60, "CO": 4400},
        "Moderate": {"SO2": 80, "NO2": 70, "PM10": 50, "PM2_5": 25, "O3": 100, "CO": 9400},
        "Poor": {"SO2": 250, "NO2": 150, "PM10": 100, "PM2_5": 50, "O3": 140, "CO": 12400},
        "Very Poor": {"SO2": 350, "NO2": 200, "PM10": 200, "PM2_5": 75, "O3": 180, "CO": 15400},
    }

    comp_map = {"so2": "SO2", "no2": "NO2", "pm10": "PM10", "pm2_5": "PM2_5", "o3": "O3", "co": "CO"}

    level = "Good"
    for name, value in components.items():
        if name in comp_map:
            key = comp_map[name]
            for lvl, thresh in thresholds.items():
                if thresh.get(key, 0) <= value:
                    level = lvl

    descriptions = {
        "Good": "Качество воздуха хорошее. Все основные загрязнители в пределах нормы.",
        "Fair": "Качество воздуха удовлетворительное. Незначительное превышение отдельных показателей.",
        "Moderate": "Качество воздуха среднее. Рекомендуется ограничить длительное пребывание на улице.",
        "Poor": "Качество воздуха плохое. Чувствительным группам рекомендуется сократить активность на улице.",
        "Very Poor": "Качество воздуха очень плохое. Высокий риск для здоровья."
    }

    exceeded = []
    for name, value in components.items():
        if name in comp_map:
            key = comp_map[name]
            for lvl, thresh in thresholds.items():
                if thresh.get(key, 0) <= value and lvl != "Good":
                    exceeded.append(f"{key}: {value}")

    return {
        "aqi": aqi,
        "level": level,
        "description": descriptions.get(level, "Неизвестный уровень"),
        "components": components,
        "exceeded": exceeded[:3] if exceeded else ["Все в пределах нормы"]
    }