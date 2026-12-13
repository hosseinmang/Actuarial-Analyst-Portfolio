"""Optional source rebuild. Read cached values only. Fail closed if the release changes."""
import csv, hashlib, json, urllib.request, io
from pathlib import Path
import openpyxl

root = Path(__file__).resolve().parents[1]
files = json.loads((root/'data/releases.json').read_text())
rows = []
for f in files:
    local = root/'tmp'/f"{f['index']}.xlsx"
    blob = local.read_bytes() if local.exists() else urllib.request.urlopen(f['url'],timeout=45).read()
    if hashlib.sha256(blob).hexdigest()!=f['sha256']:
        raise ValueError("Source changed. Review before updating the extract.")
    book = openpyxl.load_workbook(io.BytesIO(blob), data_only=True, read_only=True)
    series = book['Total deaths']
    assert series['D3'].value=='ACTUAL' and series['E3'].value=='PREDICTED'
    sample = [(a,b.date().isoformat(),d,e) for a,b,_,d,e,*rest in series.values
              if isinstance(a,int) and a>=202601 and d is not None]
    assert sample[-1][0]==f['through']
    assert len(sample)==f['through']%100
    rows.extend((f['month'],*r) for r in sample)
with (root/'data/mortality.csv').open('w',newline='') as out:
    w=csv.writer(out)
    w.writerow(['release','epiweek','week_start','estimated','predicted'])
    w.writerows(rows)
