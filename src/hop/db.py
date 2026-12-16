import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = PROJECT_ROOT / "data" / "processed" / "panel_long.parquet"

SCHEMA_PATH = PROJECT_ROOT / "sql" / "01_schema.sql"
VIEWS_PATH = PROJECT_ROOT / "sql" / "02_views.sql"

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg:///health_panel",
)


def execute_sql_file(connection, file_path: Path) -> None:
    """Execute SQL statements from a file."""
    sql_content = file_path.read_text(encoding="utf-8")

    statements = [
        statement.strip() for statement in sql_content.split(";") if statement.strip()
    ]

    for statement in statements:
        connection.exec_driver_sql(statement)


def clean_records(dataframe: pd.DataFrame) -> list[dict]:
    """Convert a DataFrame into records with missing values as None."""
    cleaned = dataframe.astype(object).where(
        pd.notna(dataframe),
        None,
    )

    return cleaned.to_dict(orient="records")


def load_database() -> None:
    """Create the database schema and load the panel dataset."""
    engine = create_engine(DATABASE_URL)

    df = pd.read_parquet(DATA_PATH)

    country_records = clean_records(
        df[["iso3", "country", "region", "income_group"]].drop_duplicates(
            subset=["iso3"]
        )
    )

    indicator_records = clean_records(
        df[["indicator_code", "indicator_name"]].drop_duplicates(
            subset=["indicator_code"]
        )
    )

    observation_records = clean_records(
        df[["iso3", "indicator_code", "year", "value"]].drop_duplicates(
            subset=["iso3", "indicator_code", "year"]
        )
    )

    with engine.begin() as connection:
        execute_sql_file(connection, SCHEMA_PATH)

        connection.execute(
            text("""
                INSERT INTO dim_country (
                    iso3, name, region, income_group
                )
                VALUES (
                    :iso3, :country, :region, :income_group
                )
                ON CONFLICT (iso3) DO UPDATE SET
                    name = EXCLUDED.name,
                    region = EXCLUDED.region,
                    income_group = EXCLUDED.income_group
            """),
            country_records,
        )

        connection.execute(
            text("""
                INSERT INTO dim_indicator (code, name)
                VALUES (:indicator_code, :indicator_name)
                ON CONFLICT (code) DO UPDATE SET
                    name = EXCLUDED.name
            """),
            indicator_records,
        )

        connection.execute(
            text("""
                INSERT INTO fact_observation (
                    iso3, indicator_code, year, value
                )
                VALUES (
                    :iso3, :indicator_code, :year, :value
                )
                ON CONFLICT (iso3, indicator_code, year)
                DO UPDATE SET
                    value = EXCLUDED.value
            """),
            observation_records,
        )

        execute_sql_file(connection, VIEWS_PATH)

    engine.dispose()

    print("Database loading completed.")
    print(f"Countries loaded: {len(country_records)}")
    print(f"Indicators loaded: {len(indicator_records)}")
    print(f"Observations loaded: {len(observation_records)}")


if __name__ == "__main__":
    load_database()
