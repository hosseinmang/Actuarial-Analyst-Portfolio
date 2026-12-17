import csv, json, sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"



def write(name, records):
    with (OUT/name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)

def revisions():
    with (ROOT/'data/mortality.csv').open() as f:
        table = list(csv.DictReader(f))
    releases=json.loads((ROOT/'data/releases.json').read_text())
    values={}
    for v in releases:
        sub=[r for r in table if r['release']==v['month']]
        assert [int(r['epiweek']) for r in sub]==list(range(202601,v['through']+1))
        for r in sub:
            a,e=float(r['estimated']),float(r['predicted'])
            assert a>0 and e>0
            values.setdefault(r['epiweek'],[]).append((r['release'],a,e,r['week_start']))
    rows=[]
    for week,obs in values.items():
        if len(obs)<2:
            continue
        (m,a,e,d),(_,b,g,d2)=obs[0],obs[-1]
        assert d==d2
        rows.append(dict(week=int(week)%100,start=d,release=m,early=a/e,july=b/g,
                         revision_pp=100*(b/g-a/e),estimated=a,predicted=e,revised=b,later_expected=g))
    write('vintages.csv', rows)
    return rows

def run():
    d=json.loads((ROOT/'data/inputs.json').read_text())
    db=sqlite3.connect(':memory:')
    db.execute('CREATE TABLE triangle(basis TEXT,ay INT,age INT,amount INT,PRIMARY KEY(basis,ay,age))')
    sql=(ROOT/'src/asof.sql').read_text()
    checks=[]
    for k in ['gross','net']:
        t=d[k]
        for age,row in enumerate(t):
            assert len(row)==9-age
            db.executemany('INSERT INTO triangle VALUES(?,?,?,?)',[(k,2024-age-i,age,x) for i,x in enumerate(row)])
        b=d[k+'Bridge']
        assert sum(row[0] for row in t)-sum(d[k+'Paid'])==b[0]
        assert sum(b[:-1])==b[-1]
        for y in range(2019,2024):
            f=db.execute(sql,dict(basis=k,cut=y)).fetchone()[0]
            est=t[0][2024-y]*f
            obs=t[1][2023-y]
            checks.append(dict(basis=k,year=y,factor=f,forecast=est,observed=obs,error=est-obs))
    write('backtest.csv',checks)
    for a in d['liquidity']:
        assert sum(a[i] for i in ['investments','insurance','reinsurance','loans','cash'])==a['assets']
        a['gap']=a['assets']-a['liabilities']
        a['headroom']=a['gap']+a['open']-a['unlisted']
        a['threshold']=a['headroom']/a['reinsurance']
    write('liquidity.csv',d['liquidity'])
    for a in d['funeral']:
        a['average']=a['value_bn']*1e9/a['paid']
    x,y=d['funeral']
    count=(y['paid']-x['paid'])*x['average']
    severity=(y['average']-x['average'])*y['paid']
    assert abs(count+severity-2.3e9)<1
    write('funeral.csv',d['funeral'])
    result=dict(**d,vintage=revisions(),checks=checks,count=count,severity=severity)
    for name in ['earnings','capital_bounds','funding','csm','contributions']:
        with (OUT/(name+'.csv')).open() as f:
            result[name]=[{k:(v if k in ('scope','item') else None if v=='NA' else float(v)) for k,v in r.items()} for r in csv.DictReader(f)]
    (OUT/'study.json').write_text(json.dumps(result,indent=2))
    page=(ROOT/'src/template.html').read_text(encoding='utf8')
    for file in ['extension.html','extension.js']:
        page=page.replace('__'+file+'__',(ROOT/'src'/file).read_text(encoding='utf8'))
    (ROOT/'index.html').write_text(page.replace('__RESULTS__',json.dumps(result)),encoding='utf8')
    print(checks,d['liquidity'])
if __name__=='__main__':run()

