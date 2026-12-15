import re
import sys
from pathlib import Path

import pandas as pd

RAW = Path("data/raw")
OUT = Path("data/clean/arrivals_extracted.csv")
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun",
          "jul", "aug", "sep", "oct", "nov", "dec"]

# Rows the SLTDA sheet splits over two lines
SPLIT_NAMES = {
    ("CENTRAL AFRICAN", "REPUBLIC"): "CENTRAL AFRICAN REPUBLIC",
    ("DOMINICAN", "REPUBLIC"): "DOMINICAN REPUBLIC",
    ("EQUATORIAL", "GUINEA"): "EQUATORIAL GUINEA",
}
# Countries the sheet lists in two separate rows
LISTED_TWICE = ["SAINT VINCENT THE GRENADI"]


def to_number(series):
    """'9,563' -> 9563; anything not a number -> NaN."""
    return pd.to_numeric(series.astype(str).str.replace(",", "").str.strip(),
                         errors="coerce")


def fix_rows(body, country_col, value_cols):
    """Join country rows that the source sheet splits or repeats."""
    body = body.astype(object).reset_index(drop=True)
    names = body[country_col].astype(str).str.strip().str.upper()
    drop = []

    def join(keep, extra, name):
        for col in value_cols:
            pair = to_number(body.loc[[keep, extra], col])
            body.at[keep, col] = pair.sum(min_count=1)
        body.at[keep, country_col] = name
        drop.append(extra)
        print(f"        fixed: {name}")

    # join the two halves of a split name
    for i in range(len(body) - 1):
        pair = (names[i], names[i + 1])
        if pair in SPLIT_NAMES:
            join(i, i + 1, SPLIT_NAMES[pair])

    # add together a country that appears twice
    for name in LISTED_TWICE:
        rows = names[names == name].index
        if len(rows) == 2:
            join(rows[0], rows[1], name)

    return body.drop(index=drop)


def read_one(path):
    year = int(re.search(r"(\d{4})", path.stem).group(1))
    raw = pd.read_excel(path, header=None).fillna("")

    # find the header row: the row that has a cell called "Country"
    is_hdr = raw.apply(lambda r: r.astype(str).str.strip().str.lower()
                       .eq("country").any(), axis=1)
    if not is_hdr.any():
        raise ValueError(f"{path.name}: no 'Country' header row found")
    h = is_hdr.idxmax()
    header = raw.iloc[h].astype(str).str.strip().str.lower()

    country_col = header[header == "country"].index[0]
    month_cols = {}
    for col, text in header.items():
        if text[:3] in MONTHS and text[:3] not in month_cols:
            month_cols[text[:3]] = col
    total_col = header[header == "total"].index
    total_col = total_col[0] if len(total_col) else None

    body = raw.iloc[h + 1:].copy()
    value_cols = list(month_cols.values())
    if total_col is not None:
        value_cols.append(total_col)
    body = fix_rows(body, country_col, value_cols)

    names = body[country_col].astype(str).str.strip()
    first = names.str.lower()

    keep = ~first.isin(["country", "total", "nan", ""]) & (first.str.len() > 1)
    # the grand-total row has the word "Total" in the rank OR country column
    label_cols = [c for c in (country_col - 1, country_col) if c in body.columns]
    is_total = body[label_cols].apply(
        lambda r: r.astype(str).str.strip().str.lower().eq("total").any(), axis=1)
    total_row = body[is_total]
    keep = keep & ~is_total
    body = body[keep]

    data = pd.DataFrame({"country": names[keep]})
    for m, col in month_cols.items():
        data[m] = to_number(body[col])
    data = data.reset_index(drop=True)
    month_names = list(month_cols)

    # ---------- checks ----------
    problems = []
    if data[month_names].isna().all(axis=1).any():
        problems.append("some countries have no numbers at all")
    if data["country"].duplicated().any():
        problems.append("duplicate countries: "
                        + ", ".join(data.loc[data["country"].duplicated(), "country"]))
    if total_col is not None:
        body_total = to_number(body[total_col]).reset_index(drop=True)
        bad = (data[month_names].sum(axis=1) != body_total).sum()
        if bad:
            problems.append(f"{bad} countries where months do not add up to their Total")
    if len(total_row):
        printed = to_number(total_row.iloc[0][list(month_cols.values())])
        printed.index = month_names
        diff = (data[month_names].sum() - printed)
        diff = diff[diff != 0]
        if len(diff):
            problems.append("month totals differ from printed Total row: "
                            + diff.to_dict().__repr__())

    long = data.melt(id_vars="country", var_name="m", value_name="arrivals")
    long["year"] = year
    long["month"] = long["m"].map({m: i + 1 for i, m in enumerate(MONTHS)})
    long = long.dropna(subset=["arrivals"])
    long["arrivals"] = long["arrivals"].astype(int)
    summary = (f"{path.name}: {data['country'].nunique()} countries, "
               f"{len(month_names)} months, total {long['arrivals'].sum():,}")
    return long[["year", "month", "country", "arrivals"]], summary, problems


def main():
    files = sorted(RAW.glob("sltda_arrivals_*.xlsx"))
    if not files:
        sys.exit("No files found. Save them as data/raw/sltda_arrivals_YYYY.xlsx")

    frames, failed = [], False
    for f in files:
        try:
            df, summary, problems = read_one(f)
        except Exception as e:
            print(f"FAIL  {f.name}: {e}")
            failed = True
            continue
        print(("OK    " if not problems else "CHECK ") + summary)
        for p in problems:
            print("        -", p)
            failed = True
        frames.append(df)

    if frames:
        out = pd.concat(frames, ignore_index=True)
        OUT.parent.mkdir(parents=True, exist_ok=True)
        out.to_csv(OUT, index=False)
        print(f"\nSaved {len(out):,} rows to {OUT}")
    if failed:
        sys.exit("\nSome files failed the checks. Fix them before going on.")


if __name__ == "__main__":
    main()