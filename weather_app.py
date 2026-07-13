#!/usr/bin/env python3
"""
Weather Data Logger System
Author: Guntuku Avinash
Description: Retrieves current weather details from WeatherAPI.com, logs each
             search to a MySQL database, and provides a feature-rich interactive
             console interface with history, statistics, export, and deletion tools.
"""

from dataclasses import fields
from dataclasses import fields
import os
import sys
import json
import datetime
import re

failed_validations = 0

def validate_city(city):
    return bool(re.fullmatch(r"^[A-Za-z]+(?:[ .][A-Za-z]+)*$", city))

def validate_country(country):
    return bool(re.fullmatch(r"^[A-Za-z]+(?:[ ][A-Za-z]+)*$", country))

def validate_temperature(temp):
    return bool(re.fullmatch(r"^-?\d+(\.\d+)?$", str(temp)))

def validate_humidity(humidity):
    return bool(re.fullmatch(r"^\d+$", str(humidity)))

def validate_wind_speed(speed):
    return bool(re.fullmatch(r"^\d+(\.\d+)?$", str(speed)))

def validate_condition(condition):
    return bool(re.fullmatch(r"^[A-Za-z]+(?:[ ][A-Za-z]+)*$", condition))

def validate_weather_data(fields):
    return (
        validate_city(fields["city"]) and
        validate_country(fields["country"]) and
        validate_temperature(fields["temperature"]) and
        validate_humidity(fields["humidity"]) and
        validate_wind_speed(fields["wind_speed"]) and
        validate_condition(fields["condition"])
    )

# ==========================================
# Graceful Dependency Check
# ==========================================

try:
    import requests
    import mysql.connector
    from mysql.connector import Error
except ImportError as e:
    print("\n" + "=" * 60)
    print("  [ERROR] Missing required dependencies.")
    print(f"  Missing module: {e.name}")
    print("  Please install them by running:")
    print("    pip install requests mysql-connector-python")
    print("=" * 60 + "\n")
    sys.exit(1)


# ==========================================
# Constants
# ==========================================

CONFIG_FILE     = "weather_config.json"
EXPORT_FILE     = "weather_history.txt"
DB_NAME         = "weather_db"
TABLE_NAME      = "weather_reports"
API_BASE_URL    = "http://api.weatherapi.com/v1/current.json"
REQUEST_TIMEOUT = 10  # seconds


# ==========================================
# Section 0: Configuration Management
# ==========================================

def load_config():
    """
    Loads configuration from environment variables first, then falls back
    to the local JSON config file for any missing values.

    Returns:
        dict: Configuration dictionary with keys:
              api_key, db_host, db_user, db_password, db_port.
    """
    config = {
        "api_key":     os.getenv("WEATHER_API_KEY"),
        "db_host":     os.getenv("DB_HOST"),
        "db_user":     os.getenv("DB_USER"),
        "db_password": os.getenv("DB_PASSWORD"),
        "db_port":     os.getenv("DB_PORT"),
    }

    # If all values came from environment variables, no file needed
    if all(config.values()):
        return config

    # Supplement missing values from the config file
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                file_config = json.load(f)
            for key, value in config.items():
                if not value:
                    config[key] = file_config.get(key)
        except (OSError, json.JSONDecodeError, KeyError) as e:
            print(f"[Warning] Could not read {CONFIG_FILE}: {e}")

    return config


def save_config(config):
    """
    Persists the current configuration dictionary to the local JSON file.

    Args:
        config (dict): Configuration values to save.

    Returns:
        bool: True if saved successfully, False otherwise.
    """
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4)
        print(f"[Info] Configuration saved to '{CONFIG_FILE}'.")
        return True
    except (OSError, TypeError) as e:
        print(f"[Error] Could not save configuration: {e}")
        return False


def create_gitignore():
    """
    Creates a .gitignore file to prevent sensitive credentials and
    generated files from being accidentally committed to version control.
    """
    if not os.path.exists(".gitignore"):
        try:
            with open(".gitignore", "w", encoding="utf-8") as f:
                f.write(f"{CONFIG_FILE}\n")
                f.write(f"{EXPORT_FILE}\n")
                f.write("__pycache__/\n")
                f.write("*.pyc\n")
            print("[Info] Created .gitignore to protect your credentials.")
        except OSError:
            pass  # Non-critical — silently skip


def setup_interactive_config():
    """
    Checks for missing configuration values and interactively prompts the
    user to supply them. Saves the resulting config and sets up .gitignore.

    Returns:
        dict: Fully populated (or best-effort) configuration dictionary.
    """
    config = load_config()
    needs_setup = False

    if not config.get("api_key"):
        needs_setup = True
        print("\n" + "-" * 40)
        print("  WeatherAPI.com Setup")
        print("-" * 40)
        print("  Get a free API key at: https://www.weatherapi.com/")
        config["api_key"] = input("  Enter your WeatherAPI Key: ").strip()

    if not config.get("db_host"):
        needs_setup = True
        print("\n" + "-" * 40)
        print("  MySQL Database Setup")
        print("-" * 40)
        config["db_host"]     = input("  MySQL Host     [default: localhost]: ").strip() or "localhost"
        config["db_user"]     = input("  MySQL User     [default: root]:      ").strip() or "root"
        config["db_password"] = input("  MySQL Password:                       ").strip()
        config["db_port"]     = input("  MySQL Port     [default: 3306]:      ").strip() or "3306"

    if needs_setup:
        save_config(config)
        create_gitignore()

    return config


# ==========================================
# Section 1: Database Connection & Setup
# ==========================================

def get_db_connection(config, use_db=True):
    """
    Creates and returns a MySQL connection using the provided configuration.

    Args:
        config  (dict): Configuration dictionary with DB credentials.
        use_db  (bool): If True, connects directly to weather_db.
                        If False, connects to the server without selecting a DB
                        (used during initial database creation).

    Returns:
        mysql.connector.connection: Active database connection object.

    Raises:
        mysql.connector.Error: Propagates any connection error to the caller.
    """
    return mysql.connector.connect(
        host=config.get("db_host", "localhost"),
        user=config.get("db_user", "root"),
        password=config.get("db_password", ""),
        port=int(config.get("db_port", 3306)),
        database=DB_NAME if use_db else None,
    )


def init_database(config):
    """
    Ensures the weather_db database and weather_reports table both exist,
    creating them if necessary. Runs in two phases:
      Phase 1 — Connect without a database to CREATE DATABASE IF NOT EXISTS.
      Phase 2 — Connect to weather_db to CREATE TABLE IF NOT EXISTS.

    Args:
        config (dict): Configuration dictionary with DB credentials.

    Returns:
        bool: True if initialization succeeded, False otherwise.
    """
    conn = None
    try:
        # Phase 1: Create the database itself
        conn = get_db_connection(config, use_db=False)
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
        cursor.close()
        conn.close()

        # Phase 2: Create the weather_reports table inside weather_db
        conn = get_db_connection(config, use_db=True)
        cursor = conn.cursor()

        create_table_sql = f"""
        CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
            id            INT AUTO_INCREMENT PRIMARY KEY,
            city          VARCHAR(100)    NOT NULL,
            country       VARCHAR(100)    NOT NULL,
            temperature   DECIMAL(5, 2)  NOT NULL,
            feels_like    DECIMAL(5, 2)  NOT NULL,
            humidity      INT            NOT NULL,
            wind_speed    DECIMAL(5, 2)  NOT NULL,
            `condition`   VARCHAR(100)   NOT NULL,
            pressure      DECIMAL(6, 2)  NOT NULL,
            visibility    DECIMAL(5, 2)  NOT NULL,
            uv_index      DECIMAL(3, 1)  NOT NULL,
            search_date   DATE           NOT NULL,
            search_time   TIME           NOT NULL,
            raw_response  TEXT           NOT NULL
        )
        """
        cursor.execute(create_table_sql)
        conn.commit()
        cursor.close()
        conn.close()
        return True

    except Error as err:
        print(f"\n[ERROR] Database initialization failed: {err}")
        print("  → Verify that your MySQL server is running and credentials are correct.")
        if conn and conn.is_connected():
            conn.close()
        return False


# ==========================================
# Section 2: Weather API Caller
# ==========================================

def fetch_weather(city, api_key):
    """
    Calls the WeatherAPI.com /current.json endpoint for the given city and
    returns the parsed JSON response as a Python dictionary.

    Args:
        city    (str): Name of the city to look up.
        api_key (str): WeatherAPI.com API key.

    Returns:
        dict | None: Parsed weather data on success, None on any error.
    """
    params = {"key": api_key, "q": city}

    try:
        response = requests.get(API_BASE_URL, params=params, timeout=REQUEST_TIMEOUT)

        if response.status_code == 200:
            return response.json()

        if response.status_code == 400:
            message = response.json().get("error", {}).get("message", "Invalid location.")
            print(f"\n[Error] API Error: {message}")

        elif response.status_code == 401:
            print("\n[Error] API Error: Unauthorized. Your API key may be invalid.")

        elif response.status_code == 403:
            print("\n[Error] API Error: Access denied. Check your API key permissions.")

        elif response.status_code == 429:
            print("\n[Error] API Error: Rate limit exceeded. Please wait before retrying.")

        else:
            print(f"\n[Error] Unexpected API response: HTTP {response.status_code}")

    except requests.exceptions.Timeout:
        print("\n[Error] The request timed out. Please check your internet connection.")
    except requests.exceptions.ConnectionError:
        print("\n[Error] Network error. Please verify you are connected to the internet.")
    except requests.exceptions.RequestException as e:
        print(f"\n[Error] An unexpected network error occurred: {e}")
    except ValueError:
        print("\n[Error] Could not parse the API response as JSON.")

    return None


# ==========================================
# Section 3: Data Extraction Helper
# ==========================================

def extract_weather_fields(weather_data):
    """
    Extracts all relevant fields from the raw WeatherAPI JSON response into a
    flat, typed dictionary for easy use throughout the application.

    Args:
        weather_data (dict): Raw parsed JSON from the WeatherAPI response.

    Returns:
        dict: Flat dictionary containing all weather fields.
    """
    location = weather_data.get("location", {})
    current  = weather_data.get("current", {})

    return {
        "city":        location.get("name",    "Unknown"),
        "country":     location.get("country", "Unknown"),
        "region":      location.get("region",  ""),
        "temperature": current.get("temp_c",       0.0),
        "feels_like":  current.get("feelslike_c",  0.0),
        "humidity":    current.get("humidity",     0),
        "wind_speed":  current.get("wind_kph",     0.0),
        "condition":   current.get("condition", {}).get("text", "Unknown"),
        "pressure":    current.get("pressure_mb",  0.0),
        "visibility":  current.get("vis_km",       0.0),
        "uv_index":    current.get("uv",           0.0),
    }


# ==========================================
# Section 4: Database Write — Insert
# ==========================================

def insert_weather_data(config, weather_data):
    """
    Inserts a complete weather report record into the weather_reports table.
    Captures the current date and time at the moment of insertion and stores
    the full raw JSON response for auditability.

    Args:
        config       (dict): Database configuration dictionary.
        weather_data (dict): Raw parsed JSON from the WeatherAPI response.

    Returns:
        bool: True if the record was inserted successfully, False otherwise.
    """
    try:
        conn   = get_db_connection(config, use_db=True)
        cursor = conn.cursor()

        now         = datetime.datetime.now()
        fields      = extract_weather_fields(weather_data)
        raw_json    = json.dumps(weather_data)

        insert_sql = f"""
        INSERT INTO {TABLE_NAME} (
            city, country, temperature, feels_like, humidity,
            wind_speed, `condition`, pressure, visibility, uv_index,
            search_date, search_time, raw_response
        ) VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s
        )
        """

        values = (
            fields["city"],       fields["country"],   fields["temperature"],
            fields["feels_like"], fields["humidity"],  fields["wind_speed"],
            fields["condition"],  fields["pressure"],  fields["visibility"],
            fields["uv_index"],   now.date(),          now.strftime("%H:%M:%S"),
            raw_json,
        )

        cursor.execute(insert_sql, values)
        conn.commit()
        cursor.close()
        conn.close()
        return True

    except Error as e:
        print(f"[Error] Failed to save weather record to database: {e}")
        return False


# ==========================================
# Section 5: Database Read — History Views
# ==========================================

def view_history(config):
    """
    Retrieves and displays all weather search records from the database in a
    formatted table sorted by insertion order (oldest to newest).

    Args:
        config (dict): Database configuration dictionary.
    """
    try:
        conn   = get_db_connection(config, use_db=True)
        cursor = conn.cursor()
        cursor.execute(f"""
            SELECT id, city, country, temperature, `condition`, search_date, search_time
            FROM {TABLE_NAME}
            ORDER BY id ASC
        """)
        rows = cursor.fetchall()
        cursor.close()
        conn.close()

        if not rows:
            print("\n  No weather searches have been recorded yet.")
            return

        print("\n" + "=" * 90)
        print(f"  {'ID':<5} | {'City':<18} | {'Country':<18} | {'Temp':>6} | {'Condition':<20} | {'Date & Time'}")
        print("=" * 90)
        for row in rows:
            rec_id, city, country, temp, cond, s_date, s_time = row
            print(f"  {rec_id:<5} | {city:<18} | {country:<18} | {float(temp):>5.1f}°C | {cond:<20} | {s_date} {str(s_time)[:8]}")
        print("=" * 90)
        print(f"  Total records: {len(rows)}")
        print("=" * 90)

    except Error as e:
        print(f"[Error] Could not retrieve weather history: {e}")


def view_last_search(config):
    """
    Retrieves and displays the full detail panel for the single most recently
    inserted weather record (highest id).

    Args:
        config (dict): Database configuration dictionary.
    """
    try:
        conn   = get_db_connection(config, use_db=True)
        cursor = conn.cursor()
        cursor.execute(f"""
            SELECT id, city, country, temperature, feels_like, humidity,
                   wind_speed, `condition`, pressure, visibility, uv_index,
                   search_date, search_time
            FROM {TABLE_NAME}
            ORDER BY id DESC
            LIMIT 1
        """)
        row = cursor.fetchone()
        cursor.close()
        conn.close()

        if not row:
            print("\n  No records found in history.")
            return

        (rec_id, city, country, temp, feels, humidity,
         wind, cond, pressure, visibility, uv, s_date, s_time) = row

        print("\n" + "-" * 42)
        print("         LAST WEATHER SEARCH")
        print("-" * 42)
        print(f"  Record ID    : {rec_id}")
        print(f"  City         : {city}, {country}")
        print(f"  Temperature  : {float(temp):.1f}°C  (Feels like: {float(feels):.1f}°C)")
        print(f"  Condition    : {cond}")
        print(f"  Humidity     : {humidity}%")
        print(f"  Wind Speed   : {float(wind):.1f} km/h")
        print(f"  Pressure     : {float(pressure):.0f} mb")
        print(f"  Visibility   : {float(visibility):.1f} km")
        print(f"  UV Index     : {float(uv):.1f}")
        print(f"  Logged On    : {s_date} at {str(s_time)[:8]}")
        print("-" * 42)

    except Error as e:
        print(f"[Error] Could not retrieve last search: {e}")


def view_hottest_city(config):
    """
    Queries the database for the single record with the highest recorded
    temperature and displays it in a formatted detail panel.

    Args:
        config (dict): Database configuration dictionary.
    """
    try:
        conn   = get_db_connection(config, use_db=True)
        cursor = conn.cursor()
        cursor.execute(f"""
            SELECT city, country, temperature, `condition`, search_date, search_time
            FROM {TABLE_NAME}
            ORDER BY temperature DESC
            LIMIT 1
        """)
        row = cursor.fetchone()
        cursor.close()
        conn.close()

        if not row:
            print("\n  No records found in history.")
            return

        city, country, temp, cond, s_date, s_time = row
        print("\n" + "-" * 42)
        print("          HOTTEST CITY CHECKED")
        print("-" * 42)
        print(f"  City         : {city}")
        print(f"  Country      : {country}")
        print(f"  Temperature  : {float(temp):.1f}°C")
        print(f"  Condition    : {cond}")
        print(f"  Logged On    : {s_date} {str(s_time)[:8]}")
        print("-" * 42)

    except Error as e:
        print(f"[Error] Could not retrieve hottest city: {e}")


def view_coldest_city(config):
    """
    Queries the database for the single record with the lowest recorded
    temperature and displays it in a formatted detail panel.

    Args:
        config (dict): Database configuration dictionary.
    """
    try:
        conn   = get_db_connection(config, use_db=True)
        cursor = conn.cursor()
        cursor.execute(f"""
            SELECT city, country, temperature, `condition`, search_date, search_time
            FROM {TABLE_NAME}
            ORDER BY temperature ASC
            LIMIT 1
        """)
        row = cursor.fetchone()
        cursor.close()
        conn.close()

        if not row:
            print("\n  No records found in history.")
            return

        city, country, temp, cond, s_date, s_time = row
        print("\n" + "-" * 42)
        print("          COLDEST CITY CHECKED")
        print("-" * 42)
        print(f"  City         : {city}")
        print(f"  Country      : {country}")
        print(f"  Temperature  : {float(temp):.1f}°C")
        print(f"  Condition    : {cond}")
        print(f"  Logged On    : {s_date} {str(s_time)[:8]}")
        print("-" * 42)

    except Error as e:
        print(f"[Error] Could not retrieve coldest city: {e}")


def _print_statistics(stats_row):
    """
    Renders the statistics dashboard panel from a tuple of aggregate values.

    Args:
        stats_row (tuple): (total, max_t, min_t, avg_t, max_h, avg_h, avg_w, avg_uv)
    """
    total, max_t, min_t, avg_t, max_h, avg_h, avg_w, avg_uv = stats_row
    print("\n" + "=" * 44)
    print("          WEATHER LOG STATISTICS")
    print("=" * 44)
    print(f"  Total Searches Logged  : {total}")
    print(f"  Highest Temperature    : {float(max_t):.1f}°C")
    print(f"  Lowest  Temperature    : {float(min_t):.1f}°C")
    print(f"  Average Temperature    : {float(avg_t):.2f}°C")
    print(f"  Highest Humidity       : {int(max_h)}%")
    print(f"  Average Humidity       : {float(avg_h):.1f}%")
    print(f"  Average Wind Speed     : {float(avg_w):.1f} km/h")
    print(f"  Average UV Index       : {float(avg_uv):.1f}")
    print("=" * 44)


def view_statistics(config):
    """
    Computes and displays aggregate statistics for all weather searches stored
    in the database using SQL aggregate functions (COUNT, MAX, MIN, AVG).

    Args:
        config (dict): Database configuration dictionary.
    """
    try:
        conn   = get_db_connection(config, use_db=True)
        cursor = conn.cursor()
        cursor.execute(f"""
            SELECT
                COUNT(*)            AS total_searches,
                MAX(temperature)    AS max_temp,
                MIN(temperature)    AS min_temp,
                AVG(temperature)    AS avg_temp,
                MAX(humidity)       AS max_humidity,
                AVG(humidity)       AS avg_humidity,
                AVG(wind_speed)     AS avg_wind,
                AVG(uv_index)       AS avg_uv
            FROM {TABLE_NAME}
        """)
        row = cursor.fetchone()
        cursor.close()
        conn.close()

        if not row or row[0] == 0:
            print("\n  No records available to compile statistics.")
            return

        _print_statistics(row)

    except Error as e:
        print(f"[Error] Could not load statistics: {e}")


# ==========================================
# Section 6: Database Write — Deletion
# ==========================================

def delete_history(config):
    """
    Presents a sub-menu allowing the user to delete weather records with
    three levels of granularity:
      1. A single record by its numeric ID.
      2. All records matching a specific city name (case-insensitive).
      3. The entire weather_reports table (with confirmation prompt).

    Args:
        config (dict): Database configuration dictionary.
    """
    print("\n" + "-" * 38)
    print("       DELETE WEATHER HISTORY")
    print("-" * 38)
    print("  1. Delete a record by ID")
    print("  2. Delete all records for a City")
    print("  3. Clear ALL history")
    print("  4. Cancel")
    print("-" * 38)

    choice = input("  Select an option (1-4): ").strip()

    if choice == "4" or not choice:
        print("  Deletion cancelled.")
        return

    conn   = None
    cursor = None

    try:
        conn   = get_db_connection(config, use_db=True)
        cursor = conn.cursor()

        if choice == "1":
            rec_id = input("  Enter Record ID to delete: ").strip()
            if not rec_id.isdigit():
                print("  [Error] Record ID must be a positive integer.")
                return

            cursor.execute(f"SELECT id FROM {TABLE_NAME} WHERE id = %s", (rec_id,))
            if not cursor.fetchone():
                print(f"  [Error] No record found with ID {rec_id}.")
            else:
                cursor.execute(f"DELETE FROM {TABLE_NAME} WHERE id = %s", (rec_id,))
                conn.commit()
                print(f"  [Success] Record ID {rec_id} deleted successfully.")

        elif choice == "2":
            city_name = input("  Enter City Name to delete: ").strip()
            if not city_name:
                print("  [Error] City name cannot be empty.")
                return

            cursor.execute(
                f"SELECT COUNT(*) FROM {TABLE_NAME} WHERE LOWER(city) = LOWER(%s)",
                (city_name,)
            )
            count = cursor.fetchone()[0]

            if count == 0:
                print(f"  [Error] No records found for city '{city_name}'.")
            else:
                cursor.execute(
                    f"DELETE FROM {TABLE_NAME} WHERE LOWER(city) = LOWER(%s)",
                    (city_name,)
                )
                conn.commit()
                print(f"  [Success] Deleted {count} record(s) for city '{city_name}'.")

        elif choice == "3":
            confirm = input("  Are you sure you want to delete ALL history? (y/N): ").strip().lower()
            if confirm == "y":
                cursor.execute(f"DELETE FROM {TABLE_NAME}")
                conn.commit()
                print("  [Success] All weather history has been cleared.")
            else:
                print("  Deletion cancelled.")

        else:
            print("  [Error] Invalid option. Please choose 1–4.")

    except Error as e:
        print(f"  [Error] Database operation failed: {e}")

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# Section 7: File Export
# ==========================================

def export_history(config, filename=EXPORT_FILE):
    """
    Reads all weather records from the database and writes them to a plain-text
    file in a human-readable format. Creates or overwrites the export file.

    Args:
        config   (dict): Database configuration dictionary.
        filename (str):  Path to the output text file. Defaults to EXPORT_FILE.
    """
    try:
        conn   = get_db_connection(config, use_db=True)
        cursor = conn.cursor()
        cursor.execute(f"""
            SELECT city, country, temperature, `condition`,
                   humidity, wind_speed, search_date, search_time
            FROM {TABLE_NAME}
            ORDER BY id ASC
        """)
        rows = cursor.fetchall()
        cursor.close()
        conn.close()

        if not rows:
            print("\n  No records found to export.")
            return

        with open(filename, "w", encoding="utf-8") as f:
            f.write("Weather History Export\n")
            f.write(f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 50 + "\n\n")
            for row in rows:
                city, country, temp, cond, humidity, wind, s_date, s_time = row
                f.write(f"City       : {city}, {country}\n")
                f.write(f"Temperature: {float(temp):.1f}°C\n")
                f.write(f"Condition  : {cond}\n")
                f.write(f"Humidity   : {humidity}%\n")
                f.write(f"Wind Speed : {float(wind):.1f} km/h\n")
                f.write(f"Logged On  : {s_date} at {str(s_time)[:8]}\n")
                f.write("-" * 50 + "\n\n")

        print(f"\n  [Success] Exported {len(rows)} record(s) to '{filename}'.")

    except Error as e:
        print(f"  [Error] Database error during export: {e}")
    except IOError as e:
        print(f"  [Error] Could not write export file: {e}")


# ==========================================
# Section 8: Search City Weather (Flow)
# ==========================================

def display_weather_report(fields):
    """
    Prints a formatted weather report panel to the console using the extracted
    weather fields dictionary.

    Args:
        fields (dict): Flat weather fields dictionary from extract_weather_fields().
    """
    print("\n" + "-" * 42)
    print("              Weather Report")
    print("-" * 42)
    print(f"  City        : {fields['city']}, {fields['country']}")
    if fields["region"]:
        print(f"  Region      : {fields['region']}")
    print(f"  Temperature : {fields['temperature']:.1f}°C")
    print(f"  Feels Like  : {fields['feels_like']:.1f}°C")
    print(f"  Condition   : {fields['condition']}")
    print(f"  Humidity    : {fields['humidity']}%")
    print(f"  Wind Speed  : {fields['wind_speed']:.1f} km/h")
    print(f"  Pressure    : {fields['pressure']:.0f} mb")
    print(f"  Visibility  : {fields['visibility']:.1f} km")
    print(f"  UV Index    : {fields['uv_index']:.1f}")
    print("-" * 42)


def check_weather_flow(config):
    """
    Orchestrates the complete Check Weather user flow:
      1. Prompts the user for a city name (with validation).
      2. Calls the WeatherAPI.
      3. Extracts and displays the weather report.
      4. Saves the record to the MySQL database.

    Args:
        config (dict): Full configuration dictionary (API key + DB credentials).
    """
    city = input("\n  Enter City Name: ").strip()
    if not city:
        print("  [Error] City name cannot be empty.")
        return

    print(f"\n  Fetching weather for '{city}'...")
    weather_data = fetch_weather(city, config["api_key"])

    if not weather_data:
        # Specific error already printed inside fetch_weather()
        return

    fields = extract_weather_fields(weather_data)
    display_weather_report(fields)

    print("\nValidation Report")

    print("City Validation        :", "Passed" if validate_city(fields["city"]) else "Failed")
    print("Country Validation     :", "Passed" if validate_country(fields["country"]) else "Failed")
    print("Temperature Validation :", "Passed" if validate_temperature(fields["temperature"]) else "Failed")
    print("Humidity Validation    :", "Passed" if validate_humidity(fields["humidity"]) else "Failed")
    print("Wind Speed Validation  :", "Passed" if validate_wind_speed(fields["wind_speed"]) else "Failed")
    print("Condition Validation   :", "Passed" if validate_condition(fields["condition"]) else "Failed")

    global failed_validations

    print("\nSaving to database...")
    with open("validation_log.txt", "a") as file:

        file.write(f"{datetime.datetime.now()}\n")
        file.write(f"{fields['city']}\n")

        if validate_weather_data(fields):
            file.write("PASSED\n\n")
        else:
            file.write("FAILED\n\n")

    if validate_weather_data(fields):

        if insert_weather_data(config, weather_data):
            print("Weather record logged successfully.")

    else:

        failed_validations += 1

    print("Validation Failed")
    print("Record Not Saved")


# ==========================================
# Section 9: Search by City Name (Filter)
# ==========================================

def search_city_history(config):
    """
    Prompts the user for a city name and retrieves all historical records
    matching that city (case-insensitive) from the database.

    Args:
        config (dict): Database configuration dictionary.
    """
    city_name = input("\n  Enter City Name to search: ").strip()
    if not city_name:
        print("  [Error] City name cannot be empty.")
        return

    try:
        conn   = get_db_connection(config, use_db=True)
        cursor = conn.cursor()
        cursor.execute(f"""
            SELECT id, city, country, temperature, `condition`, search_date, search_time
            FROM {TABLE_NAME}
            WHERE LOWER(city) = LOWER(%s)
            ORDER BY id ASC
        """, (city_name,))
        rows = cursor.fetchall()
        cursor.close()
        conn.close()

        if not rows:
            print(f"\n  No records found for city '{city_name}'.")
            return

        print(f"\n  Search results for: '{city_name}'")
        print("=" * 90)
        print(f"  {'ID':<5} | {'City':<18} | {'Country':<18} | {'Temp':>6} | {'Condition':<20} | {'Date & Time'}")
        print("=" * 90)
        for row in rows:
            rec_id, city, country, temp, cond, s_date, s_time = row
            print(f"  {rec_id:<5} | {city:<18} | {country:<18} | {float(temp):>5.1f}°C | {cond:<20} | {s_date} {str(s_time)[:8]}")
        print("=" * 90)
        print(f"  Matches found: {len(rows)}")
        print("=" * 90)

    except Error as e:
        print(f"  [Error] Could not search history: {e}")


# ==========================================
# Section 10: Main Menu & Application Loop
# ==========================================

def print_welcome():
    """
    Displays the application welcome banner on startup.
    """
    print("\n" + "=" * 50)
    print("    Welcome to the Weather Data Logger System")
    print("=" * 50)


def print_menu():
    """
    Renders the numbered main menu to the console.
    """
    print("\n" + "=" * 48)
    print("                    MENU")
    print("=" * 48)
    print("   1.  Check Weather")
    print("   2.  View Weather History")
    print("   3.  View Last Weather Search")
    print("   4.  Hottest City Checked")
    print("   5.  Coldest City Checked")
    print("   6.  Search History by City")
    print("   7.  Delete Weather History")
    print("   8.  Export Weather History")
    print("   9.  Statistics Dashboard")
    print("  10.  Exit")
    print("=" * 48)


def _dispatch_view_options(choice, config):
    """
    Handles view/read menu options (2–5, 6, 9) to keep handle_menu_choice concise.

    Args:
        choice (str):  User's menu selection.
        config (dict): Full configuration dictionary.

    Returns:
        bool: True if a valid option was matched, False if choice was not handled here.
    """
    view_map = {
        "2": view_history,
        "3": view_last_search,
        "4": view_hottest_city,
        "5": view_coldest_city,
        "6": search_city_history,
        "9": view_statistics,
    }
    if choice in view_map:
        view_map[choice](config)
        return True
    return False


def handle_menu_choice(choice, config):
    """
    Dispatches the user's menu selection to the appropriate handler function.
    View options are further delegated to _dispatch_view_options() to keep
    branch count manageable.

    Args:
        choice (str):  The raw string input from the user.
        config (dict): Full configuration dictionary passed to all handlers.

    Returns:
        bool: False if the user chose to exit (option 10), True otherwise.
    """
    if choice == "1":
        check_weather_flow(config)
    elif choice == "7":
        delete_history(config)
    elif choice == "8":
        export_history(config)
    elif choice == "10":
        print(f"\nTotal Failed Validations: {failed_validations}")
        print("\nThank you for using Weather Data Logger System. Goodbye!\n")
        return False
    elif not _dispatch_view_options(choice, config):
        print("\n  [Invalid Selection] Please choose a number between 1 and 10.")

    return True


def main():
    """
    Application entry point. Runs the full startup sequence:
      1. Display welcome banner.
      2. Load / interactively set up configuration.
      3. Validate the API key is present.
      4. Initialize the database and table schema.
      5. Enter the interactive menu loop until the user exits.
    """
    print_welcome()

    # Step 1: Configuration
    config = setup_interactive_config()
    if not config.get("api_key"):
        print("\n  [Fatal] API key is missing. Please re-run and enter your WeatherAPI key.")
        sys.exit(1)

    # Step 2: Database Initialization
    print("\n  Initializing database connection...")
    if not init_database(config):
        print("  [Fatal] Could not initialize database. Please check your MySQL setup and try again.")
        sys.exit(1)
    print("  [Success] Connected to MySQL — schema verified.")

    # Step 3: Interactive Menu Loop
    running = True
    while running:
        print_menu()
        choice  = input("  Enter choice (1-10): ").strip()
        running = handle_menu_choice(choice, config)


# ==========================================
# Entry Point Guard
# ==========================================

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Process interrupted by user. Exiting.\n")
        sys.exit(0)
