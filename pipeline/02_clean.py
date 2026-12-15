import pandas as pd

df = pd.read_csv("data/raw/cbsl_tt_usd_2018_2026.csv", header=None,
                 names=["currency", "date", "buy", "sell"])

# turn text into real dates and numbers; bad rows become empty
df["date"] = pd.to_datetime(df["date"], format="%m/%d/%Y", errors="coerce")
df["buy"] = pd.to_numeric(df["buy"], errors="coerce")
df["sell"] = pd.to_numeric(df["sell"], errors="coerce")
df = df.dropna(subset=["date", "buy", "sell"])
df = df.drop_duplicates(subset="date")

# middle rate = average of buying and selling
df["rate"] = (df["buy"] + df["sell"]) / 2
df["year"] = df["date"].dt.year
df["month"] = df["date"].dt.month

monthly = (df.groupby(["year", "month"])
             .agg(avg_rate=("rate", "mean"), days=("rate", "size"))
             .reset_index())

monthly.to_csv("data/clean/fx_monthly.csv", index=False)

print("Dates:", df["date"].min().date(), "to", df["date"].max().date())
print("Months:", len(monthly))
print("Months with under 15 days:")
print(monthly[monthly["days"] < 15])


# ---------- standardise country names ----------
import re

FIXES = {
    "THE GAMBIA": "GAMBIA",
    "NETHERLAND ANTILLES": "NETHERLANDS ANTILLES",
    "SEYCHELLS": "SEYCHELLES",
    "SOLOMAN ISLANDS": "SOLOMON ISLANDS",
    "UNITED STATES OF AMERICA": "UNITED STATES",
    "VIET NAM": "VIETNAM",
    "BOSNIA": "BOSNIA AND HERZEGOVINA",
    "BURKINA": "BURKINA FASO",
    "BRUNEI": "BRUNEI DARUSSALAM",
}
# names that start with these words always mean the same country
STARTS = {
    "LAO": "LAOS",
    "SAINT VINCENT": "SAINT VINCENT AND THE GRENADINES",
    "TAIWAN": "TAIWAN",
    "SOUTH AFRICA": "SOUTH AFRICA",
    "COTE D": "COTE D'IVOIRE",
    "SLOVAK": "SLOVAKIA",
    "KOSOV": "KOSOVO",
}


def clean_name(name):
    n = str(name).upper().strip()
    n = re.sub(r"\(.*$", "", n)               # drop "(...)" notes
    n = n.replace("&", " AND ")
    n = re.sub(r"\s*-\s*", "-", n)            # "GUINEA- BISSAU" -> "GUINEA-BISSAU"
    n = re.sub(r"\s+", " ", n).strip(" .")

    if "CONGO" in n:                          # two different countries
        return ("DEMOCRATIC REPUBLIC OF THE CONGO" if "DEM" in n
                else "REPUBLIC OF THE CONGO")
    if "ZIMBABWE" in n:
        return "ZIMBABWE"
    for start, good in STARTS.items():
        if n.startswith(start):
            return good

    n = n.split(",")[0].strip()               # "INDIA, REPUBLIC OF" -> "INDIA"
    return FIXES.get(n, n)


arr = pd.read_csv("data/clean/arrivals_extracted.csv")
before = arr["arrivals"].sum()

arr["country"] = arr["country"].map(clean_name)
# if two spellings fall in the same month, add them together
arr = arr.groupby(["year", "month", "country"], as_index=False)["arrivals"].sum()

assert arr["arrivals"].sum() == before, "total changed - something is wrong"
arr.to_csv("data/clean/arrivals_clean.csv", index=False)

years = arr.groupby("country")["year"].nunique()
print("Countries after cleaning:", len(years))
print("Not in all 9 years:")
print(years[years < 9].to_string())