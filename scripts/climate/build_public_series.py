"""
Monthly series from two public sources, for testing the forecasting engine on real consumption.

    python -I scripts/climate/build_public_series.py <LD2011_2014.zip> <sales_revenue.xlsx>

UCI   ElectricityLoadDiagrams20112014 (A. Trindade, doi:10.24432/C58C86, CC BY 4.0): 370 customers in Portugal,
      kW every 15 minutes. kWh of a month = sum / 4. A customer's series starts after its first month with a reading,
      because that month is usually incomplete. A month with no consumption at all is written as missing, not as zero.
EIA   Form EIA-861M, sales to industrial customers by state (US Energy Information Administration, public domain),
      final figures only, January 2016 to December 2025, MWh.

Neither source is Bangladeshi, and the UCI customers are not only factories. Raw files are not stored in the repository.
"""
import csv
import hashlib
import io
import json
import pathlib
import sys
import zipfile

import pandas as pd

OUT = pathlib.Path(__file__).resolve().parents[2] / "inference/esg_rag/eval_data/climate"


def write(name, table):
    """One row per series, one column per month; an empty cell is a month without a value."""
    text = io.StringIO()
    out = csv.writer(text, lineterminator="\n")
    out.writerow(["series", *table.columns])
    for key, row in table.iterrows():
        out.writerow([key, *("" if pd.isna(v) else f"{v:.0f}" for v in row)])
    (OUT / name).write_text(text.getvalue())
    return {"file": name, "sha256": hashlib.sha256(text.getvalue().encode()).hexdigest(), "series": len(table),
            "months": len(table.columns), "first": table.columns[0], "last": table.columns[-1]}


def uci(path):
    with zipfile.ZipFile(path) as z, z.open("LD2011_2014.txt") as f:
        months = None
        for part in pd.read_csv(f, sep=";", decimal=",", index_col=0, parse_dates=True, chunksize=20000):
            part = part.groupby((part.index - pd.Timedelta(minutes=15)).strftime("%Y-%m")).sum()  # a reading closes its quarter hour
            months = part if months is None else months.add(part, fill_value=0)
    kwh = (months / 4).T
    for key, row in kwh.iterrows():
        used = row[row > 0].index
        kwh.loc[key, row.index[row.index <= used[0]] if len(used) and used[0] > row.index[0] else []] = None
    return kwh.where(kwh > 0)


def eia(path):
    raw = pd.read_excel(path, sheet_name="Monthly-States", header=2)
    raw["Year"] = pd.to_numeric(raw["Year"], errors="coerce")  # the last rows are notes
    raw = raw[(raw["Data Status"] == "Final") & raw["Year"].between(2016, 2025)]
    raw = raw.assign(month=raw["Year"].astype(int).astype(str) + "-" + raw["Month"].astype(int).astype(str).str.zfill(2))
    sales = raw.columns[raw.columns.str.startswith("Megawatthours")][2]  # residential, commercial, industrial
    table = raw.assign(v=pd.to_numeric(raw[sales], errors="coerce")).pivot(index="State", columns="month", values="v")
    return table.where(table > 0)


if __name__ == "__main__":
    zipped, book = sys.argv[1:3]
    sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
    manifest = {
        "about": "Real public consumption data for testing the forecasting engine. Not Bangladeshi and not only factories.",
        "uci": {**write("uci_customers_monthly_kwh.csv", uci(zipped)), "source_sha256": sha(zipped), "licence": "CC BY 4.0",
                "source": "https://archive.ics.uci.edu/dataset/321/electricityloaddiagrams20112014", "unit": "kWh"},
        "eia": {**write("eia_industrial_sales_monthly_mwh.csv", eia(book)), "source_sha256": sha(book),
                "licence": "Public domain (US government)", "unit": "MWh",
                "source": "https://www.eia.gov/electricity/data/eia861m/"},
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(json.dumps(manifest, indent=1))
