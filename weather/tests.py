"""
Unit tests for the weather app (Phase 2: Weather Dashboard).

Covers:
  - CityForm validation (valid/invalid city names)
  - services.fetch_weather / extract_weather_fields (mocked HTTP calls)
  - dashboard view: auth gate, valid search, invalid search, form errors,
    POST-redirect-GET, and per-user history scoping
"""
import json
from unittest.mock import patch, MagicMock

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .forms import CityForm
from .models import WeatherSearch
from .services import fetch_weather, extract_weather_fields


FAKE_LONDON_RESPONSE = {
    "location": {"name": "London", "country": "United Kingdom", "region": "City of London"},
    "current": {
        "temp_c": 18.5,
        "feelslike_c": 17.9,
        "humidity": 72,
        "wind_kph": 14.4,
        "condition": {"text": "Partly cloudy"},
        "pressure_mb": 1015.0,
        "vis_km": 10.0,
        "uv": 4.0,
    },
}


class CityFormTests(TestCase):
    def test_valid_city_names_accepted(self):
        for city in ["London", "  New York  ", "St. Louis", "Winston-Salem", "Coeur d'Alene"]:
            form = CityForm(data={"city": city})
            self.assertTrue(form.is_valid(), msg=f"{city!r} should be valid")

    def test_empty_city_rejected(self):
        form = CityForm(data={"city": ""})
        self.assertFalse(form.is_valid())
        self.assertIn("city", form.errors)

    def test_whitespace_only_city_rejected(self):
        form = CityForm(data={"city": "   "})
        self.assertFalse(form.is_valid())

    def test_city_with_invalid_characters_rejected(self):
        for city in ["London123", "<script>alert(1)</script>", "Sao; DROP TABLE"]:
            form = CityForm(data={"city": city})
            self.assertFalse(form.is_valid(), msg=f"{city!r} should be rejected")


class WeatherServiceTests(TestCase):
    @patch("weather.services.requests.get")
    def test_fetch_weather_success(self, mock_get):
        mock_get.return_value = MagicMock(status_code=200, json=lambda: FAKE_LONDON_RESPONSE)
        data, error = fetch_weather("London", "fake-key")
        self.assertIsNone(error)
        self.assertEqual(data, FAKE_LONDON_RESPONSE)

    @patch("weather.services.requests.get")
    def test_fetch_weather_invalid_city(self, mock_get):
        mock_get.return_value = MagicMock(
            status_code=400,
            json=lambda: {"error": {"message": "No matching location found."}},
        )
        data, error = fetch_weather("Asdkjhasdkj", "fake-key")
        self.assertIsNone(data)
        self.assertIn("No matching location found", error)

    @patch("weather.services.requests.get")
    def test_fetch_weather_unauthorized(self, mock_get):
        mock_get.return_value = MagicMock(status_code=401)
        data, error = fetch_weather("London", "bad-key")
        self.assertIsNone(data)
        self.assertIsNotNone(error)

    def test_extract_weather_fields(self):
        fields = extract_weather_fields(FAKE_LONDON_RESPONSE)
        self.assertEqual(fields["city"], "London")
        self.assertEqual(fields["country"], "United Kingdom")
        self.assertEqual(fields["temperature"], 18.5)
        self.assertEqual(fields["condition"], "Partly cloudy")


class DashboardViewTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", password="testpass123")
        self.bob = User.objects.create_user("bob", password="testpass123")
        self.dashboard_url = reverse("dashboard")

    def test_anonymous_user_redirected_to_login(self):
        response = self.client.get(self.dashboard_url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)

    @patch("weather.views.fetch_weather", return_value=(FAKE_LONDON_RESPONSE, None))
    def test_valid_search_saves_record_and_redirects(self, mock_fetch):
        self.client.login(username="alice", password="testpass123")
        response = self.client.post(self.dashboard_url, {"city": "London"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, self.dashboard_url)
        self.assertEqual(WeatherSearch.objects.filter(user=self.alice).count(), 1)

    @patch(
        "weather.views.fetch_weather",
        return_value=(None, "Could not find weather for that city: No matching location found."),
    )
    def test_invalid_city_shows_error_and_does_not_save(self, mock_fetch):
        self.client.login(username="alice", password="testpass123")
        response = self.client.post(self.dashboard_url, {"city": "Asdkjhasdkj"})
        self.assertEqual(response.status_code, 200)  # redisplayed, not redirected
        messages = [str(m) for m in response.context["messages"]]
        self.assertTrue(any("No matching location found" in m for m in messages))
        self.assertEqual(WeatherSearch.objects.filter(user=self.alice).count(), 0)

    def test_empty_city_form_validation_error(self):
        self.client.login(username="alice", password="testpass123")
        response = self.client.post(self.dashboard_url, {"city": ""})
        self.assertEqual(response.status_code, 200)
        self.assertIn("city", response.context["form"].errors)

    @patch("weather.views.fetch_weather", return_value=(FAKE_LONDON_RESPONSE, None))
    def test_no_duplicate_record_on_refresh(self, mock_fetch):
        """POST-redirect-GET: refreshing after a successful search must not
        resubmit the form, so only one row should ever be created per POST."""
        self.client.login(username="alice", password="testpass123")
        self.client.post(self.dashboard_url, {"city": "London"})
        # Simulate a GET refresh (what a browser does after redirect) — no new POST.
        self.client.get(self.dashboard_url)
        self.assertEqual(WeatherSearch.objects.filter(user=self.alice).count(), 1)

    def test_history_scoped_to_logged_in_user_only(self):
        WeatherSearch.objects.create(
            user=self.alice, city="London", country="United Kingdom", region="",
            temperature=18.5, feels_like=17.9, humidity=72, wind_speed=14.4,
            condition="Partly cloudy", pressure=1015.0, visibility=10.0, uv_index=4.0,
            raw_response=json.dumps(FAKE_LONDON_RESPONSE),
        )

        self.client.login(username="bob", password="testpass123")
        response = self.client.get(self.dashboard_url)
        bob_history = list(response.context["recent_searches"])
        self.assertEqual(bob_history, [])

        self.client.logout()
        self.client.login(username="alice", password="testpass123")
        response = self.client.get(self.dashboard_url)
        alice_history = list(response.context["recent_searches"])
        self.assertEqual(len(alice_history), 1)
        self.assertEqual(alice_history[0].city, "London")

    def test_history_newest_first_and_limited_to_ten(self):
        self.client.login(username="alice", password="testpass123")
        for i in range(12):
            WeatherSearch.objects.create(
                user=self.alice, city=f"City{i}", country="Testland", region="",
                temperature=20.0, feels_like=20.0, humidity=50, wind_speed=5.0,
                condition="Clear", pressure=1010.0, visibility=10.0, uv_index=5.0,
                raw_response="{}",
            )
        response = self.client.get(self.dashboard_url)
        recent = list(response.context["recent_searches"])
        self.assertEqual(len(recent), 10)
        self.assertEqual(recent[0].city, "City11")  # newest first
