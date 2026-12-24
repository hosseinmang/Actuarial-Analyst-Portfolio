"""One command for offline reproduction. Rscript must be on PATH or set RSCRIPT."""
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
commands = [[os.environ.get("RSCRIPT","Rscript"), "lab/models.R"]]
commands += [[sys.executable, "lab/"+name+".py"] for name in ("run","hedge","credit","report","test_lab")]
for command in commands:
    subprocess.run(command, cwd=root, check=True)
