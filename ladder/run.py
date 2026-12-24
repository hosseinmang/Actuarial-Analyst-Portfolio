"""Rebuild every level in order.   python ladder/run.py        (add --check to compare with committed results)"""
import pathlib
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent
STEPS = [("1-junior-life-pricing", "model.py"), ("2-intermediate-motor-pricing", "analysis.R"),
         ("3-manager-reserving", "study.py"), ("4-head-capital", "dependence.R"), ("4-head-capital", "capital.py"),
         ("5-executive-strategy", "strategy.py")]


def results():
    return {f.relative_to(ROOT): pd.read_csv(f) for f in sorted(ROOT.glob("*/results/*.csv"))}


def same(a, b):
    """Equal text and shape, and numbers within 1% or 0.5% of the column's scale (platforms differ slightly)."""
    if list(a.columns) != list(b.columns) or len(a) != len(b):
        return False
    for c in a:
        if pd.api.types.is_numeric_dtype(a[c]) and pd.api.types.is_numeric_dtype(b[c]):
            scale = np.nanmax(np.abs(a[c].to_numpy(float))) if len(a) else 0
            if not np.allclose(a[c], b[c], rtol=.01, atol=.005 * scale, equal_nan=True):
                return False
        elif not a[c].astype(str).equals(b[c].astype(str)):
            return False
    return True


def main():
    before = results()
    for folder, script in STEPS:
        print(folder, script, flush=True)
        subprocess.run(["Rscript" if script.endswith(".R") else sys.executable, script], cwd=ROOT / folder, check=True)
    if "--check" in sys.argv:
        after = results()
        changed = [str(k) for k in after if k not in before or not same(before[k], after[k])]
        if changed:
            raise SystemExit("Results differ from the committed files: " + ", ".join(changed))
        print(f"All {len(after)} result files match.")


if __name__ == "__main__":
    main()
