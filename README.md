# 🌤️ Weather Data Logger System

A feature-rich Python console application that retrieves live weather data from [WeatherAPI.com](https://www.weatherapi.com/), stores every search in a **MySQL** database, and provides a full interactive menu for history, statistics, export, and record management.

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.0%2B-orange?logo=mysql&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/Status-Active-brightgreen)

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Screenshots](#-screenshots)
- [Project Structure](#-project-structure)
- [Prerequisites](#-prerequisites)
- [Installation](#-installation)
  - [1 · Clone the repository](#1--clone-the-repository)
  - [2 · Create a virtual environment](#2--create-a-virtual-environment)
  - [3 · Activate the virtual environment](#3--activate-the-virtual-environment)
  - [4 · Install dependencies](#4--install-dependencies)
- [Configuration](#-configuration)
  - [API key setup](#api-key-setup)
  - [Database setup](#database-setup)
  - [Environment variables (optional)](#environment-variables-optional)
- [Running the Application](#-running-the-application)
- [Menu Options](#-menu-options)
- [Database Schema](#-database-schema)
- [License](#-license)

---

## 🌐 Overview

This project simulates a real-world backend data pipeline:

```
User Input
    ↓
Python Application
    ↓
WeatherAPI.com  (HTTP GET → JSON response)
    ↓
MySQL Database  (INSERT, SELECT, DELETE, aggregation)
    ↓
Console UI  (formatted tables, statistics, file export)
```

It demonstrates professional-grade Python: modular functions, parameterized SQL, graceful error handling at every layer, config via environment variables with a JSON fallback, and a clean interactive console.

---

## ✨ Features

| # | Feature | Details |
|---|---------|---------|
| 1 | **Check Live Weather** | Fetches temperature, humidity, wind, pressure, visibility, UV index, and condition for any city |
| 2 | **View Full History** | Displays all records in an aligned, paginated table |
| 3 | **Last Search** | Retrieves the most recently logged record with full detail |
| 4 | **Hottest City** | SQL `ORDER BY temperature DESC LIMIT 1` |
| 5 | **Coldest City** | SQL `ORDER BY temperature ASC LIMIT 1` |
| 6 | **Search by City** | Case-insensitive filter on city name |
| 7 | **Delete Records** | By ID, by city name, or clear all (with confirmation) |
| 8 | **Export to File** | Writes all records to `weather_history.txt` |
| 9 | **Statistics Dashboard** | Total searches, max/min/avg temp, avg humidity, avg wind, avg UV — all via SQL aggregates |

### Bonus Details Captured Per Search

- Feels-like temperature
- Atmospheric pressure (mb)
- Visibility (km)
- UV index
- Full raw JSON response stored for auditability

---

## 📸 Screenshots

### Welcome screen & menu
```
==================================================
    Welcome to the Weather Data Logger System
==================================================

  Initializing database connection...
  [Success] Connected to MySQL — schema verified.

================================================
                    MENU
================================================
   1.  Check Weather
   2.  View Weather History
   3.  View Last Weather Search
   4.  Hottest City Checked
   5.  Coldest City Checked
   6.  Search History by City
   7.  Delete Weather History
   8.  Export Weather History
   9.  Statistics Dashboard
  10.  Exit
================================================
  Enter choice (1-10):
```

### Weather report
```
  Fetching weather for 'London'...

  ------------------------------------------
                Weather Report
  ------------------------------------------
  City        : London, United Kingdom
  Region      : City of London, Greater London
  Temperature : 14.2°C
  Feels Like  : 12.8°C
  Condition   : Partly cloudy
  Humidity    : 72%
  Wind Speed  : 18.4 km/h
  Pressure    : 1013 mb
  Visibility  : 10.0 km
  UV Index    : 3.0
  ------------------------------------------

  Saving to database...
  [Success] Weather record logged successfully.
```

### History table
```
==========================================================================================
  ID    | City               | Country            |   Temp | Condition           | Date & Time
==========================================================================================
  1     | London             | United Kingdom     |  14.2°C | Partly cloudy       | 2025-06-01 09:15:00
  2     | Tokyo              | Japan              |  28.5°C | Sunny               | 2025-06-01 09:17:22
  3     | Sydney             | Australia          |  19.0°C | Light rain          | 2025-06-01 09:19:05
==========================================================================================
  Total records: 3
==========================================================================================
```

### Statistics dashboard
```
============================================
          WEATHER LOG STATISTICS
============================================
  Total Searches Logged  : 3
  Highest Temperature    : 28.5°C
  Lowest  Temperature    : 14.2°C
  Average Temperature    : 20.57°C
  Highest Humidity       : 78%
  Average Humidity       : 71.3%
  Average Wind Speed     : 14.2 km/h
  Average UV Index       : 4.2
============================================
```

---

## 📁 Project Structure

```
weather-data-logger/
│
├── weather_app.py        # Main application — all logic in 25 modular functions
├── requirements.txt      # Python dependencies
├── setup.sh              # One-command setup script (Linux / macOS)
├── setup.bat             # One-command setup script (Windows)
├── .gitignore            # Excludes venv, credentials, cache, IDE files
├── LICENSE               # MIT License
├── README.md             # This file
│
├── venv/                 # Created by setup script — NOT committed to git
├── weather_config.json   # Created on first run — NOT committed to git
└── weather_history.txt   # Created by export option — NOT committed to git
```

**Code layout inside `weather_app.py`:**

```
Section 0  — Configuration management (env vars → JSON file → interactive prompt)
Section 1  — Database connection & two-phase schema initialization
Section 2  — WeatherAPI.com HTTP caller (6 HTTP error cases handled)
Section 3  — Field extraction helper (single source of truth for JSON parsing)
Section 4  — Parameterized INSERT
Section 5  — Read functions: history, last search, hottest, coldest, statistics
Section 6  — Deletion sub-menu (by ID / by city / clear all)
Section 7  — Text file export
Section 8  — Display helpers + check-weather orchestration
Section 9  — City history search
Section 10 — Menu printer, dispatcher, and main() entry point
```

---

## 🔧 Prerequisites

| Requirement | Minimum version | Download |
|-------------|----------------|---------|
| Python | 3.8+ | [python.org](https://www.python.org/downloads/) |
| MySQL Server | 8.0+ | [mysql.com](https://dev.mysql.com/downloads/mysql/) |
| WeatherAPI key | — | [weatherapi.com](https://www.weatherapi.com/) (free tier) |

> **Windows users:** When installing Python, tick **"Add Python to PATH"**.

---

## 🚀 Installation

### Quick setup (recommended)

**Linux / macOS**
```bash
git clone https://github.com/YOUR_USERNAME/weather-data-logger.git
cd weather-data-logger
bash setup.sh
```

**Windows**
```
git clone https://github.com/YOUR_USERNAME/weather-data-logger.git
cd weather-data-logger
setup.bat
```

The setup scripts automatically create the virtual environment, activate it, upgrade pip, and install all dependencies.

---

### Manual setup

#### 1 · Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/weather-data-logger.git
cd weather-data-logger
```

#### 2 · Create a virtual environment

```bash
# Linux / macOS
python3 -m venv venv

# Windows
python -m venv venv
```

This creates an isolated `venv/` directory containing its own Python interpreter and pip. It is listed in `.gitignore` and will never be committed.

#### 3 · Activate the virtual environment

**Linux / macOS (bash / zsh)**
```bash
source venv/bin/activate
```

**Windows (Command Prompt)**
```cmd
venv\Scripts\activate
```

**Windows (PowerShell)**
```powershell
venv\Scripts\Activate.ps1
```

You will see `(venv)` prepended to your terminal prompt when the environment is active. All subsequent `pip` and `python` commands now operate inside the sandbox.

To deactivate at any time:
```bash
deactivate
```

#### 4 · Install dependencies

```bash
pip install -r requirements.txt
```

---

## ⚙️ Configuration

### API key setup

1. Register for a free account at [weatherapi.com](https://www.weatherapi.com/).
2. Copy your API key from the dashboard.
3. When you run the application for the first time, it will prompt:

```
--- WeatherAPI.com Setup ---
Get a free API key at: https://www.weatherapi.com/
Enter your WeatherAPI Key: ████████████████████
```

The key is saved to `weather_config.json` (excluded from git by `.gitignore`).

### Database setup

On first run the application will also prompt for MySQL credentials:

```
--- MySQL Database Setup ---
MySQL Host     [default: localhost]:
MySQL User     [default: root]:
MySQL Password:
MySQL Port     [default: 3306]:
```

The database **`weather_db`** and table **`weather_reports`** are created **automatically** — no manual SQL required.

### Environment variables (optional)

You can skip the interactive prompts by setting these variables before running:

**Linux / macOS**
```bash
export WEATHER_API_KEY=your_api_key_here
export DB_HOST=localhost
export DB_USER=root
export DB_PASSWORD=your_password
export DB_PORT=3306
```

**Windows (Command Prompt)**
```cmd
set WEATHER_API_KEY=your_api_key_here
set DB_HOST=localhost
set DB_USER=root
set DB_PASSWORD=your_password
set DB_PORT=3306
```

**Windows (PowerShell)**
```powershell
$env:WEATHER_API_KEY="your_api_key_here"
$env:DB_HOST="localhost"
$env:DB_USER="root"
$env:DB_PASSWORD="your_password"
$env:DB_PORT="3306"
```

---

## ▶️ Running the Application

Make sure your virtual environment is active, then:

```bash
# Linux / macOS
python weather_app.py

# Windows
python weather_app.py
```

---

## 📌 Menu Options

```
 1.  Check Weather           → Enter a city name → fetch, display, and log to DB
 2.  View Weather History    → Formatted table of all records
 3.  View Last Weather Search→ Full detail panel for the most recent entry
 4.  Hottest City Checked    → Record with the highest logged temperature
 5.  Coldest City Checked    → Record with the lowest logged temperature
 6.  Search History by City  → Filter all records by city name (case-insensitive)
 7.  Delete Weather History  → Delete by ID / by city / clear all
 8.  Export Weather History  → Write all records to weather_history.txt
 9.  Statistics Dashboard    → Aggregate stats via SQL COUNT / MAX / MIN / AVG
10.  Exit
```

---

## 🗄️ Database Schema

**Database:** `weather_db` &nbsp;|&nbsp; **Table:** `weather_reports`

| Column | Type | Description |
|--------|------|-------------|
| `id` | `INT AUTO_INCREMENT PK` | Unique record identifier |
| `city` | `VARCHAR(100)` | City name from the API response |
| `country` | `VARCHAR(100)` | Country name |
| `temperature` | `DECIMAL(5,2)` | Temperature in °C |
| `feels_like` | `DECIMAL(5,2)` | Feels-like temperature in °C |
| `humidity` | `INT` | Relative humidity (%) |
| `wind_speed` | `DECIMAL(5,2)` | Wind speed in km/h |
| `condition` | `VARCHAR(100)` | Weather condition text |
| `pressure` | `DECIMAL(6,2)` | Atmospheric pressure (mb) |
| `visibility` | `DECIMAL(5,2)` | Visibility in km |
| `uv_index` | `DECIMAL(3,1)` | UV index |
| `search_date` | `DATE` | Date of the search |
| `search_time` | `TIME` | Time of the search |
| `raw_response` | `TEXT` | Full JSON from the API (for auditing) |

> The database and table are created automatically on first run. You do not need to create them manually.

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).

---

## 🙌 Acknowledgements

- Weather data provided by [WeatherAPI.com](https://www.weatherapi.com/)
- Database connectivity via [mysql-connector-python](https://pypi.org/project/mysql-connector-python/)
# Weather Data Logger System - Phase 2

## Objective
A Python application that retrieves weather data from WeatherAPI, validates it using Regular Expressions (Regex), and stores valid records in MySQL using Python Database Connectivity (PDBC).

## Technologies Used
- Python
- Requests
- Regex
- MySQL
- mysql-connector-python

## Features
- Get current weather by city
- Display weather information
- Regex validation for:
  - City
  - Country
  - Temperature
  - Humidity
  - Wind Speed
  - Weather Condition
- Validation Report
- Prevent invalid database inserts
- Store weather history in MySQL
- View weather history
- Search weather history
- Statistics dashboard
- Export weather history
- Validation log generation

## Database
Database: weather_db

Table: weather_reports

## Run

```bash
pip install -r requirements.txt
python weather_app.py
```#   W e a t h e r A P I - D j a n g o  
 