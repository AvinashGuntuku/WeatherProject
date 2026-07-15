import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User


class RegisterForm(forms.Form):
    """
    Registration form using Django's built-in User model directly
    (no custom user model, per Phase 1 requirements).

    Validates:
      - Username uniqueness
      - Email uniqueness
      - Password confirmation match
    """
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Choose a username',
        })
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'you@example.com',
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password',
        })
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm password',
        })
    )

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('This username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError('Passwords do not match.')

        if password and len(password) < 8:
            raise forms.ValidationError('Password must be at least 8 characters long.')

        return cleaned_data


class LoginForm(AuthenticationForm):
    """
    Thin wrapper around Django's built-in AuthenticationForm, just to
    attach Bootstrap classes to the rendered widgets.
    """
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username',
            'autofocus': True,
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password',
        })
    )


# Allows letters, spaces, and the punctuation that legitimately appears in
# city names (e.g. "St. Louis", "Winston-Salem", "Coeur d'Alene").
CITY_NAME_PATTERN = re.compile(r"^[A-Za-z\u00C0-\u017F](?:[A-Za-z\u00C0-\u017F .'-]*[A-Za-z\u00C0-\u017F])?$")


class CityForm(forms.Form):
    """
    Single-field form for the dashboard's weather search box.
    """
    city = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter a city name (e.g. London)',
            'autofocus': True,
        })
    )

    def clean_city(self):
        city = self.cleaned_data.get('city', '').strip()

        if not city:
            raise forms.ValidationError('Please enter a city name.')

        if not CITY_NAME_PATTERN.match(city):
            raise forms.ValidationError(
                'Please enter a valid city name (letters, spaces, hyphens, '
                'apostrophes, and periods only).'
            )

        return city