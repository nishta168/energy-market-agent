from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import requests

BASE_URL = "https://www.smard.de/app/chart_data"
BERLIN = ZoneInfo("Europe/Berlin")

PRICE_ID = 4169
DEMAND_ID = 410
GENERATION_IDS = {
    "solar": 4068,
    "wind_onshore": 4067,
    "wind_offshore": 1225,
    "gas": 4071,
    "lignite": 1223,
    "hard_coal": 4069,
}


def get_json(url):
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return response.json()


def get_series(series_id, region, start_date, end_date):
    """Return the hourly values of one SMARD series, both dates included."""
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)
    if start > end:
        raise ValueError("start_date must not be after end_date")
    values = []

    weeks = get_json(f"{BASE_URL}/{series_id}/{region}/index_hour.json")["timestamps"]
    for week in weeks:
        monday = datetime.fromtimestamp(week / 1000, BERLIN).date()
        next_monday = monday + timedelta(days=7)
        if next_monday <= start or monday > end:
            continue

        data = get_json(f"{BASE_URL}/{series_id}/{region}/{series_id}_{region}_hour_{week}.json")
        for timestamp, value in data["series"]:
            time = datetime.fromtimestamp(timestamp / 1000, BERLIN)
            if start <= time.date() <= end:
                values.append((time.strftime("%Y-%m-%d %H:%M"), value))

    return values


def get_prices(start_date, end_date):
    """Return hourly day-ahead prices in EUR/MWh."""
    return get_series(PRICE_ID, "DE-LU", start_date, end_date)


def get_demand(start_date, end_date):
    """Return hourly electricity demand in Germany in MWh."""
    return get_series(DEMAND_ID, "DE", start_date, end_date)


def get_generation(source, start_date, end_date):
    """Return hourly generation in Germany in MWh for one source, e.g. "solar"."""
    return get_series(GENERATION_IDS[source], "DE", start_date, end_date)


if __name__ == "__main__":
    day = "2026-12-21"
    prices = get_prices(day, day)
    demand = get_demand(day, day)
    solar = get_generation("solar", day, day)

    print("time, price (EUR/MWh), demand (MWh), solar (MWh)")
    for i in range(len(prices)):
        print(prices[i][0], prices[i][1], demand[i][1], solar[i][1])
