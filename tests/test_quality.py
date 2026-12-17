import pandas as pd
import pytest

from hop.quality import (
    check_ranges,
    check_unique_keys,
    coverage_table,
    missingness_by,
)


@pytest.fixture
def sample_panel():
    return pd.DataFrame(
        {
            "iso3": ["PHL", "PHL", "JPN", "JPN"],
            "year": [2020, 2021, 2020, 2021],
            "income_group": [
                "Lower middle income",
                "Lower middle income",
                "High income",
                "High income",
            ],
            "SH.DYN.MORT": [28.0, 27.0, 2.5, None],
            "SP.DYN.LE00.IN": [71.0, 71.5, 84.0, 84.2],
        }
    )


def test_missingness_by_calculates_missing_values(sample_panel):
    result = missingness_by(sample_panel)

    mortality = result.loc[result["column"] == "SH.DYN.MORT"].iloc[0]

    assert mortality["missing_count"] == 1
    assert mortality["total_count"] == 4
    assert mortality["missing_pct"] == pytest.approx(25.0)


def test_missingness_by_income_group(sample_panel):
    result = missingness_by(
        sample_panel,
        group_by=["income_group"],
    )

    high_income = result[
        (result["income_group"] == "High income") & (result["column"] == "SH.DYN.MORT")
    ].iloc[0]

    assert high_income["missing_count"] == 1
    assert high_income["missing_pct"] == pytest.approx(50.0)


def test_check_unique_keys_accepts_unique_rows(sample_panel):
    assert check_unique_keys(
        sample_panel,
        ["iso3", "year"],
    )


def test_check_unique_keys_detects_duplicates(sample_panel):
    duplicated = pd.concat(
        [sample_panel, sample_panel.iloc[[0]]],
        ignore_index=True,
    )

    assert not check_unique_keys(
        duplicated,
        ["iso3", "year"],
    )


def test_check_ranges_detects_invalid_values():
    df = pd.DataFrame(
        {
            "mortality": [10.0, 25.0, 1200.0, None],
            "percentage": [0.0, 50.0, 101.0, None],
        }
    )

    result = check_ranges(
        df,
        {
            "mortality": (0, 1000),
            "percentage": (0, 100),
        },
    )

    mortality = result.loc[result["column"] == "mortality"].iloc[0]

    percentage = result.loc[result["column"] == "percentage"].iloc[0]

    assert mortality["invalid_count"] == 1
    assert percentage["invalid_count"] == 1


def test_coverage_table_calculates_completeness():
    df = pd.DataFrame(
        {
            "indicator_code": ["TEST", "TEST", "TEST", "TEST"],
            "indicator_name": ["Test indicator"] * 4,
            "value": [10.0, 20.0, None, 40.0],
        }
    )

    result = coverage_table(df).iloc[0]

    assert result["total_records"] == 4
    assert result["non_null_records"] == 3
    assert result["missing_records"] == 1
    assert result["completeness_pct"] == pytest.approx(75.0)


def test_check_unique_keys_rejects_empty_key_list(sample_panel):
    with pytest.raises(ValueError):
        check_unique_keys(sample_panel, [])
