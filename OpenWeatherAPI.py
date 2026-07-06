"""
OpenWeatherAPI.py — Production-ready модуль для работы с OpenWeatherMap API
Основан на OOP-архитектуре. Поддерживает: текущую погоду, прогноз на 5 дней, качество воздуха, геокодинг.
"""

import os
import json
from datetime import datetime
from typing import Optional, Dict, Any, Tuple, List

import requests
from dotenv import load_dotenv

# ==================== ЗАГРУЗКА КЛЮЧА ====================
load_dotenv()
API_KEY = os.getenv("API_KEY")
if not API_KEY:
    raise ValueError("❌ API_KEY не найден в .env файле")


# ==================== ИСКЛЮЧЕНИЯ ====================
class OpenWeatherAPIError(Exception):
    """Базовое исключение для OpenWeatherAPI"""
    pass


class CityNotFoundError(OpenWeatherAPIError):
    """Город не найден"""
    pass


class APIConnectionError(OpenWeatherAPIError):
    """Ошибка подключения к API"""
    pass


# ==================== ОСНОВНОЙ КЛАСС ====================
class OpenWeatherAPI:
    """
    Основной клиент для работы с OpenWeatherMap API
    """

    # Константы эндпоинтов
    BASE_URL = "https://api.openweathermap.org/data/2.5"
    GEO_URL = "http://api.openweathermap.org/geo/1.0"

    def __init__(self, api_key: str = None):
        self.api_key = api_key or API_KEY
        self.session = requests.Session()

    # ==================== ВНУТРЕННИЕ МЕТОДЫ ====================

    def _make_request(self, url: str, params: dict) -> dict:
        """
        Выполняет HTTP-запрос с обработкой ошибок
        """
        params["appid"] = self.api_key
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout:
            raise APIConnectionError("⏰ Превышено время ожидания ответа от сервера")
        except requests.exceptions.HTTPError as e:
            if response.status_code == 401:
                raise OpenWeatherAPIError("❌ Неверный API-ключ")
            elif response.status_code == 404:
                raise CityNotFoundError("❌ Город или ресурс не найден")
            else:
                raise OpenWeatherAPIError(f"❌ Ошибка HTTP: {response.status_code}")
        except requests.exceptions.RequestException as e:
            raise APIConnectionError(f"❌ Ошибка подключения: {e}")

    def _direct_geocode(self, city: str) -> Tuple[float, float, str, str]:
        """
        Прямой геокодинг: город → координаты
        """
        url = f"{self.GEO_URL}/direct"
        params = {"q": city, "limit": 1}
        data = self._make_request(url, params)

        if not data:
            raise CityNotFoundError(f"❌ Город '{city}' не найден")

        item = data[0]
        return item["lat"], item["lon"], item.get("country", ""), item.get("state", "")

    def _reverse_geocode(self, lat: float, lon: float) -> str:
        """
        Обратный геокодинг: координаты → название города
        """
        url = f"{self.GEO_URL}/reverse"
        params = {"lat": lat, "lon": lon, "limit": 1}
        data = self._make_request(url, params)

        if not data:
            return "Неизвестно"
        return data[0].get("name", "Неизвестно")

    def _current_weather(self, lat: float, lon: float) -> dict:
        """
        Текущая погода по координатам
        """
        url = f"{self.BASE_URL}/weather"
        params = {"lat": lat, "lon": lon, "units": "metric", "lang": "ru"}
        return self._make_request(url, params)

    def _forecast_weather(self, lat: float, lon: float) -> dict:
        """
        Прогноз на 5 дней по координатам
        """
        url = f"{self.BASE_URL}/forecast"
        params = {"lat": lat, "lon": lon, "units": "metric", "lang": "ru"}
        return self._make_request(url, params)

    def _air_pollution(self, lat: float, lon: float) -> dict:
        """
        Данные о загрязнении воздуха по координатам
        """
        url = f"{self.BASE_URL}/air_pollution"
        params = {"lat": lat, "lon": lon}
        return self._make_request(url, params)

    def _analyze_air_quality(self, air_data: dict) -> dict:
        """
        Анализирует качество воздуха по шкале
        """
        if not air_data or "list" not in air_data or not air_data["list"]:
            return {"error": "Нет данных о качестве воздуха"}

        data = air_data["list"][0]
        aqi = data.get("main", {}).get("aqi", 0)
        components = data.get("components", {})

        # Карта шкал (нижняя граница для каждого уровня)
        thresholds = {
            "Good": {"SO2": 0, "NO2": 0, "PM10": 0, "PM2_5": 0, "O3": 0, "CO": 0},
            "Fair": {"SO2": 20, "NO2": 40, "PM10": 20, "PM2_5": 10, "O3": 60, "CO": 4400},
            "Moderate": {"SO2": 80, "NO2": 70, "PM10": 50, "PM2_5": 25, "O3": 100, "CO": 9400},
            "Poor": {"SO2": 250, "NO2": 150, "PM10": 100, "PM2_5": 50, "O3": 140, "CO": 12400},
            "Very Poor": {"SO2": 350, "NO2": 200, "PM10": 200, "PM2_5": 75, "O3": 180, "CO": 15400},
        }

        # Преобразуем ключи компонентов в формат словаря шкал
        comp_map = {
            "so2": "SO2",
            "no2": "NO2",
            "pm10": "PM10",
            "pm2_5": "PM2_5",
            "o3": "O3",
            "co": "CO"
        }

        # Определяем уровень качества
        level = "Good"
        for name, value in components.items():
            if name in comp_map:
                key = comp_map[name]
                for lvl, thresh in thresholds.items():
                    if thresh.get(key, 0) <= value:
                        level = lvl

        # Формируем описание
        descriptions = {
            "Good": "Качество воздуха хорошее. Все основные загрязнители в пределах нормы.",
            "Fair": "Качество воздуха удовлетворительное. Незначительное превышение отдельных показателей.",
            "Moderate": "Качество воздуха среднее. Рекомендуется ограничить длительное пребывание на улице.",
            "Poor": "Качество воздуха плохое. Чувствительным группам рекомендуется сократить активность на улице.",
            "Very Poor": "Качество воздуха очень плохое. Высокий риск для здоровья."
        }

        # Определяем, какие компоненты превышают норму для данного уровня
        exceeded = []
        for name, value in components.items():
            if name in comp_map:
                key = comp_map[name]
                for lvl, thresh in thresholds.items():
                    if thresh.get(key, 0) <= value:
                        if lvl != "Good":
                            exceeded.append(f"{key}: {value}")
                        break

        return {
            "aqi": aqi,
            "level": level,
            "description": descriptions.get(level, "Неизвестный уровень"),
            "components": components,
            "exceeded": exceeded[:3] if exceeded else ["Все в пределах нормы"]
        }

    # ==================== ПУБЛИЧНЫЕ МЕТОДЫ ====================

    def get_weather_by_city(self, city: str, extended: bool = False) -> dict:
        """
        Получает текущую погоду по названию города
        """
        lat, lon, country, state = self._direct_geocode(city)
        weather = self._current_weather(lat, lon)
        air = self._air_pollution(lat, lon)
        air_analysis = self._analyze_air_quality(air)

        result = {
            "city": city,
            "country": country,
            "state": state,
            "lat": lat,
            "lon": lon,
            "weather": weather,
            "air_quality": air_analysis
        }

        if extended:
            result["extended"] = {
                "sunrise": datetime.fromtimestamp(weather["sys"]["sunrise"]).strftime("%H:%M"),
                "sunset": datetime.fromtimestamp(weather["sys"]["sunset"]).strftime("%H:%M"),
                "pressure": weather["main"].get("pressure"),
                "sea_level": weather["main"].get("sea_level"),
                "grnd_level": weather["main"].get("grnd_level"),
                "visibility": weather.get("visibility"),
                "air_analysis": air_analysis
            }

        return result

    def get_forecast_by_city(self, city: str, extended: bool = False) -> dict:
        """
        Получает прогноз на 5 дней по названию города
        """
        lat, lon, country, state = self._direct_geocode(city)
        forecast = self._forecast_weather(lat, lon)

        result = {
            "city": city,
            "country": country,
            "state": state,
            "lat": lat,
            "lon": lon,
            "forecast": forecast
        }

        if extended:
            air = self._air_pollution(lat, lon)
            result["air_quality"] = self._analyze_air_quality(air)

        return result

    def get_weather_by_coordinates(self, lat: float, lon: float, extended: bool = False) -> dict:
        """
        Получает текущую погоду по координатам
        """
        city = self._reverse_geocode(lat, lon)
        weather = self._current_weather(lat, lon)
        air = self._air_pollution(lat, lon)
        air_analysis = self._analyze_air_quality(air)

        result = {
            "city": city,
            "lat": lat,
            "lon": lon,
            "weather": weather,
            "air_quality": air_analysis
        }

        if extended:
            result["extended"] = {
                "sunrise": datetime.fromtimestamp(weather["sys"]["sunrise"]).strftime("%H:%M"),
                "sunset": datetime.fromtimestamp(weather["sys"]["sunset"]).strftime("%H:%M"),
                "pressure": weather["main"].get("pressure"),
                "sea_level": weather["main"].get("sea_level"),
                "grnd_level": weather["main"].get("grnd_level"),
                "visibility": weather.get("visibility"),
                "air_analysis": air_analysis
            }

        return result


# ==================== CLI (точка входа) ====================
if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("🌤️ OpenWeatherAPI — Тестовый запуск")
    print("=" * 50)

    client = OpenWeatherAPI()

    try:
        city = input("Введите город: ").strip()
        if not city:
            city = "Москва"

        print(f"\n📍 Получение погоды для: {city}\n")

        # Текущая погода (обычный режим)
        weather = client.get_weather_by_city(city)
        print("📊 ТЕКУЩАЯ ПОГОДА:")
        print(f"   Температура: {weather['weather']['main']['temp']:.1f}°C")
        print(f"   Ощущается как: {weather['weather']['main']['feels_like']:.1f}°C")
        print(f"   Влажность: {weather['weather']['main']['humidity']}%")
        desc = weather['weather']['weather'][0].get('description', 'нет данных')
        print(f"   Описание: {desc}")
        print(f"   Ветер: {weather['weather']['wind']['speed']} м/с")

        # Качество воздуха
        aq = weather.get('air_quality', {})
        print(f"\n🌍 КАЧЕСТВО ВОЗДУХА:")
        print(f"   Уровень: {aq.get('level', 'Нет данных')}")
        print(f"   {aq.get('description', '')}")

        # Extended режим
        print("\n📊 РАСШИРЕННЫЙ РЕЖИМ (extended=True):")
        extended = client.get_weather_by_city(city, extended=True)
        ext = extended.get('extended', {})
        print(f"   Восход: {ext.get('sunrise', '—')}")
        print(f"   Закат: {ext.get('sunset', '—')}")
        print(f"   Давление: {ext.get('pressure', '—')} гПа")

    except Exception as e:
        print(f"\n❌ Ошибка: {e}")