"""
client.py — Основной клиент OpenWeatherAPI
"""

from typing import Tuple, Optional
import requests
from .config import API_KEY, BASE_URL, GEO_URL
from .exceptions import OpenWeatherAPIError, CityNotFoundError, APIConnectionError
from .utils import analyze_air_quality


class OpenWeatherClient:
    """Клиент для работы с OpenWeatherMap API"""

    def __init__(self, api_key: str = None):
        self.api_key = api_key or API_KEY
        self.session = requests.Session()

    def _make_request(self, url: str, params: dict) -> dict:
        """Выполняет HTTP-запрос с обработкой ошибок"""
        params = params.copy()
        params["appid"] = self.api_key
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Cache-Control": "no-cache",
            "Sec-Ch-Ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": '"Windows"',
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-site",
        }
        
        import urllib.parse
        query_string = urllib.parse.urlencode(params)
        print(f"🌐 Запрос: {url}?{query_string}")
        
        try:
            resp = self.session.get(url, params=params, headers=headers, timeout=30)
            print(f"📊 Статус ответа: {resp.status_code}")
            print(f"📊 Тело ответа (первые 200 символов): {resp.text[:200]}")
            
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.Timeout:
            raise APIConnectionError("⏰ Превышено время ожидания ответа")
        except requests.exceptions.HTTPError as e:
            if resp.status_code == 401:
                raise OpenWeatherAPIError("❌ Неверный API-ключ")
            elif resp.status_code == 404:
                raise CityNotFoundError("❌ Город не найден")
            raise OpenWeatherAPIError(f"❌ Ошибка HTTP: {resp.status_code}")
        except requests.exceptions.RequestException as e:
            raise APIConnectionError(f"❌ Ошибка подключения: {e}")
        except ValueError as e:
            print(f"❌ Ошибка парсинга JSON: {e}")
            print(f"❌ Текст ответа: {resp.text}")
            raise OpenWeatherAPIError(f"❌ Не удалось разобрать JSON-ответ: {e}")

    def _direct_geocode(self, city: str) -> Tuple[float, float]:
        """Прямой геокодинг"""
        url = f"{GEO_URL}/direct"
        params = {"q": city, "limit": 1}
        print(f"📍 Запрос геокодинга: {url}?q={city}&limit=1&appid={self.api_key[:4]}...")
        data = self._make_request(url, params)
        if not data:
            raise CityNotFoundError(f"❌ Город '{city}' не найден")
        return data[0]["lat"], data[0]["lon"]

    def _reverse_geocode(self, lat: float, lon: float) -> str:
        """Обратный геокодинг"""
        url = f"{GEO_URL}/reverse"
        params = {"lat": lat, "lon": lon, "limit": 1}
        data = self._make_request(url, params)
        return data[0].get("name", "Неизвестно") if data else "Неизвестно"

    def _current_weather(self, lat: float, lon: float) -> dict:
        url = f"{BASE_URL}/weather"
        return self._make_request(url, {"lat": lat, "lon": lon, "units": "metric", "lang": "ru"})

    def _forecast(self, lat: float, lon: float) -> dict:
        url = f"{BASE_URL}/forecast"
        return self._make_request(url, {"lat": lat, "lon": lon, "units": "metric", "lang": "ru"})

    def _air_pollution(self, lat: float, lon: float) -> dict:
        url = f"{BASE_URL}/air_pollution"
        return self._make_request(url, {"lat": lat, "lon": lon})

    def get_weather_by_city(self, city: str, extended: bool = False) -> dict:
        """Текущая погода по городу"""
        try:
            lat, lon = self._direct_geocode(city)
            weather = self._current_weather(lat, lon)
            air = self._air_pollution(lat, lon)
            result = {
                "city": city,
                "lat": lat,
                "lon": lon,
                "weather": weather,
                "air_quality": analyze_air_quality(air)
            }
            if extended:
                result["extended"] = weather.get("sys", {})
                result["extended"]["visibility"] = weather.get("visibility")
            return result
        except CityNotFoundError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": str(e)}

    def get_forecast_by_city(self, city: str, extended: bool = False) -> dict:
        """Прогноз на 5 дней по городу"""
        try:
            lat, lon = self._direct_geocode(city)
            forecast = self._forecast(lat, lon)
            result = {
                "city": city,
                "lat": lat,
                "lon": lon,
                "forecast": forecast
            }
            if extended:
                air = self._air_pollution(lat, lon)
                result["air_quality"] = analyze_air_quality(air)
            return result
        except CityNotFoundError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": str(e)}

    def get_weather_by_coords(self, lat: float, lon: float, extended: bool = False) -> dict:
        """Текущая погода по координатам"""
        try:
            city = self._reverse_geocode(lat, lon)
            weather = self._current_weather(lat, lon)
            air = self._air_pollution(lat, lon)
            result = {
                "city": city,
                "lat": lat,
                "lon": lon,
                "weather": weather,
                "air_quality": analyze_air_quality(air)
            }
            if extended:
                result["extended"] = weather.get("sys", {})
                result["extended"]["visibility"] = weather.get("visibility")
            return result
        except Exception as e:
            return {"error": str(e)}