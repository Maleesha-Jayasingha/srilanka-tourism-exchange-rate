# Sri Lanka Tourism: Recovery, Markets and Seasonality (2018–2026)

An end-to-end data analytics project on Sri Lanka's tourist arrivals: a Python pipeline cleans nine years of messy source files, SQL Server holds the analysis, and a Power BI dashboard presents the results.

!\[Overview](dashboard/overview.png)

## Main question

> How has Sri Lanka's tourism recovered since COVID-19, and how have source markets and seasonal patterns changed? Is the USD/LKR exchange rate a factor?

The project started as an exchange rate study. COVID-19 and the 2022 economic crisis made that question hard to answer from this data, so the main focus became recovery, markets and seasonality. The exchange rate analysis is kept as a secondary, exploratory part, with its limits stated below.

## Key findings

\* \*\*Recovery:\*\* arrivals fell from 2.33 million (2018) to 0.19 million (2021). 2024 reached 2.05 million and 2025 reached 2.36 million, a record. That is 123.5% of 2019 but only about 1% above 2018, because 2019 was weakened by the April 2019 Easter attacks.
\* \*\*2026 has flattened:\*\* January to November 2026 (2,082,843) is about 1% below the same months of 2025 (2,103,593).
\* \*\*Seasonality:\*\* using normal years only (2018, 2023–2025), December is the busiest month (about 243,000 on average) and May the quietest (about 114,000). January to March are all close to 200,000.
\* \*\*Markets:\*\* India is the largest source market every year and its share keeps growing (about 22.5% of 2025 arrivals and 27% of January to November 2026). Russia, the UK, Germany and China follow.
\* \*\*Shifts since 2019:\*\* India (+176,500 visitors), Russia (+100,000) and Bangladesh (+51,000) grew most. China (-21%), Ukraine (-75%) and the Maldives (-38%) are below their 2019 levels.
\* \*\*Exchange rate: no clear link found.\*\* The rupee went from about 154 per USD (January 2018) to about 333 (November 2026), and most of that happened between March and May 2022, during the economic crisis. Arrivals dropped by 70–100% in 2020–2021 while the rate barely moved. Since 2025, arrivals grew faster in months when the rupee was stronger than a year earlier (+15.0% over 7 months against +4.7% over 16), but the two groups are also different time periods and growth was slowing, so this shows a pattern, not a cause.

## How it works

```
Raw Excel/CSV  ->  Python pipeline  ->  clean CSV  ->  SQL Server  ->  SQL analysis  ->  Power BI
```

|Step|Tool|What it does|
|-|-|-|
|`pipeline/01\\\\\\\_extract.py`|Python, pandas|Reads the nine yearly SLTDA Excel files, finds the country and month columns, fixes broken rows, and checks that every country's months add up to its total and that month totals match the printed Total row.|
|`pipeline/02\\\\\\\_clean.py`|Python, pandas|Turns daily CBSL exchange rates into monthly averages (middle of buying and selling rate), and standardises country names (546 spellings became 204 countries) with a check that no arrivals are lost.|
|`pipeline/03\\\\\\\_load.py`|Python, SQLite|Loads the clean data into a local SQLite database and checks the monthly join (107 months, 13,655,807 arrivals).|
|SQL Server (`TourismFX`)|SSMS|The two clean CSV files are imported into SQL Server with composite primary keys, and the analysis runs there.|
|`sql/analysis.sql`|SQL Server|Monthly merge view, yearly change, recovery, seasonality, source markets and the exchange rate comparison.|
|`dashboard/`|Power BI|Interactive dashboard that reads the SQL Server data.|
|`notebooks/`|Jupyter|Early exploration: country name checks and a first look at arrivals against the exchange rate.|

## Dashboard

\- \*\*Overview:\*\* year slicer, total arrivals and average USD/LKR rate, monthly arrivals against the exchange rate, and yearly arrivals.

\- \*\*Markets:\*\* top 10 source countries, main source markets over time, and the change in visitors by country, 2019 vs 2025.

\- \*\*Seasonality and Exchange Rate:\*\* average arrivals by calendar month, arrivals growth when the rupee was stronger or weaker than a year earlier, and arrivals as a percentage of 2019.

## Data quality problems solved

\* \*\*Split rows (2020):\*\* three countries (Central African Republic, Dominican Republic, Equatorial Guinea) were broken over two rows, which caused duplicate names and totals that did not add up. The pipeline joins them.
\* \*\*Repeated row (2020):\*\* Saint Vincent and the Grenadines appeared twice with different numbers. The two rows are added together so the national total (507,704) is unchanged.
\* \*\*Inconsistent country names:\*\* the same country appeared as `India`, `INDIA` and `INDIA, REPUBLIC OF`, plus typos and different punctuation. Without cleaning, any ranking by country would be wrong. The pipeline standardises names and stops if total arrivals change.
\* \*\*Validation:\*\* every year is checked against its own totals, and the full dataset matches the sum of the yearly SLTDA totals.

## Key decisions

\* COVID years (2020–2021), the 2019 Easter attacks and the 2022 crisis are left out of the seasonality chart so that it shows a normal pattern.
\* 2026 has only 11 months, so it is never compared with a full year. The same-months comparison uses January to November only.
\* Taiwan is left out of the market comparison because the source stopped listing it separately after 2023.
\* Yearly comparisons from 2020 to 2023 are not charted because they start from tiny COVID numbers.

## Limitations

\* The analysis uses USD/LKR for all visitors. Tourists use many currencies, so it does not show each country's real purchasing power.
\* The results show relationships, not cause and effect. COVID and the 2022 crisis affected both tourism and the rupee.
\* The usable period for the exchange rate test is short (about three years of monthly data), and neighbouring months overlap.
\* 2019 is a weak baseline because of the Easter attacks. The recovery chart uses it as the standard pre-COVID year, and notes that 2018 was 22% higher.
\* The plain country name `Congo` (33 arrivals in one year) could not be matched to a specific Congo.
\* Loading into SQL Server is done with the SSMS Import Flat File wizard, so that step is manual. Extract and clean are automated.

## Run it

1. Download the source files (below) and save them as `data/raw/sltda\\\\\\\_arrivals\\\\\\\_YYYY.xlsx` and `data/raw/cbsl\\\\\\\_tt\\\\\\\_usd\\\\\\\_2018\\\\\\\_2026.csv`.
2. Install Python packages: `pandas`, `openpyxl`.
3. From the project folder:

```
python pipeline/01\\\\\\\_extract.py
python pipeline/02\\\\\\\_clean.py
python pipeline/03\\\\\\\_load.py
```

4. Import `data/clean/arrivals\\\\\\\_clean.csv` and `data/clean/fx\\\\\\\_monthly.csv` into a SQL Server database called `TourismFX` (tables `arrivals` and `fx\\\\\\\_monthly`), then run `sql/analysis.sql`.
5. Open `dashboard/TourismFX\\\\\\\_Dashboard.pbix` and point it at your SQL Server.

## Data sources

\* \*\*Tourist arrivals by country and month:\*\* Sri Lanka Tourism Development Authority (SLTDA), 2018 to November 2026.
\* \*\*USD/LKR exchange rates:\*\* Central Bank of Sri Lanka (CBSL), daily buying and selling rates, 2018 to December 2026.

The raw files are not included in this repository.

## Skills shown

\* \*\*Python:\*\* pandas data extraction, cleaning and validation with automated checks
\* \*\*Data quality:\*\* finding and fixing broken rows, duplicates and inconsistent names
\* \*\*SQL Server:\*\* table design with composite keys, views, window functions (`LAG`, `RANK`), CTEs, year-over-year and share calculations
\* \*\*Power BI:\*\* data modelling from SQL, interactive dashboard design
\* \*\*Analysis and communication:\*\* honest interpretation, with limits stated and no claims beyond the data

## Next steps

\* Automate the SQL Server load in Python so the whole pipeline runs with commands.
\* Test the exchange rate against individual markets in their own currencies, such as India and the UK.
\* Add a foreign key from `arrivals` to `fx\\\\\\\_monthly`.

