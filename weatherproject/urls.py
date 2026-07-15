"""
URL configuration for weatherproject project.

Project-level URLs. All app-specific URLs (home, register, login, logout,
dashboard) are defined in weather/urls.py and included below.
"""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('weather.urls')),
]
