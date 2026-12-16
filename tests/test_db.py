import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

DATABASE_URL = os.getenv("HOP_TEST_DATABASE_URL")

pytestmark = pytest.mark.skipif(
    not DATABASE_URL,
    reason="Set HOP_TEST_DATABASE_URL to run PostgreSQL integration tests.",
)


@pytest.fixture(scope="module")
def db_connection():
    engine = create_engine(DATABASE_URL)

    try:
        connection = engine.connect()
    except SQLAlchemyError as error:
        engine.dispose()
        pytest.skip(f"PostgreSQL is unavailable: {error}")

    yield connection

    connection.close()
    engine.dispose()


def test_database_record_counts(db_connection):
    country_count = db_connection.execute(
        text("SELECT COUNT(*) FROM dim_country")
    ).scalar_one()

    indicator_count = db_connection.execute(
        text("SELECT COUNT(*) FROM dim_indicator")
    ).scalar_one()

    observation_count = db_connection.execute(
        text("SELECT COUNT(*) FROM fact_observation")
    ).scalar_one()

    assert country_count == 217
    assert indicator_count == 7
    assert observation_count == 39494


def test_observations_have_unique_keys(db_connection):
    duplicate_count = db_connection.execute(
        text("""
            SELECT COUNT(*)
            FROM (
                SELECT iso3, indicator_code, year
                FROM fact_observation
                GROUP BY iso3, indicator_code, year
                HAVING COUNT(*) > 1
            ) AS duplicates
        """)
    ).scalar_one()

    assert duplicate_count == 0


def test_sql_views_have_expected_row_counts(db_connection):
    panel_count = db_connection.execute(
        text("SELECT COUNT(*) FROM v_panel")
    ).scalar_one()

    features_count = db_connection.execute(
        text("SELECT COUNT(*) FROM v_features")
    ).scalar_one()

    assert panel_count == 5642
    assert features_count == 5642


def test_philippines_window_functions(db_connection):
    result = (
        db_connection.execute(
            text("""
            SELECT
                under_five_mortality,
                under_five_mortality_lag_1,
                under_five_mortality_lag_3,
                under_five_mortality_change_3
            FROM v_features
            WHERE iso3 = 'PHL'
              AND year = 2003
        """)
        )
        .mappings()
        .one()
    )

    assert result["under_five_mortality"] == pytest.approx(34.4)
    assert result["under_five_mortality_lag_1"] == pytest.approx(35.2)
    assert result["under_five_mortality_lag_3"] == pytest.approx(36.8)
    assert result["under_five_mortality_change_3"] == pytest.approx(-2.4)
