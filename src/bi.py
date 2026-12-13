"""Rebuild portable Power BI project from source extracts. No machine-specific paths."""
import csv,json
from pathlib import Path
from uuid import uuid5,NAMESPACE_URL
root=Path(__file__).resolve().parents[1]
folder=root/'PowerBI'
rep='Portfolio.Report/'
model='Portfolio.SemanticModel/'
prefix='https://developer.microsoft.com/json-schemas/fabric/item/'
def write(file,data,schema=None):
    path=folder/file
    path.parent.mkdir(exist_ok=True,parents=True)
    if schema: data={'$schema':(prefix.replace('item/','pbip/') if schema.startswith('pbip') else prefix)+schema+'/schema.json',**data}
    path.write_text(json.dumps(data,indent=2),encoding='utf8')
write('Portfolio.pbip',dict(version='1.0',artifacts=[dict(report=dict(path=rep[:-1]))],settings=dict(enableAutoRecovery=True)),'pbipProperties/1.0.0')
write(rep+'definition.pbir',dict(version='4.0',datasetReference=dict(byPath=dict(path='../'+model[:-1]))),'report/definitionProperties/2.0.0')
write(model+'definition.pbism',dict(version='1.0',settings={}),'semanticModel/definitionProperties/1.0.0')
base=rep+'definition/'
write(base+'version.json',dict(version='2.0.0'),'report/definition/versionMetadata/1.0.0')
write(base+'report.json',dict(themeCollection=dict(baseTheme=dict(name='CY24SU06',reportVersionAtImport='5.55',type='SharedResources'))),'report/definition/report/2.1.0')
tables=[]
order=[]
def table(name,rows,dims,measures,title,chart):
    cols=list(rows[0])
    def mval(k,v):return json.dumps(str(v)) if k in dims else str(int(v))
    source='#table(type table ['+', '.join(k+' = '+('text' if k in dims else 'number') for k in cols)+'], {'+', '.join('{'+', '.join(mval(k,r[k]) for k in cols)+'}' for r in rows)+'})'
    tables.append(dict(name=name,columns=[dict(name=k,sourceColumn=k,dataType='string' if k in dims else 'int64',summarizeBy='none') for k in cols],
        measures=[dict(name=k,expression=v,formatString='0.00%' if k.endswith('%') else '#,0;(#,0);0') for k,v in measures.items()],
        partitions=[dict(name=name,mode='import',source=dict(type='m',expression=source))]))
    pid=uuid5(NAMESPACE_URL,name).hex[:20]
    order.append(pid)
    path=base+'pages/'+pid+'/'
    write(path+'page.json',dict(name=pid,displayName=title,displayOption='FitToPage',width=1280,height=720),'report/definition/page/2.0.0')
    def field(k):
        typ='Column' if k in dims else 'Measure'
        return dict(field={typ:dict(Expression=dict(SourceRef=dict(Entity=name)),Property=k)},queryRef=name+'.'+k,nativeQueryRef=k)
    for i in range(2):
        vid=uuid5(NAMESPACE_URL,name+str(i)).hex[:20]
        query={'Values':dict(projections=[field(k) for k in dims+list(measures)])} if i else {'Category':dict(projections=[field(dims[0])]),'Y':dict(projections=[field(k) for k in chart])}
        visual=dict(visualType='tableEx' if i else 'clusteredBarChart',query=dict(queryState=query))
        write(path+'visuals/'+vid+'/visual.json',dict(name=vid,position=dict(x=42,y=445 if i else 28,width=1196,height=245 if i else 395,z=i,tabOrder=i),visual=visual),'report/definition/visualContainer/2.1.0')
def read(f):
    with (root/'data'/(f+'.csv')).open() as file:return list(csv.DictReader(file))
rows=[dict(Period=r['year']+' '+r['scope'],**{k:v for k,v in r.items() if k not in ('year','scope')}) for r in read('service') if r['scope']!='Group']
table('Earnings',rows,['Period'],{'Service Rm':'SUM(Earnings[revenue])+SUM(Earnings[expense])+SUM(Earnings[held])','Finance Rm':'SUM(Earnings[issued_finance])+SUM(Earnings[held_finance])','Net Rm':'[Service Rm]+[Finance Rm]','Tie out Rm':'[Net Rm]-SUM(Earnings[net])'},'01   IFRS 17 results by interest',['Service Rm','Net Rm'])
table('Capital',read('capital'),['year'],{'Coverage %':'DIVIDE(SELECTEDVALUE(Capital[available]),SELECTEDVALUE(Capital[required]))','Lower band %':'IF(HASONEVALUE(Capital[year]),1.45)','Upper band %':'IF(HASONEVALUE(Capital[year]),1.65)','Buffer Rm':'IF(HASONEVALUE(Capital[year]),MAX(Capital[available])-1.45*MAX(Capital[required]))'},'02   Economic capital and target range',['Lower band %','Coverage %','Upper band %'])
table('Pensions',[{k:v for k,v in r.items() if not k.startswith('reported')} for r in read('pensions')],['year'],{'Basic funding %':'DIVIDE(SELECTEDVALUE(Pensions[assets]),SELECTEDVALUE(Pensions[accrued]))','Full funding %':'DIVIDE(SELECTEDVALUE(Pensions[assets]),SELECTEDVALUE(Pensions[accrued])+SELECTEDVALUE(Pensions[reserves]))','Reserve capacity %':'DIVIDE(SELECTEDVALUE(Pensions[before]),SELECTEDVALUE(Pensions[reserves]))'},'03   GEPF funding bases',['Basic funding %','Full funding %'])
write(base+'pages/pages.json',dict(pageOrder=order,activePageName=order[0]),'report/definition/pagesMetadata/1.0.0')
write(model+'model.bim',dict(name='Portfolio',compatibilityLevel=1600,model=dict(culture='en-ZA',defaultPowerBIDataSourceVersion='powerBI_V3',tables=tables)))

