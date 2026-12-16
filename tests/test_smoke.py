from typing import cast

import pandas as pd

from hop.ingest import (
    build_coverage_report,
    build_wide_panel,
    clean_country_metadata,
)


def test_clean_country_metadata_excludes_aggregates():
    data = pd.DataFrame(
        {
            "country": ["Philippines", "World", "Japan"],
            "iso2": ["PH", "", "JP"],
            "region": [
                "East Asia & Pacific",
                "Aggregates",
                "East Asia & Pacific",
            ],
            "income_group": [
                "Lower middle income",
                "Aggregates",
                "High income",
            ],
        }
    )

    result = clean_country_metadata(data)

    assert len(result) == 2
    assert "World" not in result["country"].tolist()
    assert result["iso2"].notna().all()


def test_build_wide_panel_creates_country_year_rows():
    data = pd.DataFrame(
        {
            "iso3": ["PHL", "PHL", "JPN"],
            "country": ["Philippines", "Philippines", "Japan"],
            "region": [
                "East Asia & Pacific",
                "East Asia & Pacific",
                "East Asia & Pacific",
            ],
            "income_group": [
                "Lower middle income",
                "Lower middle income",
                "High income",
            ],
            "year": [2020, 2020, 2020],
            "value": [27.0, 71.0, 2.5],
            "indicator_code": [
                "SH.DYN.MORT",
                "SP.DYN.LE00.IN",
                "SH.DYN.MORT",
            ],
        }
    )

    result = build_wide_panel(data)

    assert len(result) == 2
    assert "SH.DYN.MORT" in result.columns
    assert "SP.DYN.LE00.IN" in result.columns
    assert not result.duplicated(["iso3", "year"]).any()

    # Missing indicator values should remain missing.
    japan = result[result["iso3"] == "JPN"]
    japan_life_expectancy = cast(pd.Series, japan["SP.DYN.LE00.IN"])

    assert pd.isna(japan_life_expectancy.iloc[0])


def test_build_coverage_report_calculates_completeness():
    data = pd.DataFrame(
        {
            "iso3": ["PHL", "PHL", "JPN", "JPN"],
            "year": [2020, 2021, 2020, 2021],
            "value": [27.0, None, 3.0, 4.0],
            "indicator_code": [
                "SH.DYN.MORT",
                "SH.DYN.MORT",
                "SH.DYN.MORT",
                "SH.DYN.MORT",
            ],
        }
    )

    result = build_coverage_report(data)

    mortality = result[result["indicator_code"] == "SH.DYN.MORT"].iloc[0]

    assert mortality["total_records"] == 4
    assert mortality["non_null_records"] == 3
    assert mortality["countries_with_data"] == 2
    assert mortality["completeness_pct"] == 75.0
