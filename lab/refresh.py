"""Fetch only public South African WDI observations. Reject incomplete refreshes."""
import json
from urllib.request import urlopen
from pathlib import Path
from time import sleep

path = Path(__file__).with_name("macro.json")
old = json.loads(path.read_text()) if path.exists() else {}
new = {}
for code in ["FP.CPI.TOTL.ZG", "FB.AST.NPER.ZS", "FR.INR.LEND"]:
    url = f"https://api.worldbank.org/v2/country/ZAF/indicator/{code}?format=json&per_page=100"
    for attempt in range(3):
        try:
            with urlopen(url, timeout=30) as response:
                meta, rows = json.load(response)
            break
        except (OSError, ValueError):
            if attempt == 2:
                raise
            sleep(3)
    if meta['pages'] != 1 or any(r['countryiso3code'] != 'ZAF' or r['indicator']['id'] != code for r in rows):
        raise ValueError(code)
    values = {r['date']: r['value'] for r in rows if r['value'] is not None and int(r['date']) >= 2000}
    if len(values) < 10 or set(old.get(code, {}).get('values', {})) - set(values):
        raise ValueError(f"Lost historical observations for {code}")
    new[code] = dict(url=url, name=rows[0]['indicator']['value'], updated=meta['lastupdated'], values=values)
    print(code, max(values), values[max(values)])
temp = path.with_suffix(".tmp")
temp.write_text(json.dumps(new, indent=2, sort_keys=True, allow_nan=False)+"\n")
temp.replace(path)
