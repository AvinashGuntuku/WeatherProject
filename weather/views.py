import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import render, redirect

from .forms import RegisterForm, LoginForm, CityForm
from .models import WeatherSearch
from .services import fetch_weather, extract_weather_fields


def home(request):
    """
    Landing page. Navbar swaps Login/Sign Up for Dashboard/Logout
    depending on request.user.is_authenticated (handled in the template).
    """
    return render(request, 'weather/home.html')


def register_view(request):
    """
    Handles new user registration.
    On success: creates the User and redirects to the login page
    with a success message.
    On failure: redisplays the form with Bootstrap validation messages.
    """
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
            )
            messages.success(
                request,
                'Your account has been created successfully. Please log in.'
            )
            return redirect('login')
    else:
        form = RegisterForm()

    return render(request, 'weather/register.html', {'form': form})


def login_view(request):
    """
    Handles user login using Django's built-in authenticate()/login().
    On success: creates a session and redirects to the Weather Dashboard.
    On failure: shows a Bootstrap error message.
    """
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password. Please try again.')
    else:
        form = LoginForm()

    return render(request, 'weather/login.html', {'form': form})


def logout_view(request):
    """
    Logs the user out and redirects to the Home page.
    """
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('home')


@login_required(login_url='login')
def dashboard(request):
    """
    Weather Dashboard — login required.

    GET:  show the city search form and the user's last 10 searches
          (newest first, scoped to request.user).
    POST: validate the form, call the weather service, and either:
          - show a Bootstrap error message and redisplay the form
            (invalid input or API failure), or
          - save a new WeatherSearch row, show a success message, and
            redirect back to the dashboard (POST-redirect-GET, to avoid
            duplicate submissions on refresh).
    """
    if request.method == 'POST':
        form = CityForm(request.POST)

        if form.is_valid():
            city = form.cleaned_data['city']
            weather_data, error = fetch_weather(city, settings.WEATHER_API_KEY)

            if error:
                messages.error(request, error)
            else:
                fields = extract_weather_fields(weather_data)
                WeatherSearch.objects.create(
                    user=request.user,
                    city=fields['city'],
                    country=fields['country'],
                    region=fields['region'],
                    temperature=fields['temperature'],
                    feels_like=fields['feels_like'],
                    humidity=fields['humidity'],
                    wind_speed=fields['wind_speed'],
                    condition=fields['condition'],
                    pressure=fields['pressure'],
                    visibility=fields['visibility'],
                    uv_index=fields['uv_index'],
                    raw_response=json.dumps(weather_data),
                )
                messages.success(
                    request,
                    f"Weather for {fields['city']}, {fields['country']} retrieved successfully."
                )
                return redirect('dashboard')
        # Invalid form: fall through and redisplay with field errors.
    else:
        form = CityForm()

    recent_searches = WeatherSearch.objects.filter(user=request.user)[:10]

    return render(request, 'weather/dashboard.html', {
        'form': form,
        'recent_searches': recent_searches,
    })