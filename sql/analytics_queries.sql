-- 1. Latest FX rates for a selected partition
SELECT
    base_currency,
    target_currency,
    rate,
    rate_date
FROM market_data.fx_rates
WHERE year = '2024'
  AND month = '01'
  AND day = '15'
ORDER BY target_currency;

-- 2. Seven-day moving average and day-over-day percentage change
WITH daily_rates AS (
    SELECT
        target_currency,
        CAST(rate_date AS DATE) AS trade_date,
        AVG(rate) AS avg_rate
    FROM market_data.fx_rates
    WHERE base_currency = 'USD'
      AND year >= '2024'
    GROUP BY target_currency, rate_date
),
with_history AS (
    SELECT
        target_currency,
        trade_date,
        avg_rate,
        LAG(avg_rate) OVER (
            PARTITION BY target_currency
            ORDER BY trade_date
        ) AS previous_rate,
        AVG(avg_rate) OVER (
            PARTITION BY target_currency
            ORDER BY trade_date
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS moving_average_7d
    FROM daily_rates
)
SELECT
    target_currency,
    trade_date,
    avg_rate,
    moving_average_7d,
    CASE
        WHEN previous_rate IS NULL OR previous_rate = 0 THEN NULL
        ELSE (avg_rate - previous_rate) / previous_rate * 100
    END AS day_over_day_pct_change
FROM with_history
ORDER BY target_currency, trade_date;

-- 3. Volatility ranking across currencies
WITH currency_stats AS (
    SELECT
        target_currency,
        STDDEV_SAMP(rate) AS rate_stddev,
        COUNT(*) AS observation_count
    FROM market_data.fx_rates
    WHERE base_currency = 'USD'
      AND year >= '2024'
    GROUP BY target_currency
)
SELECT
    target_currency,
    observation_count,
    rate_stddev,
    RANK() OVER (ORDER BY rate_stddev DESC) AS volatility_rank
FROM currency_stats
WHERE observation_count >= 2
ORDER BY volatility_rank;
