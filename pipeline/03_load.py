import sqlite3
import pandas as pd

arrivals = pd.read_csv("data/clean/arrivals_clean.csv")
rates = pd.read_csv("data/clean/fx_monthly.csv")

con = sqlite3.connect("data/clean/tourism.db")
arrivals.to_sql("arrivals", con, if_exists="replace", index=False)
rates.to_sql("fx_monthly", con, if_exists="replace", index=False)

# one row per month: total arrivals next to the exchange rate
con.executescript("""
DROP VIEW IF EXISTS monthly_summary;
CREATE VIEW monthly_summary AS
SELECT a.year, a.month, SUM(a.arrivals) AS arrivals, f.avg_rate
FROM arrivals a
JOIN fx_monthly f ON a.year = f.year AND a.month = f.month
GROUP BY a.year, a.month, f.avg_rate;
""")

check = pd.read_sql("SELECT * FROM monthly_summary ORDER BY year, month", con)
print("Months:", len(check))
print("Total arrivals:", check["arrivals"].sum())
print(check.tail())
con.close()