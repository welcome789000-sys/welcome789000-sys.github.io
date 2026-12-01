-- 1. Richest to poorest in 2022 (GDP per capita)
SELECT country, gdp_per_capita_usd FROM indicators WHERE year = 2022 ORDER BY gdp_per_capita_usd DESC;

-- 2. Average life expectancy per country, 2000 to 2022
SELECT country, ROUND(AVG(life_expectancy_years), 1) AS avg_life_exp FROM indicators GROUP BY country ORDER BY avg_life_exp DESC;

-- 3. GDP per capita growth, 2000 to 2022, using a self join
SELECT a.country, a.gdp_per_capita_usd AS gdp_2000, b.gdp_per_capita_usd AS gdp_2022,
       ROUND((b.gdp_per_capita_usd - a.gdp_per_capita_usd) * 100.0 / a.gdp_per_capita_usd) AS growth_pct
FROM indicators a JOIN indicators b ON a.country = b.country AND a.year = 2000 AND b.year = 2022
ORDER BY growth_pct DESC;

-- 4. Egypt: the three lowest year-to-year changes in life expectancy, using LAG
SELECT year, life_expectancy_years, change_vs_prev_year FROM (
  SELECT year, life_expectancy_years, ROUND(life_expectancy_years - LAG(life_expectancy_years) OVER (ORDER BY year), 1) AS change_vs_prev_year
  FROM indicators WHERE country = 'Egypt'
) WHERE change_vs_prev_year IS NOT NULL ORDER BY change_vs_prev_year ASC LIMIT 3;

-- 5. Share of the five countries' population living in Egypt, 2022
SELECT country, population, ROUND(population * 100.0 / SUM(population) OVER (), 1) AS share_pct FROM indicators WHERE year = 2022 ORDER BY population DESC;
