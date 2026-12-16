import json
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

START_YEAR = 2000
END_YEAR = 2025

RAW_ROOT = PROJECT_ROOT / "data" / "raw"
PROCESSED_ROOT = PROJECT_ROOT / "data" / "processed"

INDICATORS = {
    "SH.DYN.MORT": "Under-five mortality rate",
    "SP.DYN.LE00.IN": "Life expectancy at birth",
    "SH.XPD.CHEX.GD.ZS": "Current health expenditure (% of GDP)",
    "NY.GDP.PCAP.KD": "GDP per capita (constant US$)",
    "SH.IMM.MEAS": "Measles immunization",
    "SH.H2O.BASW.ZS": "People using at least basic drinking water services",
    "SP.URB.TOTL.IN.ZS": "Urban population (% of total)",
}

# Preserve the full candidate list for documentation.
ALL_CANDIDATE_INDICATORS = {
    **INDICATORS,
    "SH.MED.PHYS.ZS": "Physicians per 1,000 people",
    "SH.STA.BRTC.ZS": "Births attended by skilled health staff",
    "SE.SEC.ENRR.FE": "School enrollment, secondary, female (%)",
}


# --------------------------------------------------
# HTTP SESSION
# --------------------------------------------------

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


# --------------------------------------------------
# RAW DATA HELPERS
# --------------------------------------------------


def save_json(data, path):
    """Save an API response as formatted JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def fetch_all_pages(url, params, raw_directory, filename):
    """
    Fetch every page from a paginated World Bank API endpoint.
    Save each original JSON response before processing it.
    """
    all_records = []
    page = 1

    while True:
        params["page"] = page

        response = session.get(
            url,
            params=params,
            timeout=60,
        )
        response.raise_for_status()

        payload = response.json()

        if not isinstance(payload, list) or len(payload) < 2:
            raise ValueError(f"Unexpected API response from {url}")

        metadata = payload[0]
        records = payload[1] or []

        raw_path = raw_directory / f"{filename}_page_{page}.json"
        save_json(payload, raw_path)

        all_records.extend(records)

        total_pages = int(metadata.get("pages", 1))

        print(f"  Retrieved page {page}/{total_pages}: {len(records)} records")

        if page >= total_pages:
            break

        page += 1

    return all_records


# --------------------------------------------------
# INDICATOR METADATA
# --------------------------------------------------


def validate_indicator(code):
    """Retrieve metadata for a World Bank indicator."""
    url = f"https://api.worldbank.org/v2/indicator/{code}"

    response = session.get(
        url,
        params={"format": "json", "per_page": 1},
        timeout=60,
    )
    response.raise_for_status()

    payload = response.json()

    if len(payload) < 2 or not payload[1]:
        raise ValueError(f"No metadata returned for {code}")

    metadata = payload[1][0]

    return {
        "code": metadata["id"],
        "name": metadata["name"],
        "unit": metadata.get("unit", ""),
        "source": (metadata.get("source") or {}).get("value", ""),
    }


# --------------------------------------------------
# COUNTRY METADATA
# --------------------------------------------------


def fetch_country_metadata(raw_directory):
    """Fetch and save all World Bank country metadata pages."""
    url = "https://api.worldbank.org/v2/country"

    params = {
        "format": "json",
        "per_page": 400,
    }

    records = fetch_all_pages(
        url,
        params,
        raw_directory,
        "countries",
    )

    country_records = []

    for item in records:
        country_records.append(
            {
                "country": item["name"],
                "iso2": item["iso2Code"],
                "region": item["region"]["value"],
                "income_group": item["incomeLevel"]["value"],
            }
        )

    return pd.DataFrame(country_records)


def clean_country_metadata(df):
    """Remove World Bank aggregate entities."""
    df = df.copy()

    df["region"] = df["region"].str.strip()

    df = df[
        (df["region"] != "Aggregates") & df["iso2"].notna() & (df["iso2"] != "")
    ].copy()

    return df.reset_index(drop=True)


# --------------------------------------------------
# INDICATOR OBSERVATIONS
# --------------------------------------------------


def fetch_indicator(code, raw_directory):
    """Fetch all observations for one indicator."""
    url = f"https://api.worldbank.org/v2/country/all/indicator/{code}"

    params = {
        "date": f"{START_YEAR}:{END_YEAR}",
        "format": "json",
        "per_page": 1000,
    }

    records = fetch_all_pages(
        url,
        params,
        raw_directory,
        code,
    )

    observations = []

    for item in records:
        observations.append(
            {
                "iso3": item["countryiso3code"],
                "country": item["country"]["value"],
                "year": int(item["date"]),
                "value": item["value"],
            }
        )

    return pd.DataFrame(observations)


# --------------------------------------------------
# DATA CLEANING AND PANEL CONSTRUCTION
# --------------------------------------------------


def build_long_dataset(
    country_metadata,
    indicator_metadata,
    raw_directory,
):
    """Build a tidy country-year-indicator dataset."""
    long_frames = []

    for code, description in INDICATORS.items():
        print(f"\nFetching indicator: {code} - {description}")

        observations = fetch_indicator(code, raw_directory)

        merged = observations.merge(
            country_metadata[["country", "region", "income_group"]],
            on="country",
            how="left",
            indicator=True,
            validate="many_to_one",
        )

        unmatched = merged[merged["_merge"] == "left_only"]

        if not unmatched.empty:
            country_series = cast(pd.Series, unmatched["country"])
            names = country_series.unique().tolist()
            print(f"  Excluding {len(unmatched)} aggregate or unmatched observations.")
            print(f"  Unmatched entities: {len(names)}")

        # Keep only observations matched to individual economies.
        individual = merged[
            (merged["_merge"] == "both")
            & merged["iso3"].notna()
            & (merged["iso3"] != "")
        ].copy()

        individual = individual.drop(columns=["_merge"])

        individual["indicator_code"] = code
        individual["indicator_name"] = description

        long_frames.append(individual)

    long_df = pd.concat(long_frames, ignore_index=True)

    # Check that each country-year-indicator combination is unique.
    duplicate_count = long_df.duplicated(
        subset=["iso3", "year", "indicator_code"]
    ).sum()

    if duplicate_count:
        raise ValueError(
            f"Found {duplicate_count} duplicate country-year-indicator records."
        )

    return long_df


def build_coverage_report(long_df):
    """Calculate completeness for each selected indicator."""
    report = []

    for code, description in INDICATORS.items():
        subset = long_df[long_df["indicator_code"] == code]

        non_null = subset["value"].notna().sum()
        total = len(subset)

        report.append(
            {
                "indicator_code": code,
                "indicator_name": description,
                "total_records": total,
                "non_null_records": non_null,
                "countries_with_data": subset.loc[
                    subset["value"].notna(), "iso3"
                ].nunique(),
                "years_with_data": subset.loc[
                    subset["value"].notna(), "year"
                ].nunique(),
                "completeness_pct": (round(non_null / total * 100, 2) if total else 0),
            }
        )

    return pd.DataFrame(report)


def build_wide_panel(long_df):
    """Convert the tidy dataset into a wide country-year panel."""
    index_columns = [
        "iso3",
        "country",
        "region",
        "income_group",
        "year",
    ]

    panel = long_df.pivot(
        index=index_columns,
        columns="indicator_code",
        values="value",
    ).reset_index()

    panel.columns.name = None

    if panel.duplicated(subset=["iso3", "year"]).any():
        raise ValueError("Duplicate (iso3, year) rows in wide panel.")

    return panel.sort_values(["iso3", "year"]).reset_index(drop=True)


# --------------------------------------------------
# EXPORTS AND PROVENANCE
# --------------------------------------------------


def save_outputs(long_df, panel_df, coverage_df):
    """Save processed datasets in Parquet and CSV formats."""
    PROCESSED_ROOT.mkdir(parents=True, exist_ok=True)

    long_path = PROCESSED_ROOT / "panel_long.parquet"
    panel_path = PROCESSED_ROOT / "panel.parquet"
    csv_path = PROCESSED_ROOT / "panel_sample.csv"
    coverage_path = PROCESSED_ROOT / "indicator_coverage.csv"

    long_df.to_parquet(long_path, index=False)
    panel_df.to_parquet(panel_path, index=False)

    # A small sample for quick inspection, not the full dataset.
    panel_df.head(1000).to_csv(csv_path, index=False)

    coverage_df.to_csv(coverage_path, index=False)

    print("\nSaved processed datasets:")
    print(long_path)
    print(panel_path)
    print(csv_path)
    print(coverage_path)


def save_manifest(
    raw_directory,
    retrieved_at,
    country_count,
    long_df,
    panel_df,
    indicator_metadata,
):
    """Write provenance information for this ingestion run."""
    manifest = {
        "project": "health-outcomes-panel",
        "retrieved_at": retrieved_at,
        "period": {
            "start_year": START_YEAR,
            "end_year": END_YEAR,
        },
        "sources": {
            "api": "World Bank Indicators API",
            "documentation": (
                "https://datahelpdesk.worldbank.org/knowledgebase/articles/898581"
            ),
            "country_metadata_url": ("https://api.worldbank.org/v2/country"),
            "indicator_data_url_template": (
                "https://api.worldbank.org/v2/country/all/indicator/{indicator_code}"
            ),
        },
        "indicators": indicator_metadata,
        "country_count": int(country_count),
        "long_record_count": len(long_df),
        "panel_record_count": len(panel_df),
        "raw_directory": str(raw_directory.relative_to(PROJECT_ROOT)),
        "license_note": (
            "Check the applicable license and terms for each "
            "indicator and source. Do not assume all series have "
            "identical licensing terms."
        ),
        "attribution": (
            "Source: World Bank, World Development Indicators "
            "(WDI). Retrieved through the World Bank API."
        ),
    }

    save_json(manifest, raw_directory / "manifest.json")


# --------------------------------------------------
# MAIN PIPELINE
# --------------------------------------------------


def main():
    """Run the complete data ingestion pipeline."""
    retrieved_at = datetime.now(UTC).isoformat()

    run_date = datetime.now().strftime("%Y-%m-%d")
    raw_directory = RAW_ROOT / run_date

    raw_directory.mkdir(parents=True, exist_ok=True)

    print("Starting World Bank data ingestion.")
    print(f"Period: {START_YEAR}-{END_YEAR}")
    print(f"Raw data directory: {raw_directory}")

    # Retrieve indicator metadata.
    print("\nValidating selected indicators.")

    indicator_metadata = []

    for code in INDICATORS:
        metadata = validate_indicator(code)
        indicator_metadata.append(metadata)
        print(f"  VALID: {code} - {metadata['name']}")

    # Retrieve and clean country metadata.
    print("\nFetching country metadata.")

    all_countries = fetch_country_metadata(raw_directory)
    countries = clean_country_metadata(all_countries)

    print(f"\nTotal metadata records: {len(all_countries)}")
    print(f"Individual economies retained: {len(countries)}")

    # Build tidy long dataset.
    long_df = build_long_dataset(
        countries,
        indicator_metadata,
        raw_directory,
    )

    # Build coverage report and wide panel.
    coverage_df = build_coverage_report(long_df)
    panel_df = build_wide_panel(long_df)

    # Verify expected panel properties.
    if panel_df.duplicated(subset=["iso3", "year"]).any():
        raise ValueError("Panel uniqueness check failed.")

    iso3_series = cast(pd.Series, panel_df["iso3"])
    missing_iso3_count = int(iso3_series.isna().sum())

    if missing_iso3_count > 0:
        raise ValueError("Panel contains missing ISO3 codes.")

    if not set(panel_df["region"].dropna()).issubset(set(countries["region"])):
        raise ValueError("Unexpected region values in panel.")

    # Export all outputs.
    save_outputs(long_df, panel_df, coverage_df)

    # Save provenance manifest.
    save_manifest(
        raw_directory,
        retrieved_at,
        len(set(countries["iso2"])),
        long_df,
        panel_df,
        indicator_metadata,
    )

    print("\nINGESTION COMPLETE")
    print(f"Individual economies: {panel_df['iso3'].nunique()}")
    print(f"Panel rows: {len(panel_df)}")
    print(f"Panel columns: {len(panel_df.columns)}")
    print(
        "Year range:",
        panel_df["year"].min(),
        "to",
        panel_df["year"].max(),
    )

    print("\nIndicator coverage:")
    print(coverage_df.to_string(index=False))


if __name__ == "__main__":
    main()
