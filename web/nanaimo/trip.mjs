import {routes,example,compare,clock,duration,reason} from './plan.mjs';
import {upcoming,pacificISO} from './board.mjs';
import {endpoint} from '../sailings.mjs?v=na1';

const $=id=>document.getElementById(id);
function el(tag,text,cls){
  const node=document.createElement(tag);
  if(text!=null)node.textContent=text;
  if(cls)node.className=cls;
  return node;
}
const field=(card,name)=>card.querySelector('[data-field="'+name+'"]');
const cards=[0,1].map((_,i)=>{
  const card=$('ticket').content.firstElementChild.cloneNode(true);
  card.querySelector('h3').id='route-'+i;
  card.setAttribute('aria-labelledby','route-'+i);
  card.querySelector('.controls').setAttribute('role','group');
  card.querySelector('.controls').setAttribute('aria-labelledby','route-'+i);
  $('cards').append(card);
  return card;
});
const names=['direction','mode','start','delay'];
const examples=['drive','booked','return'];
let current='', feed=null, lastLoad=0, expiry=null;
const provenance=[null,null];

function read(){
  const state=Object.fromEntries(names.map(id=>[id,$(id).value]));
  state.delay=$('delay').valueAsNumber+($('traffic').checked?20:0);
  state.plans=cards.map(card=>Object.fromEntries(
    [...card.querySelectorAll('[data-field]')].map(input=>[input.dataset.field,
      input.type==='checkbox'?input.checked:input.type==='number'?input.valueAsNumber:
      input.tagName==='SELECT'?Number(input.value):input.value])));
  return state;
}

function sample(which) {
  current=which;
  const data=example(which);
  names.forEach(id=>$(id).value=data[id]);
  $('traffic').checked=false;
  data.plans.forEach((plan,i)=>{
    for(const [key,value] of Object.entries(plan)){
      const input=field(cards[i],key);
      if(input.type==='checkbox')input.checked=value;
      else input.value=value;
    }
  });
  clearBoard();
  $('change-note').textContent=which==='booked'?'Try the delay to see the lead change.':'Use your own sailing and travel times.';
  render();
}

function renderTicket(card,r,i){
  card.querySelector('.over').textContent='Route '+r.route.number;
  card.querySelector('h3').textContent=r.route.name;
  card.querySelector('.operator').href=r.route.conditions;
  const paid=r.route.from==='HSB' && $('mode').value==='vehicle';
  field(card,'booked').nextElementSibling.textContent=paid?'Assume prepaid vehicle booking':'Assume confirmed booking';
  const useLater=field(card,'useLater').checked;
  card.querySelector('.later').hidden=!useLater;
  field(card,'booked').disabled=useLater;
  const result=card.querySelector('.result');
  result.replaceChildren();
  result.classList.toggle('stop',!r.eligible);
  if(r.error) {
    result.append(el('strong',r.error));
    return;
  }
  if(useLater)result.append(el('b','Later sailing · '+duration(r.sail-r.first)+' extra'));
  const ticket = r.rule.blocked?'Prepayment required':r.eligible?'Arrive at '+clock(r.end):r.rule.target?'Outside target':'Missed cutoff';
  result.append(el('h4',ticket),el('p',reason(r)));
  if(r.rule.blocked) {
    result.append(el('p','Check prepaid availability before travelling. A short line cannot substitute for a booking.'));
  } else {
    const list=el('dl');
    const line=(label,value)=>list.append(el('dt',label),el('dd',value));
    line('Reach terminal area',clock(r.terminal));
    if(r.open!=null)line('Check-in opens',clock(r.open));
    if(r.waitOutside)line('Wait off site',duration(r.waitOutside));
    line('Ready at booth',clock(r.ready));
    line(r.rule.target?'Personal target':r.booked?'Booking cutoff':'Ticket sales close',clock(r.cutoff));
    line('Latest possible start¹',r.lastStart===null?'No fit':clock(r.lastStart));
    line('Scheduled sailing',clock(r.sail));
    if(r.eligible){
      line('Reach dock',clock(r.dock));
      line('Door to door',duration(r.end-r.leave));
    }
    result.append(list);
    if(r.rule.target)result.append(el('p','The 30-minute walk-on target is an assumption. Confirm the sales deadline with BC Ferries.'));
    if(!r.booked)result.append(el('p','Without a booking, boarding depends on your place in line and available space.'));
    if(r.open!=null && r.waitOutside)result.append(el('p','Wait away from the terminal until the window opens. The time at check-in runs from opening.'));
    if(r.route.from==='NAN' && r.booked && r.mode==='vehicle')result.append(el('p','Departure Bay recommends arrival 30–60 minutes before departure.'));
    if(r.mode==='foot' && r.booked)result.append(el('p','Assumes an individual kiosk redemption for the next sailing.'));
    result.append(el('small',r.lastStart==null?'Your check-in time exceeds the booking window.':'¹ Leaves no extra margin. Allow more time in practice.'));
  }
  if(provenance[i])result.append(el('small',provenance[i].label));
}

function track(r,scale){
  const row=el('div',null,'track');
  const head=el('div',null,'between');
  head.append(el('b',r.route.name));
  const verdict=r.error?'Check inputs':r.rule.blocked?'Booking required':r.spare<0?(r.rule.target?'Outside target':'Missed cutoff'):clock(r.end);
  head.append(el('strong',verdict));
  row.append(head);
  if(!r.eligible) {
    row.classList.add('unavailable');
    row.append(el('span',r.error?'Review the details below.':r.rule.blocked?'No drive-up vehicles on this crossing.':reason(r)));
    return row;
  }
  const bar=el('div',null,'bar');
  bar.setAttribute('aria-hidden','true');
  for(const n of r.segments){
    const part=el('span');
    part.style.width=n/scale*100+'%';
    bar.append(part);
  }
  const line=el('div',null,'tripline');
  line.append(el('span','Sail '+clock(r.sail)+' · '+duration(r.end-r.leave)+' total'),
    el('span',r.spare?duration(r.spare)+(r.rule.target?' to target':' to cutoff'):'No spare time'));
  row.append(bar,line);
  return row;
}

function render(){
  const state=read();
  const {choices,title,note}=compare(state);
  document.querySelectorAll('[data-demo]').forEach(btn=>btn.setAttribute('aria-pressed',String(btn.dataset.demo===current)));
  $('scenario').textContent=(current?'Example · ':'Estimate · ')+
    (state.direction==='island'?(current?'Langley':'Mainland')+' to Nanaimo':'Nanaimo to '+(current?'Langley':'mainland'))+
    ' · '+(state.mode==='vehicle'?'Vehicle':'Foot passenger');
  $('answer').textContent=title;
  $('explain').textContent=note;
  const scale=Math.max(1,...choices.map(r=>r.eligible?r.end-r.leave:0));
  $('tracks').replaceChildren(...choices.map(r=>track(r,scale)));
  document.querySelector('.legend').hidden=scale===1;
  choices.forEach((r,i)=>renderTicket(cards[i],r,i));
  const tripDate=provenance.find(Boolean)?.dayZero;
  const timing=$('timing-note');
  timing.hidden=!tripDate;
  if(tripDate) {
    const passed=Date.parse(tripDate+'T'+state.start+':00-07:00')<Date.now();
    timing.textContent='Journey starts '+tripDate+'. '+(passed?'This start is in the past. Change the day or time. ':'')+
      (provenance.every(Boolean)?'Check both schedules again before leaving.':'Only one departure was copied. Verify the other time and date.');
  }
  $('copy').disabled=choices.some(r=>r.error);
  $('copy-note').textContent='';
  $('manual-copy').hidden=true;
  $('manual-copy').value='';
}

function itinerary(){
  const state=read();
  return [
    'Ferry Record · '+$('scenario').textContent,
    ($('timing-note').hidden?'':$('timing-note').textContent+'\n')+'Leave '+state.start+' · BC local time · '+state.delay+' min extra delay',
    $('answer').textContent+'. '+$('explain').textContent,
    ...cards.map((c,i)=>{
      const r=state.plans[i];
      const booked=r.useLater?r.laterBooked:r.booked;
      return [c.querySelector('h3').textContent+' · '+(booked?'assumes a booking':'no booking'),
        'Scheduled '+(r.useLater?r.later:r.departure)+((r.useLater?r.laterDay:r.day)?' next day':''),
        'Minutes to terminal / at check-in / crossing / from dock',
        [r.before,r.queue,r.crossing,r.after].join(' / '),
        c.querySelector('.result').innerText,c.querySelector('.operator').href].join('\n');
    }),
    'Illustrative only. Confirm actual schedule, rules and availability with BC Ferries.',
    'https://coolcode.ca/ferryrecord/nanaimo/'
  ].join('\n\n');
}

function clearBoard(){
  clearTimeout(expiry);
  lastLoad++;
  feed=null;
  $('lookup-day').hidden=true;
  provenance.fill(null);
  $('board').replaceChildren();
  $('feed-note').textContent='';
}
function changed(){
  current='';
  if(location.hash)history.replaceState(null,'',location.pathname);
}
$('planner').addEventListener('input',event=>{
  const input=event.target;
  if(input.id==='day-zero'){
    provenance.fill(null);
    $('feed-note').textContent='Choose new departures. Previous entries are now manual estimates.';
    render();
    showBoard();
    return;
  }
  if(!input.matches('input,select'))return;
  changed();
  const i=cards.indexOf(input.closest('.ticket'));
  if(i>=0 && ['day','departure','useLater','later','laterDay'].includes(input.dataset.field))provenance[i]=null;
  if(input.id==='direction'||input.id==='mode'){
    for(const card of cards){
      field(card,'booked').checked=false;
      field(card,'laterBooked').checked=false;
      field(card,'useLater').checked=false;
      if(input.id==='direction'){
        const before=field(card,'before'),after=field(card,'after');
        [before.value,after.value]=[after.value,before.value];
        field(card,'departure').value='';
        field(card,'later').value='';
        field(card,'day').value='0';
        field(card,'laterDay').value='0';
      }
    }
    clearBoard();
    $('change-note').textContent=input.id==='direction'?'Legs swapped. Enter new sailings and check bookings.':'Bookings reset. Review your travel and transfer times.';
  }else $('change-note').textContent='Check dates, times and availability with BC Ferries.';
  render();
});
for(const b of document.querySelectorAll('[data-demo]'))b.onclick=()=>{
  history.replaceState(null,'',location.pathname+'#'+b.dataset.demo);
  sample(b.dataset.demo);
};
document.querySelector('[data-example]').onclick=event=>{
  event.preventDefault();
  history.replaceState(null,'',location.pathname+'#booked');
  sample('booked');
  document.querySelector('[data-demo="booked"]').focus();
  $('planner').scrollIntoView();
};
window.addEventListener('hashchange',()=>{
  const key=location.hash.slice(1);
  if(examples.includes(key))sample(key);
});
$('copy').onclick=async()=>{
  const text=itinerary();
  try{
    await navigator.clipboard.writeText(text);
    $('copy-note').textContent='Itinerary copied.';
  }catch{
    $('manual-copy').hidden=false;
    $('manual-copy').value=text;
    $('manual-copy').select();
    $('copy-note').textContent='Select and copy the itinerary below.';
  }
};
$('print').onclick=()=>window.print();

function showBoard() {
  const now=Date.now();
  const board=$('board');
  board.replaceChildren();
  clearTimeout(expiry);
  if(!feed)return;
  const dayZero=$('day-zero').value;
  let count=0;
  if(pacificISO(now).slice(0,10)!==$('day-zero').options[0].value){
    $('feed-note').textContent='The service date changed. Check both routes again.';
    return;
  }
  routes($('direction').value).forEach((route,i)=>{
    const side=el('div');
    side.append(el('h3',route.name));
    const link=el('a','Verify with BC Ferries');
    link.href=route.conditions;
    link.target='_blank';
    link.rel='noreferrer';
    side.append(link);
    board.append(side);
    try{
      const group=upcoming(feed,route.code,now);
      const times=group.rows.filter(row=>row.date>=dayZero);
      count+=times.length;
      side.append(el('p','Checked '+pacificISO(group.checked).slice(0,16).replace('T',' ')+' BC time.'));
      if(!times.length)side.append(el('p','No upcoming scheduled trips in this feed. Try the operator.'));
      for(const row of times){
        const button=el('button',row.date+' · '+row.time);
        button.type='button';
        button.dataset.choice=route.code+row.when;
        button.append(el('span',$('mode').value==='vehicle'?'Car deck · '+row.fill:'Use this sailing time'));
        button.onclick=()=>{
          let fresh;
          try{fresh=upcoming(feed,route.code).rows.some(s=>s.when===row.when);}catch{fresh=false;}
          if(!fresh){
            showBoard();
            $('feed-note').textContent='The time is no longer current. Please check again.';
            return;
          }
          const card=cards[i];
          const later=field(card,'useLater').checked;
          const id=later?'later':'departure';
          const day=row.date===dayZero?'0':'1';
          field(card,id).value=row.time;
          field(card,later?'laterDay':'day').value=day;
          field(card,later?'laterBooked':'booked').checked=false;
          changed();
          provenance[i]={dayZero,label:'Copied '+row.date+' at '+row.time+' from the unofficial feed. Recheck the schedule before leaving.'};
          $('change-note').textContent='Time copied for Route '+route.number+'. Check the day, trip start, booking and crossing duration.';
          $('feed-note').textContent='Route '+route.number+' · '+row.date+' at '+row.time+' applied. Booking assumption reset.';
          render();
          field(card,id).focus({preventScroll:true});
          card.scrollIntoView({block:'start'});
        };
        side.append(button);
      }
    }catch{
      side.append(el('p','No fresh information for this direction. Open BC Ferries to check.'));
    }
  });
  if(!count)$('feed-note').textContent='No fresh upcoming times available here. Use the official links.';
  if(count)expiry=setTimeout(()=>{
    // Refresh stale readings without discarding a keyboard user's place.
    const active=board.contains(document.activeElement)?document.activeElement.dataset.choice:null;
    showBoard();
    if(active){
      const target=[...board.querySelectorAll('button')].find(b=>b.dataset.choice===active);
      (target||$('lookup')).focus({preventScroll:true});
    }
  },30000);
}
$('lookup').onclick=async()=>{
  const request=++lastLoad;
  const direction=$('direction').value,mode=$('mode').value;
  $('lookup').disabled=true;
  $('board').replaceChildren();
  clearTimeout(expiry);
  feed=null;
  $('lookup-day').hidden=true;
  $('feed-note').textContent='Checking the unofficial feed…';
  try{
    const r=await fetch(endpoint,{credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(12000)});
    if(!r.ok)throw Error();
    const data=await r.json();
    if(request!==lastLoad||direction!==$('direction').value||mode!==$('mode').value)return;
    feed=data;
    const now=Date.now();
    const days=[pacificISO(now).slice(0,10),pacificISO(now+86400000).slice(0,10)];
    const previous=provenance.find(Boolean)?.dayZero;
    $('day-zero').replaceChildren(...days.map((day,i)=>new Option((i?'Tomorrow':'Today')+' · '+day, day)));
    if(previous && days.includes(previous))$('day-zero').value=previous;
    else if(previous){
      provenance.fill(null);
      render();
    }
    $('lookup-day').hidden=false;
    $('feed-note').textContent='Choose the day your trip starts in BC. Each time fills one route, or its later sailing if selected. Check both days and times.';
    showBoard();
  }catch{
    if(request!==lastLoad)return;
    $('feed-note').textContent='Could not load the unofficial feed. You can still enter times from the operator links above.';
  }finally{
    $('lookup').disabled=false;
  }
};

sample(examples.includes(location.hash.slice(1))?location.hash.slice(1):'drive');
$('planner').hidden=false;
