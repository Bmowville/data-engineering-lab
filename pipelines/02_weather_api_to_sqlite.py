import math
import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
import requests

DATA_DIR = Path("data")
REPORTS_DIR = Path("reports")

DB_PATH = DATA_DIR / "weather.db"
REPORT_PATH = REPORTS_DIR / "weather_summary.csv"


CITIES = [
    {"city": "New York", "lat": 40.7128, "lon": -74.0060},
    {"city": "Chicago", "lat": 41.8781, "lon": -87.6298},
    {"city": "Dallas", "lat": 32.7767, "lon": -96.7970},
    {"city": "Seattle", "lat": 47.6062, "lon": -122.3321},
]


def fetch_current_weather(lat: float, lon: float) -> dict:
    # Open-Meteo: no API key needed
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current_weather": "true",
        "temperature_unit": "fahrenheit",
        "windspeed_unit": "mph",
    }
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def build_rows() -> pd.DataFrame:
    rows = []
    for c in CITIES:
        payload = fetch_current_weather(c["lat"], c["lon"])
        cw = payload.get("current_weather", {})
        rows.append(
            {
                "captured_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "city": c["city"],
                "latitude": c["lat"],
                "longitude": c["lon"],
                "temperature_f": cw.get("temperature"),
                "windspeed_mph": cw.get("windspeed"),
                "winddirection_deg": cw.get("winddirection"),
                "weathercode": cw.get("weathercode"),
            }
        )
    return pd.DataFrame(rows)


def write_to_sqlite(df: pd.DataFrame, db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        df.to_sql("weather_current", conn, if_exists="append", index=False)


def write_report(db_path: Path, report_path: Path) -> None:
    query = """
    SELECT
      city,
      COUNT(*) AS observations,
      ROUND(AVG(temperature_f), 2) AS avg_temp_f,
      ROUND(AVG(windspeed_mph), 2) AS avg_windspeed_mph,
      MIN(captured_at_utc) AS first_seen_utc,
      MAX(captured_at_utc) AS last_seen_utc
    FROM weather_current
    GROUP BY city
    ORDER BY city;
    """
    with sqlite3.connect(db_path) as conn:
        out = pd.read_sql_query(query, conn)

    report_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(report_path, index=False)


def check_cities(df: pd.DataFrame) -> None:
    expected = {"New York", "Dallas", "Chicago", "Seattle"}
    if len(df) != 4 or set(df["city"]) != expected:
        raise ValueError("Expected one reading for each of the four cities")


def check_measurements(df: pd.DataFrame) -> None:
    for field in ("temperature_f", "windspeed_mph", "winddirection_deg", "weathercode"):
        if not pd.api.types.is_numeric_dtype(df[field]) or not df[field].map(math.isfinite).all():
            raise ValueError(f"Missing or invalid {field}")
    if (df.windspeed_mph < 0).any() or not df.winddirection_deg.between(0, 360).all():
        raise ValueError("Invalid wind reading")
    if not df.weathercode.between(0, 99).all() or not (df.weathercode % 1 == 0).all():
        raise ValueError("Invalid weather code")


def main() -> None:
    stage = "download"
    try:
        df = build_rows()
        stage = "cities"
        check_cities(df)
        stage = "measurements"
        check_measurements(df)
        stage = "storage"
        write_to_sqlite(df, DB_PATH)
        write_report(DB_PATH, REPORT_PATH)
        check_cities(pd.read_csv(REPORT_PATH))
        stage = "passed"
    finally:
        if os.getenv("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
                print(f"outcome={stage}", file=output)

    print(f"Appended rows to {DB_PATH} and updated {REPORT_PATH}")
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
            print("## Weather from [Open-Meteo](https://open-meteo.com/)", file=summary)
            print("| City | Temperature (F) | Wind (mph) | Collected (UTC) |", file=summary)
            print("| --- | ---: | ---: | --- |", file=summary)
            for row in df.itertuples():
                print(f"| {row.city} | {row.temperature_f} | {row.windspeed_mph} | {row.captured_at_utc} |", file=summary)


if __name__ == "__main__":
    main()
