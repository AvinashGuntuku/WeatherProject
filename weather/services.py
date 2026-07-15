"""
Weather service layer — ports fetch_weather() and extract_weather_fields()
from the original weather_app.py console script.

Key difference from the console version: instead of printing errors to
stdout and returning None, every failure path here returns an error message
as a value so the Django view can surface it through the messages framework.
"""

import requests

API_BASE_URL = "http://api.weatherapi.com/v1/current.json"
REQUEST_TIMEOUT = 10  # seconds


def fetch_weather(city, api_key):
    """
    Calls the WeatherAPI.com /current.json endpoint for the given city.

    Returns:
        tuple: (weather_data, error_message)
            - On success: (dict, None)
            - On failure: (None, str) — a user-facing error message.
    """
    params = {"key": api_key, "q": city}

    try:
        response = requests.get(API_BASE_URL, params=params, timeout=REQUEST_TIMEOUT)

        if response.status_code == 200:
            return response.json(), None

        if response.status_code == 400:
            message = response.json().get("error", {}).get("message", "Invalid location.")
            return None, f"Could not find weather for that city: {message}"

        if response.status_code == 401:
            return None, "Weather service is unauthorized. The API key may be invalid."

        if response.status_code == 403:
            return None, "Weather service access denied. Check API key permissions."

        if response.status_code == 429:
            return None, "Weather service rate limit exceeded. Please wait and try again."

        return None, f"Unexpected weather service response (HTTP {response.status_code})."

    except requests.exceptions.Timeout:
        return None, "The weather service request timed out. Please try again."
    except requests.exceptions.ConnectionError:
        return None, "Network error. Please check your internet connection."
    except requests.exceptions.RequestException as e:
        return None, f"An unexpected network error occurred: {e}"
    except ValueError:
        return None, "Could not parse the weather service response."


def extract_weather_fields(weather_data):
    """
    Extracts all relevant fields from the raw WeatherAPI JSON response into a
    flat, typed dictionary matching the WeatherSearch model fields.
    """
    location = weather_data.get("location", {})
    current = weather_data.get("current", {})

    return {
        "city": location.get("name", "Unknown"),
        "country": location.get("country", "Unknown"),
        "region": location.get("region", ""),
        "temperature": current.get("temp_c", 0.0),
        "feels_like": current.get("feelslike_c", 0.0),
        "humidity": current.get("humidity", 0),
        "wind_speed": current.get("wind_kph", 0.0),
        "condition": current.get("condition", {}).get("text", "Unknown"),
        "pressure": current.get("pressure_mb", 0.0),
        "visibility": current.get("vis_km", 0.0),
        "uv_index": current.get("uv", 0.0),
    }