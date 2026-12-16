
# Health Outcomes Panel — Data Documentation

## Data Source

The datasets in this project are retrieved from the World Bank
Indicators API.

API documentation:
https://datahelpdesk.worldbank.org/knowledgebase/articles/898581

## Coverage

- Countries and economies: individual economies only
- Start year: 2000
- End year: 2025
- Data frequency: Annual
- Retrieval format: JSON
- Processed formats: Parquet and CSV

World Bank aggregate entities, such as regional and income-group
aggregates, are excluded from the country-level panel.

## Selected Indicators

| Code | Indicator |
|---|---|
| SH.DYN.MORT | Under-five mortality rate |
| SP.DYN.LE00.IN | Life expectancy at birth |
| SH.XPD.CHEX.GD.ZS | Current health expenditure (% of GDP) |
| NY.GDP.PCAP.KD | GDP per capita (constant US$) |
| SH.IMM.MEAS | Measles immunization |
| SH.H2O.BASW.ZS | Basic drinking water services |
| SP.URB.TOTL.IN.ZS | Urban population (% of total) |

## Directory Structure

- `raw/`: Original API responses organized by retrieval date.
- `processed/`: Cleaned datasets and coverage reports.

## Processed Datasets

### panel_long.parquet

Tidy long-format dataset.

Each row represents one country, year, and indicator combination.

### panel.parquet

Wide-format country-year panel.

Each row represents one individual economy in one year.
Indicator codes are used as column names.

### panel_sample.csv

A sample of up to 1,000 rows from the wide-format panel.

### indicator_coverage.csv

Completeness statistics for each selected indicator.

## Data Cleaning

- World Bank aggregate entities are excluded.
- Country metadata is matched using country names.
- Observations without a matching individual-economy record are excluded.
- Missing indicator values are retained as null values.
- Duplicate country-year-indicator combinations are checked.
- The wide panel is checked for unique country-year combinations.

## Attribution and Licensing

Source: World Bank, World Development Indicators (WDI).

Data is retrieved through the World Bank API. Refer to the applicable
license and terms for each indicator before redistributing the data.
