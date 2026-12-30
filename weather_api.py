# -*- coding: utf-8 -*-
"""天气预报：Open-Meteo（免 API Key），只依赖标准库。"""
import json
import urllib.parse
import urllib.request

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


class WeatherError(Exception):
    """args[0] 是 ('city', 城市名) 或 ('net', 错误文本)。"""


def geocode(city, timeout=20):
    params = urllib.parse.urlencode({
        "name": city, "count": 1, "language": "zh", "format": "json", "countryCode": "CN",
    })
    url = GEO_URL + "?" + params
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
    except Exception as e:
        raise WeatherError(("net", str(e)))
    results = data.get("results") or []
    if not results:
        # 放宽范围再试一次
        params = urllib.parse.urlencode({"name": city, "count": 1, "language": "zh", "format": "json"})
        try:
            with urllib.request.urlopen(GEO_URL + "?" + params, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", "replace"))
            results = data.get("results") or []
        except Exception as e:
            raise WeatherError(("net", str(e)))
    if not results:
        raise WeatherError(("city", city))
    r = results[0]
    return {
        "name": r.get("name") or city,
        "latitude": r.get("latitude"),
        "longitude": r.get("longitude"),
        "admin1": r.get("admin1") or "",
        "country": r.get("country") or "",
    }


def fetch_forecast(latitude, longitude, timeout=20):
    params = urllib.parse.urlencode({
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "forecast_days": 3,
        "timezone": "auto",
    })
    url = FORECAST_URL + "?" + params
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", "replace"))
    except Exception as e:
        raise WeatherError(("net", str(e)))


def describe(code):
    try:
        code = int(code)
    except (TypeError, ValueError):
        return "未知"
    mapping = {
        0: "晴", 1: "大致晴朗", 2: "多云", 3: "阴",
        45: "雾", 48: "雾凇",
        51: "小毛毛雨", 53: "毛毛雨", 55: "大毛毛雨",
        56: "冻毛毛雨", 57: "冻毛毛雨",
        61: "小雨", 63: "中雨", 65: "大雨",
        66: "冻雨", 67: "冻雨",
        71: "小雪", 73: "中雪", 75: "大雪", 77: "雪粒",
        80: "小阵雨", 81: "阵雨", 82: "强阵雨",
        85: "小阵雪", 86: "阵雪",
        95: "雷暴", 96: "雷暴伴小冰雹", 99: "雷暴伴大冰雹",
    }
    return mapping.get(code, "未知")
