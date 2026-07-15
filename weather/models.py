from django.conf import settings
from django.db import models


class WeatherSearch(models.Model):
    """
    Stores one weather lookup result, scoped to the user who searched for it.
    Mirrors the fields captured by the original weather_app.py console script
    (extract_weather_fields), plus a per-user FK and an auto timestamp.
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='weather_searches',
    )

    city = models.CharField(max_length=100)
    country = models.CharField(max_length=100)
    region = models.CharField(max_length=100, blank=True)

    temperature = models.DecimalField(max_digits=5, decimal_places=2)
    feels_like = models.DecimalField(max_digits=5, decimal_places=2)
    humidity = models.IntegerField()
    wind_speed = models.DecimalField(max_digits=5, decimal_places=2)
    condition = models.CharField(max_length=100)
    pressure = models.DecimalField(max_digits=6, decimal_places=2)
    visibility = models.DecimalField(max_digits=5, decimal_places=2)
    uv_index = models.DecimalField(max_digits=3, decimal_places=1)

    raw_response = models.TextField()
    searched_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-searched_at']

    def __str__(self):
        return f"{self.city} ({self.country}) — {self.searched_at:%Y-%m-%d %H:%M}"