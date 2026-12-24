import json
import unittest
import zipfile
from xml.etree import ElementTree as ET
import run
import hedge
import credit


class Controls(unittest.TestCase):
    def setUp(self):
        self.x = json.loads((run.DATA/"inputs.json").read_text())

    def test_future_change_cannot_change_forecast(self):
        original = run.validate(self.x)
        self.x["gross"][1][0] *= 2
        shocked = run.validate(self.x)
        self.assertEqual(len(original),30)
        self.assertTrue(all(r["last_seen"]<=r["cutoff"] and r["support"]>=3 for r in original))
        self.assertNotEqual(original, shocked)
        for a,b in zip(original, shocked):
            for m in ("pooled","equal_weight","unchanged"):
                self.assertEqual(a[m],b[m])

    def test_incomplete_triangle(self):
        self.x["net"][2].pop()
        with self.assertRaises(ValueError):
            run.validate(self.x)

    def test_service(self):
        rows = [{k:v if k=="scope" else int(v) for k,v in r.items()} for r in run.read(run.DATA/"service.csv")]
        for r in run.earnings(rows):
            self.assertAlmostEqual(r["scale"]+r["margin"]+r["issued"]+r["held"],r["delta"])
        rows[0]["held"] *= -1
        with self.assertRaises(ValueError):
            list(run.earnings(rows))

    def test_pricing(self):
        d = run.read(run.OUT/"calibration.csv")
        p = run.read(run.OUT/"pricing.csv")[0]
        for key in ("Claims","Holders"):
            self.assertEqual(sum(int(r[key]) for r in d),int(p[key.lower()]))
        self.assertAlmostEqual(float(p["model_dev"]),76.21896,places=4)

    def test_survival(self):
        rows = run.read(run.OUT/"health.csv")
        self.assertEqual(len(rows),12)
        last = 1
        for i,r in enumerate(rows,1):
            s = float(r["survival"])
            self.assertLessEqual(s,last)
            self.assertAlmostEqual(last-s,float(r["death_mass"]),places=5)
            self.assertAlmostEqual(1000*s*1.05**(-i/12),float(r["pv_living"]),places=3)
            last = s

    def test_pension(self):
        self.assertAlmostEqual(run.contribution(528818,442430,10,.05,.05),528818/4424300)
        for row in run.read(run.OUT/"funding.csv"):
            self.assertGreaterEqual(float(row["worst5_mean"]),float(row["p95"]))

    def test_put(self):
        for vol in [.1,.2,.3]:
            price,delta = hedge.put(100,100,.05,vol,400)
            self.assertTrue(0<price<100/1.05 and -1<delta<0)
        with self.assertRaises(ValueError):
            hedge.put(100,100,1,.01,1)

    def test_credit_origin(self):
        rows = run.read(run.OUT/"bank.csv")
        original = list(credit.predict(rows))
        rows[-1]["change_pp"] = "33"
        shocked = list(credit.predict(rows))
        self.assertGreaterEqual(len(original),10)
        self.assertTrue(all(int(r["train_end"])<int(r["year"]) for r in original))
        self.assertEqual(original[-1]["forecast_pp"],shocked[-1]["forecast_pp"])
        self.assertNotEqual(original[-1]["error_model"],shocked[-1]["error_model"])

    def test_dashboard(self):
        page = (run.HERE/"index.html").read_text(encoding="utf8")
        embedded = json.loads(page.split("const data=",1)[1].split(", el=id",1)[0])
        for name in ("pricing","scores","earnings","funding","capital","credit"):
            self.assertEqual(embedded[name],run.read(run.OUT/(name+".csv")))

    def test_capital_excel(self):
        grid = list(run.stress(15800,9500))
        self.assertTrue(all(r["restore"]>=0 for r in grid))
        with zipfile.ZipFile(run.HERE/"Capital.xlsx") as z:
            sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        cells = {c.attrib["r"]:c for c in sheet.findall(".//{*}c")}
        self.assertFalse(any(c.get("t")=="e" for c in cells.values()))
        def val(addr):
            return float(cells[addr].findtext("{*}v"))
        source = run.read(run.DATA/"capital.csv")[-1]
        self.assertEqual([val("C7"),val("C8")],[int(source["available"]),int(source["required"])])
        selected = next(r for r in grid if r["loss"]==val("C13") and r["growth"]==val("C14"))
        for addr,k in [("C20","coverage"),("C21","buffer"),("C22","restore")]:
            self.assertIsNotNone(cells[addr].find("{*}f"))
            self.assertAlmostEqual(val(addr),selected[k])


if __name__=="__main__":
    unittest.main()
