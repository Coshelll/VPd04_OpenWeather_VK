"""
cli.py — Консольная точка входа для тестирования OpenWeatherAPI
"""

from .client import OpenWeatherClient
from .utils import format_weather_basic, format_extended_weather


def main():
    print("\n" + "=" * 60)
    print("🌤️ OpenWeatherAPI — Консольный тест")
    print("=" * 60)

    client = OpenWeatherClient()

    try:
        city = input("Введите город: ").strip() or "Москва"
        print(f"\n📍 Город: {city}\n")

        # Текущая погода (базовый режим)
        basic = client.get_weather_by_city(city)
        print("📊 ТЕКУЩАЯ ПОГОДА:")
        print(format_weather_basic(basic["weather"]))
        print("\n🌍 КАЧЕСТВО ВОЗДУХА:")
        aq = basic.get("air_quality", {})
        print(f"   Уровень: {aq.get('level', '—')}")
        print(f"   {aq.get('description', '—')}")

        # Extended режим
        print("\n📊 РАСШИРЕННЫЙ РЕЖИМ:")
        extended = client.get_weather_by_city(city, extended=True)
        ext = extended.get("extended", {})
        if ext:
            from datetime import datetime
            sunrise = datetime.fromtimestamp(ext.get("sunrise", 0)).strftime("%H:%M")
            sunset = datetime.fromtimestamp(ext.get("sunset", 0)).strftime("%H:%M")
            print(f"   🌅 Восход: {sunrise}")
            print(f"   🌇 Закат: {sunset}")
            print(f"   👁️ Видимость: {ext.get('visibility', '—')} м")

        # Прогноз на 5 дней
        print("\n📊 ПРОГНОЗ НА 5 ДНЕЙ (первые 5 записей):")
        forecast = client.get_forecast_by_city(city)
        for item in forecast["forecast"]["list"][:5]:
            time = item["dt_txt"]
            temp = item["main"]["temp"]
            desc = item["weather"][0]["description"]
            print(f"   {time}: {temp:.1f}°C, {desc}")

    except Exception as e:
        print(f"\n❌ Ошибка: {e}")


if __name__ == "__main__":
    main()