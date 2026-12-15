import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Set up retry strategy
retry_strategy = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"],
)

session = requests.Session()
adapter = HTTPAdapter(max_retries=retry_strategy)

session.mount("https://", adapter)
session.mount("http://", adapter)


def fetch_indicator(code, start, end):
    """
    Fetch a World Bank indicator for all countries
    within the specified year range.
    """
    url = f"https://api.worldbank.org/v2/country/all/indicator/{code}"

    params = {
        "date": f"{start}:{end}",
        "format": "json",
        "per_page": 1000,
        "page": 1,
    }

    response = session.get(url, params=params, timeout=60)
    response.raise_for_status()
    payload = response.json()

    observations = payload[1]

    total_pages = payload[0]["pages"]

    for page in range(2, total_pages + 1):
        params["page"] = page

        response = session.get(url, params=params, timeout=60)
        response.raise_for_status()
        payload = response.json()

        observations.extend(payload[1])
    records = []
    for item in observations:
        record = {
            "iso3": item["countryiso3code"],
            "country": item["country"]["value"],
            "year": int(item["date"]),
            "value": item["value"],
        }

        records.append(record)
    
    df = pd.DataFrame(records)
    return df

if __name__ == "__main__":
    df = fetch_indicator("SP.DYN.LE00.IN", 2023, 2023)
    print(df.head())
    print(df.shape)