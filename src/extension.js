function earnings(){
 const [a,b]=S.earnings.filter(x=>x.scope===el('scope').value);
 set('isr',table(['R million','2023','2024','Change'],Object.entries({revenue:'Revenue',expense:'Service expense',held:'Reinsurance',service:'Service result',finance:'Finance',net:'After finance'}).map(([k,label])=>[label,fmt(a[k]),fmt(b[k]),fmt(b[k]-a[k])]),5))
}
el('scope').oninput=earnings;earnings();
const csm=S.csm;
set('recon',table(['R million','PV','Risk adj.','CSM','Total'],[0,1,2,4,5,6,7].map(i=>[i===2?'Future service':csm[i].item,...['pv','risk','csm','total'].map(k=>fmt(csm[i][k]+(i===2?csm[3][k]:0)))]),6))
const bn=x=>zar(x/1000,2)+'bn';
function cap(){
 let b=S.capital_bounds[1],loss=num('loss')/100,g=num('req')/100,a=b.available*(1-loss),r=b.required*(1+g),v=a/r;
 set('lossVal',pct(loss));set('reqVal',pct(g));
 set('capResult','<div class="big">'+pct(v)+'</div><div style="height:15px;background:linear-gradient(to right,#dfede6 45%,#80c9ae 45% 65%,#dfede6 65%);position:relative"><div style="position:absolute;top:-4px;width:3px;height:23px;background:#102f37;left:'+((v-1)*100)+'%"></div></div><div class="row note"><span>100%</span><span>200%</span></div><strong>'+(v<1.45?'Below':v>1.65?'Above':'Inside')+' target range</strong>'+table(['2024 stress','R million'],[['Capital',fmt(a)],['Requirement',fmt(r)],['Balance above 145%',fmt(a-1.45*r)]]))
}
el('loss').oninput=el('req').oninput=cap;cap();
set('funding',table(['GEPF','2021','2024'],Object.entries({assets:'Assets',accrued:'Accrued obligations',reserves:'Full reserves',basic:'Before reserves',full:'Including reserves'}).map(([k,n])=>[n,...S.funding.map(p=>['basic','full'].includes(k)?pct(p[k]):bn(p[k]))])))
function pension(){
 let p=S.funding[1],f=num('portion')/100,d=p.accrued+f*p.reserves;
 set('portionVal',pct(f));set('pResult',table(['March 2024','Selected basis'],[['Reserves included',bn(f*p.reserves)],['Total obligations',bn(d)],['Balance',bn(p.assets-d)],['Funding level',pct(p.assets/d)]],3))
}
el('portion').oninput=pension;pension();
