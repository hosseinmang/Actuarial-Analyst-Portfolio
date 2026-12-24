import json
from run import HERE, OUT, read

names = ("earnings","pricing","calibration","scores","funding","capital","credit","health","hedge")
data = {n:read(OUT/(n+".csv")) for n in names}
template = (HERE/"report.html.in").read_text(encoding="utf8")
(HERE/"index.html").write_text(template.replace("__DATA__",json.dumps(data).replace("<","\\u003c")),encoding="utf8")
