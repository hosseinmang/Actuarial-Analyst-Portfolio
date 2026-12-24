"""Run ChainLadder.bas against reserving.xlsx in headless LibreOffice and print its answers.

    /usr/bin/python3 tools/run_vba.py       (needs LibreOffice with python3-uno)

LibreOffice interprets VBA, so this tests the logic. It is not a test in Microsoft Excel.
"""
import json
import pathlib
import subprocess
import tempfile
import time

import uno
from com.sun.star.beans import PropertyValue

LEVEL = pathlib.Path(__file__).resolve().parents[1] / "3-manager-reserving"
SHEETS = ["Commercial motor", "Other liability", "Private motor", "Product liability", "Workers compensation"]


def prop(n, v):
    p = PropertyValue()
    p.Name, p.Value = n, v
    return p


def main():
    code = "\n".join(l for l in (LEVEL / "ChainLadder.bas").read_text().splitlines()
                     if not l.startswith("Attribute"))
    probe = "\nPublic Sub Probe()\nDim s, i\ni = 1\nFor Each s In Array(" + ", ".join(f'"{s}"' for s in SHEETS) + """)
    Worksheets("Summary").Cells(i, 20).Value = CL_Reserve(Worksheets(s).Range("B5:K14"), Worksheets(s).Range("B18").Value)
    Worksheets("Summary").Cells(i, 21).Value = Mack_SE(Worksheets(s).Range("B5:K14"))
    i = i + 1
Next s
End Sub
"""
    with tempfile.TemporaryDirectory() as profile:
        office = subprocess.Popen(["soffice", "--headless", "--norestore", f"-env:UserInstallation=file://{profile}",
                                   "--accept=pipe,name=vbatest;urp;"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            resolver = uno.getComponentContext().ServiceManager.createInstance("com.sun.star.bridge.UnoUrlResolver")
            for _ in range(60):
                try:
                    ctx = resolver.resolve("uno:pipe,name=vbatest;urp;StarOffice.ComponentContext")
                    break
                except Exception:
                    time.sleep(0.5)
            desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
            doc = desktop.loadComponentFromURL((LEVEL / "reserving.xlsx").as_uri(), "_blank", 0,
                                               (prop("Hidden", True), prop("MacroExecutionMode", 4)))
            libs = doc.BasicLibraries
            if not libs.hasByName("Standard"):
                libs.createLibrary("Standard")
            libs.VBACompatibilityMode = True
            libs.getByName("Standard").insertByName("ChainLadder", "Option VBASupport 1\n" + code + probe)
            script = doc.getScriptProvider().getScript(
                "vnd.sun.star.script:Standard.ChainLadder.Probe?language=Basic&location=document")
            script.invoke((), (), ())
            s = doc.Sheets.getByName("Summary")
            print(json.dumps({n: [s.getCellByPosition(19, i).Value, s.getCellByPosition(20, i).Value]
                              for i, n in enumerate(SHEETS)}, indent=1))
            doc.close(True)
        finally:
            office.terminate()
            office.wait()


if __name__ == "__main__":
    main()
