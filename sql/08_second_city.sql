-- Second city: Seattle's 2025 landlord and tenant complaints, by topic and by month
CREATE OR REPLACE TABLE seattle_topics AS
SELECT topic, SUM(complaints) AS complaints, SUM(complaints) / SUM(SUM(complaints)) OVER () AS share
FROM seattle GROUP BY topic ORDER BY complaints DESC;

CREATE OR REPLACE TABLE city_seasons AS
SELECT h.month,
       h.problems / AVG(h.problems) OVER () AS nyc_vs_average,
       s.complaints / AVG(s.complaints) OVER () AS seattle_vs_average
FROM (SELECT month, SUM(problems) AS problems FROM hpd GROUP BY month) h
JOIN (SELECT month, SUM(complaints) AS complaints FROM seattle GROUP BY month) s USING (month)
ORDER BY month;
