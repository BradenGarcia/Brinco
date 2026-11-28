"""Clima actual con Open-Meteo (gratis, sin clave): https://open-meteo.com"""
import logging
from typing import Optional

import requests

log = logging.getLogger(__name__)

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# Códigos de clima WMO -> descripción.
WEATHER_CODES = {
    0: "despejado", 1: "casi despejado", 2: "parcialmente nublado", 3: "nublado",
    45: "con niebla", 48: "con niebla", 51: "con llovizna", 53: "con llovizna", 55: "con llovizna fuerte",
    61: "con lluvia leve", 63: "con lluvia", 65: "con lluvia fuerte", 66: "con lluvia helada",
    67: "con lluvia helada", 71: "nevando poco", 73: "nevando", 75: "nevando fuerte", 77: "con granizo fino",
    80: "con chaparrones", 81: "con chaparrones", 82: "con chaparrones fuertes",
    85: "con nevadas", 86: "con nevadas fuertes", 95: "con tormenta", 96: "con tormenta y granizo",
    99: "con tormenta y granizo",
}


def current_weather(city: str) -> Optional[str]:
    """Texto como "En Lima: 21 °C, nublado (máx 24°, mín 18°)." o None si falla."""
    city = (city or "").strip()[:60]
    if not city:
        return None
    try:
        places = requests.get(GEOCODING_URL, params={"name": city, "count": 1, "language": "es"},
                              timeout=8).json().get("results") or []
        if not places:
            return f"No encontré la ciudad \"{city}\"."
        place = places[0]
        data = requests.get(FORECAST_URL, timeout=8, params={
            "latitude": place["latitude"], "longitude": place["longitude"],
            "current": "temperature_2m,weather_code", "daily": "temperature_2m_max,temperature_2m_min",
            "timezone": "auto", "forecast_days": 1,
        }).json()
        current, daily = data["current"], data["daily"]
        sky = WEATHER_CODES.get(int(current["weather_code"]), "")
        return (f"En {place['name']}: {round(current['temperature_2m'])} °C, {sky} "
                f"(máx {round(daily['temperature_2m_max'][0])}°, mín {round(daily['temperature_2m_min'][0])}°).")
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as error:
        log.error("No se pudo obtener el clima: %s", error)
        return None
