USE TourismFX;
GO

-- Put total arrivals and the exchange rate side by side for each month:
-- add up all countries for each month, then join the rate by year and month
CREATE OR ALTER VIEW monthly_summary AS
SELECT a.year, a.month, SUM(a.arrivals) AS arrivals, f.avg_rate
FROM arrivals a
JOIN fx_monthly f ON a.year = f.year AND a.month = f.month
GROUP BY a.year, a.month, f.avg_rate;
GO

SELECT COUNT(*) AS months, SUM(arrivals) AS total
FROM monthly_summary;

USE TourismFX;
GO

-- Yearly totals: add up arrivals for each year and average the exchange rate
-- Note: 2026 has only 11 months, so it is not a full year
SELECT year, SUM(arrivals) AS arrivals, ROUND(AVG(avg_rate), 1) AS avg_rate
FROM monthly_summary
GROUP BY year
ORDER BY year;

USE TourismFX;
GO

-- Top 10 source countries: add up arrivals for each country across all years
-- and show the 10 with the most visitors (2018 to Nov 2026)
SELECT TOP 10 country, SUM(arrivals) AS total
FROM arrivals
GROUP BY country
ORDER BY total DESC;


USE TourismFX;
GO

-- Yearly change: compare each month with the same month a year earlier
-- (arrivals_yoy_pct = % change in arrivals, rate_yoy_pct = % change in the exchange rate)
-- The first 12 months are NULL because there is no earlier year, and so are the months
-- after COVID's zero-arrival months, because we can't divide by 0.
-- Use 2024 onwards when charting: values for 2021 to 2023 are huge because they start from tiny numbers.
CREATE OR ALTER VIEW monthly_yoy AS
SELECT year, month, arrivals, avg_rate,
  ROUND(100.0 * (arrivals - LAG(arrivals, 12) OVER (ORDER BY year, month))
        / NULLIF(LAG(arrivals, 12) OVER (ORDER BY year, month), 0), 1) AS arrivals_yoy_pct,
  ROUND(100.0 * (avg_rate - LAG(avg_rate, 12) OVER (ORDER BY year, month))
        / LAG(avg_rate, 12) OVER (ORDER BY year, month), 1) AS rate_yoy_pct
FROM monthly_summary;
GO


SELECT * FROM monthly_yoy ORDER BY year, month;


USE TourismFX;
GO

-- Busy season ranked: average arrivals for each calendar month, busiest first
-- Uses only normal years (2018, 2023, 2024, 2025). Left out: 2019 (Easter attacks),
-- 2020 and 2021 (COVID), 2022 (economic crisis) and 2026 (December is missing)
SELECT month, AVG(arrivals) AS avg_arrivals
FROM monthly_summary
WHERE year IN (2018, 2023, 2024, 2025)
GROUP BY month
ORDER BY avg_arrivals DESC;

-- without rankings
SELECT month, AVG(arrivals) AS avg_arrivals
FROM monthly_summary
WHERE year IN (2018, 2023, 2024, 2025)
GROUP BY month
ORDER BY month;


USE TourismFX;
GO

-- Recovery after COVID: each full year's arrivals as a % of 2019 (2019 = 100)
-- Full years only (2018 to 2025). Note: 2019 is a weak base year because of the Easter attacks
WITH y AS (
  SELECT year, SUM(arrivals) AS arrivals
  FROM monthly_summary
  WHERE year <= 2025
  GROUP BY year)
SELECT year, arrivals,
  ROUND(100.0 * arrivals / (SELECT arrivals FROM y WHERE year = 2019), 1) AS pct_of_2019
FROM y
ORDER BY year;


-- Is 2026 keeping up? Compare January to November of 2019, 2025 and 2026
-- (2026 has no December yet, so the other years are cut to 11 months too)
SELECT year, SUM(arrivals) AS jan_to_nov
FROM monthly_summary
WHERE month <= 11 AND year IN (2019, 2025, 2026)
GROUP BY year
ORDER BY year;


USE TourismFX;
GO

--  Top 5 source countries for each year
--  which countries send the most tourists, and does the list change?

WITH c AS (
 
  SELECT year, country, SUM(arrivals) AS arrivals
  FROM arrivals
  GROUP BY year, country
),
r AS (
  
  SELECT *, RANK() OVER (PARTITION BY year ORDER BY arrivals DESC) AS rnk
  FROM c
)

SELECT year, rnk, country, arrivals
FROM r
WHERE rnk <= 5
ORDER BY year, rnk;


USE TourismFX;
GO

-- Which markets grew or shrank most, 2019 vs 2025
-- Shows which countries are bigger or smaller than before COVID.
-- Only countries with at least 5,000 arrivals in 2019, so tiny numbers
-- don't give silly percentages. A country with no arrivals in 2025 shows -100.
-- Note: 2019 is a weak base year because of the Easter attacks.

WITH c AS (
  -- each country's arrivals in the two years (0 if none)
  SELECT country,
    SUM(CASE WHEN year = 2019 THEN arrivals ELSE 0 END) AS a2019,
    SUM(CASE WHEN year = 2025 THEN arrivals ELSE 0 END) AS a2025
  FROM arrivals
  GROUP BY country
)
SELECT country, a2019, a2025,
  ROUND(100.0 * (a2025 - a2019) / a2019, 1) AS growth_pct
FROM c
WHERE a2019 >= 5000
ORDER BY growth_pct DESC;


USE TourismFX;
GO

-- Biggest gains and losses in visitor numbers, 2019 vs 2025
-- Ranks by real change (not %), so large markets stand out.
-- Taiwan is left out: the source stopped listing it separately after 2023.

WITH c AS (
  SELECT country,
    SUM(CASE WHEN year = 2019 THEN arrivals ELSE 0 END) AS a2019,
    SUM(CASE WHEN year = 2025 THEN arrivals ELSE 0 END) AS a2025
  FROM arrivals
  WHERE country <> 'TAIWAN'
  GROUP BY country
)
SELECT country, a2019, a2025, a2025 - a2019 AS change
FROM c
WHERE a2019 >= 5000
ORDER BY change DESC;


USE TourismFX;
GO

-- Arrivals growth when the rupee was stronger vs weaker than a year earlier
-- Only 2024 onwards, because earlier yearly changes start from COVID and crisis levels.
-- This shows a pattern, not a cause: both lines trend over time.

SELECT rupee_vs_last_year, COUNT(*) AS months,
  ROUND(AVG(arrivals_yoy_pct), 1) AS avg_arrivals_growth_pct
FROM (
  SELECT arrivals_yoy_pct,
    CASE WHEN rate_yoy_pct < 0 THEN 'Rupee stronger' ELSE 'Rupee weaker' END AS rupee_vs_last_year
  FROM monthly_yoy
  WHERE year >= 2024
) t
GROUP BY rupee_vs_last_year;


USE TourismFX;
GO

-- Same comparison as query 5, but only 2025 onwards
-- Removes the 2024 recovery months, when arrivals growth was unusually high.

SELECT rupee_vs_last_year, COUNT(*) AS months,
  ROUND(AVG(arrivals_yoy_pct), 1) AS avg_arrivals_growth_pct
FROM (
  SELECT arrivals_yoy_pct,
    CASE WHEN rate_yoy_pct < 0 THEN 'Rupee stronger' ELSE 'Rupee weaker' END AS rupee_vs_last_year
  FROM monthly_yoy
  WHERE year >= 2025
) t
GROUP BY rupee_vs_last_year;

SELECT year, SUM(arrivals) AS total_arrivals
FROM arrivals
WHERE country = 'AUSTRALIA'
GROUP BY year
ORDER BY year;

WITH c AS (
    SELECT year, country, SUM(arrivals) AS arrivals
    FROM arrivals
    GROUP BY year, country
),
r AS (
    SELECT *,
        RANK() OVER (
            PARTITION BY year
            ORDER BY arrivals DESC
        ) AS rnk
    FROM c
)
SELECT year, country, arrivals, rnk
FROM r
WHERE country = 'AUSTRALIA'
ORDER BY year;

WITH c AS (
    SELECT
        year,
        country,
        SUM(arrivals) AS arrivals
    FROM arrivals
    GROUP BY year, country
),
r AS (
    SELECT *,
        RANK() OVER (
            PARTITION BY year
            ORDER BY arrivals DESC
        ) AS rnk
    FROM c
)
SELECT
    year,
    country,
    arrivals,
    rnk AS country_rank
FROM r
WHERE country = 'RUSSIAN FEDERATION'
ORDER BY year;