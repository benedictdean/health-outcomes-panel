CREATE TABLE IF NOT EXISTS dim_country (
    iso3 VARCHAR(3) PRIMARY KEY,
    name TEXT NOT NULL,
    region TEXT,
    income_group TEXT
);

CREATE TABLE IF NOT EXISTS dim_indicator (
    code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    unit TEXT
);

CREATE TABLE IF NOT EXISTS fact_observation (
    iso3 VARCHAR(3) NOT NULL,
    indicator_code TEXT NOT NULL,
    year INTEGER NOT NULL,
    value DOUBLE PRECISION,

    PRIMARY KEY (iso3, indicator_code, year),

    FOREIGN KEY (iso3)
        REFERENCES dim_country (iso3),

    FOREIGN KEY (indicator_code)
        REFERENCES dim_indicator (code)
);

CREATE INDEX IF NOT EXISTS idx_fact_observation_year
    ON fact_observation (year);

CREATE INDEX IF NOT EXISTS idx_fact_observation_indicator
    ON fact_observation (indicator_code);
