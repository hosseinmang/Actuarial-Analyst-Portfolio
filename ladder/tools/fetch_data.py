"""Rebuild ladder/data from the published packages that carry the original datasets.

    python tools/fetch_data.py

Downloads three pinned wheels from PyPI, checks their SHA-256 digests, and writes tidy CSVs.
Nothing is simulated, imputed or adjusted here. Known defects are kept and documented in DATA.md.
"""
import gzip
import hashlib
import io
import pathlib
import re
import subprocess
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET

import pandas as pd

OUT = pathlib.Path(__file__).resolve().parents[1] / "data"
WHEELS = {
    "chainladder==0.10.1": "ca1181d80ef9df0668d0dec5d3d9442c03c07cba142d76a286cc3a9700922175",
    "pymort==2.0.1": "11d109653fad887b35fbc623e12871a66a8cd627a9c6941b0eb66e12298fb149",
    "rdatasets==0.2.10": "6fa2b311d8a30e059cba18a7b5b17e8aab7d16013d700f2754032e47718693a1",
}
SA_TABLES = {209: "SA56-62", 210: "SA72-77", 993: "SA85-90 light", 994: "SA85-90 heavy", 995: "SA85-90"}


def wheel(spec, digest, folder):
    subprocess.run([sys.executable, "-m", "pip", "download", "-q", "--no-deps",
                    "--only-binary", ":all:", spec, "-d", folder], check=True)
    path = next(pathlib.Path(folder).glob(spec.split("==")[0] + "-*.whl"))
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != digest:
        raise SystemExit(f"{path.name}: expected {digest}, got {actual}")
    return zipfile.ZipFile(path)


def mortality(z):
    rows = []
    for number, name in SA_TABLES.items():
        root = ET.fromstring(z.read(f"pymort/table_xml/t{number}.xml").decode("utf-8-sig").encode())
        for table in root.findall("Table"):
            for outer in table.find("Values").findall("Axis"):
                if outer.get("t") is not None:  # select: age, then duration
                    for y in outer.find("Axis").findall("Y"):
                        rows.append((name, "select", int(outer.get("t")), int(y.get("t")) - 1, y.text))
                else:
                    for y in outer.findall("Y"):
                        rows.append((name, "ultimate", int(y.get("t")), "", y.text))
    d = pd.DataFrame(rows, columns=["table", "basis", "age", "duration", "qx"])
    return d[d.qx.notna()]


def rdata(z, package, item):
    # A pickle can run code, so it is only opened after the wheel's digest has been checked.
    raw = z.read(f"rdatasets/_data/{package}/{item}.pkl.compress")
    for compression in ("gzip", "bz2", "xz", "zip", None):
        try:
            return pd.read_pickle(io.BytesIO(raw), compression=compression).drop(columns="rownames")
        except Exception:
            continue
    raise ValueError(item)


def main():
    with tempfile.TemporaryDirectory() as t:
        cl, pm, rd = (wheel(s, h, t) for s, h in WHEELS.items())
        mortality(pm).to_csv(OUT / "sa_mortality.csv", index=False)

        motor = rdata(rd, "MASS", "Insurance")
        motor.columns = ["district", "car_group", "age_band", "holders", "claims"]
        motor.to_csv(OUT / "motor_1973.csv", index=False)

        fire = rdata(rd, "evir", "danish")
        fire.columns = ["loss_dkk_m"]
        fire.to_csv(OUT / "danish_fire.csv", index=False)

        equity = rdata(rd, "Ecdat", "CRSPmon")["crsp"]
        equity.index = pd.period_range("1969-01", periods=len(equity), freq="M")
        rates = rdata(rd, "Ecdat", "Irates")[["r1", "r12", "r60", "r120"]]
        rates.index = pd.period_range("1946-12", periods=len(rates), freq="M")
        cpi = rdata(rd, "AER", "USMacroSWM")["cpi"]
        cpi.index = pd.period_range("1947-01", periods=len(cpi), freq="M")
        m = pd.concat([equity.rename("equity_return"), rates, cpi], axis=1).dropna()
        m.index.name = "month"
        m.to_csv(OUT / "us_markets.csv")

        p = pd.read_csv(io.BytesIO(cl.read("chainladder/utils/data/clrd2025.csv")))
        p = p.rename(columns={"GRCODE": "group_code", "GRNAME": "group_name", "LOB": "line",
                              "AccidentYear": "accident_year", "DevelopmentLag": "lag",
                              "IncurredLosses": "incurred", "CumPaidLoss": "paid", "BulkLoss": "ibnr",
                              "EarnedPremNet": "premium"})
        p = p[["line", "group_code", "group_name", "accident_year", "lag",
               "premium", "incurred", "paid", "ibnr"]].sort_values(
                   ["line", "group_code", "accident_year", "lag"])
        with open(OUT / "schedule_p.csv.gz", "wb") as raw, \
                gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as g:
            g.write(p.to_csv(index=False, lineterminator="\n").encode())


if __name__ == "__main__":
    main()
