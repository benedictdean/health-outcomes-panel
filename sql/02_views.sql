CREATE OR REPLACE VIEW v_panel AS
SELECT
    c.iso3,
    c.name AS country,
    c.region,
    c.income_group,
    f.year,

    MAX(CASE
        WHEN f.indicator_code = 'SH.DYN.MORT'
        THEN f.value
    END) AS under_five_mortality,

    MAX(CASE
        WHEN f.indicator_code = 'SP.DYN.LE00.IN'
        THEN f.value
    END) AS life_expectancy,

    MAX(CASE
        WHEN f.indicator_code = 'SH.XPD.CHEX.GD.ZS'
        THEN f.value
    END) AS health_expenditure,

    MAX(CASE
        WHEN f.indicator_code = 'NY.GDP.PCAP.KD'
        THEN f.value
    END) AS gdp_per_capita,

    MAX(CASE
        WHEN f.indicator_code = 'SH.IMM.MEAS'
        THEN f.value
    END) AS measles_immunization,

    MAX(CASE
        WHEN f.indicator_code = 'SH.H2O.BASW.ZS'
        THEN f.value
    END) AS basic_drinking_water,

    MAX(CASE
        WHEN f.indicator_code = 'SP.URB.TOTL.IN.ZS'
        THEN f.value
    END) AS urban_population

FROM fact_observation f
JOIN dim_country c
    ON f.iso3 = c.iso3

GROUP BY
    c.iso3,
    c.name,
    c.region,
    c.income_group,
    f.year;


CREATE OR REPLACE VIEW v_features AS
SELECT
    iso3,
    country,
    region,
    income_group,
    year,

    under_five_mortality,
    life_expectancy,
    health_expenditure,
    gdp_per_capita,
    measles_immunization,
    basic_drinking_water,
    urban_population,

    LAG(under_five_mortality, 1) OVER (
        PARTITION BY iso3
        ORDER BY year
    ) AS under_five_mortality_lag_1,

    LAG(under_five_mortality, 3) OVER (
        PARTITION BY iso3
        ORDER BY year
    ) AS under_five_mortality_lag_3,

    under_five_mortality -
    LAG(under_five_mortality, 3) OVER (
        PARTITION BY iso3
        ORDER BY year
    ) AS under_five_mortality_change_3,

    AVG(gdp_per_capita) OVER (
        PARTITION BY iso3
        ORDER BY year
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ) AS gdp_rolling_avg_3

FROM v_panel;
