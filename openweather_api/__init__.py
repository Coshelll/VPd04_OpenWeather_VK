"""
openweather_api — модуль для работы с OpenWeatherMap API
"""

from .client import OpenWeatherClient
from .exceptions import OpenWeatherAPIError, CityNotFoundError, APIConnectionError
from .utils import analyze_air_quality, format_weather_basic, format_extended_weather
from .config import API_KEY

__all__ = [
    "OpenWeatherClient",
    "OpenWeatherAPIError",
    "CityNotFoundError",
    "APIConnectionError",
    "analyze_air_quality",
    "format_weather_basic",
    "format_extended_weather",
    "API_KEY",
]