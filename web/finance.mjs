const {years,names}=JSON.parse(document.getElementById('accounts').textContent);
const el=id=>document.getElementById(id);
const query=new URLSearchParams(location.search);
const codes=Object.keys(names).sort(), latest=Object.keys(years).sort().at(-1);
const node=(tag,text,cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n};
const cash=n=>(n<0?'−':'')+'$'+Math.abs(n).toLocaleString('en-CA');
const million=n=>(n<0?'−':'')+'$'+(Math.abs(n)/1000).toFixed(3)+'M';
const funded=r=>r.transport+r.affordability+r.subsidy;
const label=c=>c+' · '+names[c];
const line=el('line'), fy=el('fy'), metric=el('metric'), penaltyRoute=el('penalty-route');
for(const y of Object.keys(years).sort().reverse())fy.add(new Option(y,y));
for(const c of codes)for(const menu of [line,penaltyRoute])menu.add(new Option(label(c),c));
if(Object.hasOwn(years,query.get('year')))fy.value=query.get('year');
line.value=codes.includes(query.get('route'))?query.get('route'):'01';
if([...metric.options].some(o=>o.value===query.get('by')))metric.value=query.get('by');
if(query.has('trips'))el('trips').value=query.get('trips');
function share(){
 const url=new URL(location.href);
 url.search=new URLSearchParams({route:line.value,year:fy.value,by:metric.value,trips:el('trips').value});
 history.replaceState(null,'',url);
 url.hash='compare';el('copy').href=url;
 url.hash='penalty';el('penalty-link').href=url;
}
function penalty(){
 const row=years[latest].penalties.rows[line.value], count=el('trips');
 const out=el('bill');
 out.replaceChildren(node('p',latest+' rate · '+cash(row.rate)+' per qualifying round trip'));
 if(count.value!==''&&count.validity.valid){
  out.append(node('strong',cash(row.rate*count.valueAsNumber)+' in this example'),
   node('p','This multiplies the published rate by your count. The contractual classification and annual reconciliation determine the actual reduction.'));
 }else out.append(node('p','Enter 0 to 10,000 round trips, in steps of half a trip.'));
 out.append(node('p','Recorded on Route '+line.value+' in fiscal '+latest+' · '+row.count+' qualifying round trips · '+cash(row.total)+' reduction.'));
 share();
}
function bar(value,max){
 const track=node('span','','axis'),fill=node('i','',value<0?'loss':'');
 fill.style.width=50*Math.abs(value)/max+'%';
 track.append(fill);track.setAttribute('aria-hidden','true');return track;
}
function select(code){
 line.value=code;draw();
 el('compare').scrollIntoView();line.focus({preventScroll:true});
}
for(const [code,title] of [['01','Tsawwassen to Swartz Bay'],['30','Compare accounting methods on Route 30'],['08','Bowen Island'],['10','Northern route']]){
 const b=node('button',title);b.type='button';b.onclick=()=>select(code);b.dataset.code=code;el('picks').append(b);
}
function rank(){
 const rows=years[fy.value].routes;
 const value=c=>metric.value==='funding'?funded(rows[c]):rows[c][metric.value];
 const max=Math.max(1,...codes.map(c=>Math.abs(value(c))));
 el('ranking').replaceChildren(...[...codes].sort((a,b)=>value(b)-value(a)).map(c=>{
  const b=node('button','','rank');
  b.type='button';b.setAttribute('aria-pressed',String(c===line.value));b.onclick=()=>select(c);
  b.append(node('span',label(c)),bar(value(c),max),node('strong',million(value(c))));return b;
 }));
 share();
}
function draw(){
 const item=years[fy.value],r=item.routes[line.value];
 for(const b of el('picks').children)b.setAttribute('aria-pressed',String(b.dataset.code===line.value));
 const out=el('account'),funds=funded(r);
 const steps=[['Operating revenue',r.revenue],['Operating expenses',-r.expenses],['Cost of capital',r.capital],['Asset gains or losses',r.assets],['Before listed funding',r.before],['Ferry transportation fees',r.transport],['Fare affordability funding',r.affordability],['Federal–provincial subsidy',r.subsidy],['Net regulatory earnings',r.regulatory],['Net IFRS earnings',r.ifrs]];
 const max=Math.max(1,...steps.map(([,v])=>Math.abs(v)));
 out.replaceChildren(node('h3',label(line.value)+' · fiscal '+fy.value),
  node('p',million(r.regulatory)+' regulatory result after '+million(funds)+' in the three funding lines. Under IFRS the result was '+million(r.ifrs)+'.'+(r.regulatory*r.ifrs<0?' The route shows a gain under one method and a loss under the other.':'')),
  node('p','CAD millions · Costs and losses extend left. The bold rows show results at different stages. IFRS gives a separate accounting result.'));
 for(const [i,[name,v]] of steps.entries()){
  const row=node('div','','step'+([4,8,9].includes(i)?' checkpoint':''));
  row.append(node('span',name),bar(v,max),node('span',million(v)));out.append(row);
 }
 out.append(node('p','Tariff revenue of '+million(r.tariff)+' is included in operating revenue. '));
 const a=node('a','How the accounts fit together ↓');a.href='#statements';out.lastChild.append(a);
 el('history').href='../routes/'+line.value+'/';
 el('proof').href=item.url+'#page='+r.page;
 const keys=Object.keys(item.routes[codes[0]]).filter(k=>k!=='page');
 const csv=[['year_end','route','crossing',...keys.map(k=>k+'_CAD'), 'listed_funding_CAD','source'],
 ...codes.map(c=>[fy.value+'-03-31',c,names[c],...keys.map(k=>item.routes[c][k]*1000),funded(item.routes[c])*1000,item.url+'#page='+item.routes[c].page])];
 el('csv').href='data:text/csv;charset=utf-8,'+encodeURIComponent(csv.map(row=>row.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n'));
 penaltyRoute.value=line.value;penalty();rank();
}
const a=node('a','Link to this cancellation example');a.id='penalty-link';el('calculator').append(a);
line.onchange=fy.onchange=draw;
penaltyRoute.onchange=()=>{line.value=penaltyRoute.value;draw()};
metric.onchange=rank;el('trips').oninput=penalty;
el('compare').hidden=el('calculator').hidden=false;
draw();
if(['#compare','#penalty','#statements'].includes(location.hash))el(location.hash.slice(1)).scrollIntoView();
