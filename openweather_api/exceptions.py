"""
exceptions.py — Пользовательские исключения для OpenWeatherAPI
"""

class OpenWeatherAPIError(Exception):
    """Базовое исключение для OpenWeatherAPI"""
    pass


class CityNotFoundError(OpenWeatherAPIError):
    """Город не найден"""
    pass


class APIConnectionError(OpenWeatherAPIError):
    """Ошибка подключения к API"""
    pass