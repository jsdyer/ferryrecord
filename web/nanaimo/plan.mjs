// All journey math uses minutes relative to local midnight on the day the traveller sets out.
export const ports = {
  HSB: 'Horseshoe Bay', NAN: 'Departure Bay', TSA: 'Tsawwassen', DUK: 'Duke Point',
};

export function routes(direction) {
  const north = direction === 'island' ? ['HSB','NAN'] : ['NAN','HSB'];
  const south = direction === 'island' ? ['TSA','DUK'] : ['DUK','TSA'];
  return [north, south].map(([from,to],i)=>({
    from, to, code: from+to, number: i ? '30' : '02',
    name: ports[from]+' → '+ports[to],
    conditions: 'https://www.bcferries.com/current-conditions/'+from+'-'+to
  }));
}

export function example(which) {
  const inbound = which === 'return';
  const booked = which === 'booked';
  const route = (departure, before, crossing, after, later) =>
    ({departure, before, crossing, after, later, day:0, laterDay:0, booked, queue:10, useLater:false, laterBooked:false});
  return {
    direction:inbound?'mainland':'island', start:inbound?'06:40':'06:15', mode:'vehicle', delay:0,
    plans: inbound
      ? [route('08:40',15,102,75,'10:55'),route('07:45',30,120,45,'10:15')]
      : [route('08:35',75,102,15,'11:05'),route('07:45',45,120,30,'10:15')]
  };
}

export function minute(value) {
  if (!/^(?:[01]\d|2[0-3]):[0-5]\d$/.test(value)) return null;
  return Number(value.slice(0,2))*60 + Number(value.slice(3));
}
export function clock(total) {
  if(!Number.isInteger(total))return '—';
  const day = Math.floor(total/1440);
  const time = total - 1440*day;
  return [Math.floor(time/60),time%60].map(n=>String(n).padStart(2,'0')).join(':') +
    (day === 0 ? '' : day === -1 ? ' previous day' : day===1 ? ' next day' : ' ('+(day>0?'+':'')+day+' days)');
}
export function duration(n) {
  const h = Math.floor(n/60), m = n%60;
  return [h && h+' h', (m || !h) && m+' min'].filter(Boolean).join(' ');
}

// BC Ferries terminal and foot passenger guidance reviewed 2026-12-22.
// The HSB page does not give a walk-up foot cutoff for this crossing.
export function policy(from, mode, booked) {
  if (booked) return {open:mode==='foot' || from==='TSA' || from==='DUK' ? 60:120, close:30};
  if (from==='HSB' && mode==='vehicle') return {blocked:true};
  if (from==='HSB') return {close:30, target:true};
  return {close:mode==='foot'?10:5};
}
const valid = (v,min,max) => Number.isInteger(v)&&v>=min&&v<=max;

export function journey({start,mode,delay}, route, data) {
  const {departure,day,before,queue,crossing,after,useLater,later,laterDay} = data;
  const invalid = error => ({route,error,eligible:false});
  if(minute(start)==null || minute(departure)==null) return invalid('Enter both the trip start and scheduled sailing time.');
  if(!valid(day,0,1) || !valid(delay,0,360) || !valid(before,0,720) || !valid(after,0,720)
      || !valid(queue,0,360) || !valid(crossing,1,360)) return invalid('Complete all times in whole minutes within the marked ranges.');
  const first = minute(departure)+day*1440;
  const sail = useLater ? minute(later)+laterDay*1440 : first;
  if(useLater && (minute(later)==null || !valid(laterDay,0,1) || sail<=first))
    return invalid('Choose a replacement sailing later than the original. Check the day if it crosses midnight.');
  const booked = useLater ? data.laterBooked : data.booked;
  const rule = policy(route.from,mode,booked);
  const leave = minute(start);
  const terminal = leave + before + delay;
  const open = rule.open ? sail - rule.open : null;
  const waitOutside = open==null?0:Math.max(0,open-terminal);
  const ready = terminal + waitOutside + queue;
  const cutoff = rule.blocked ? null : sail - rule.close;
  const spare = rule.blocked ? null : cutoff-ready;
  const lastStart = rule.blocked || (rule.open && queue>rule.open-rule.close) ? null : cutoff-before-delay-queue;
  const dock = sail + crossing;
  const end = dock + after;
  const eligible = !rule.blocked && spare>=0;
  return {
    route, mode, booked, rule, leave, terminal, open, waitOutside, ready, cutoff, spare, lastStart,
    sail, first, dock, end, eligible,
    segments:eligible?[before+delay, sail-terminal, crossing, after]:[]
  };
}

export function compare(trip) {
  const choices=routes(trip.direction).map((route,i)=>journey(trip,route,trip.plans[i]));
  const fits=choices.filter(r=>r.eligible).sort((a,b)=>a.end-b.end);
  const best=fits[0];
  let title, note;
  if(choices.some(r=>r.error)) {
    title='Check the times below';
    note='Fill in both routes to compare arrivals.';
  } else if(!best) {
    title='Neither plan fits as entered';
    note='Check the booking rules and times below. Try an earlier start or a later sailing.';
  } else if(fits.length===1) {
    title='Only '+ports[best.route.from]+' fits';
    note='If you board, you could reach your destination at '+clock(best.end)+'. '+reason(choices.find(r=>!r.eligible));
  } else {
    const difference=fits[1].end-best.end;
    title=difference?ports[best.route.from]+' gets you there '+duration(difference)+' earlier':'Both routes arrive at the same time';
    note=difference?'If both sail as planned, arrive at '+clock(best.end)+' instead of '+clock(fits[1].end)+'.'
      :'Both arrive by '+clock(best.end)+' if you board. Compare the time left for check-in.';
  }
  return {choices, title, note};
}
export function reason(r) {
  if(r.error)return r.error;
  if(r.rule.blocked)return 'Horseshoe Bay requires advance booking and payment for vehicles to Departure Bay.';
  if(r.spare<0)return ports[r.route.from]+' misses the '+(r.rule.target?'planning target':'cutoff')+' by '+duration(-r.spare)+'.';
  if(r.spare===0)return 'Exactly at the '+(r.rule.target?'target':'cutoff')+'. No margin for a delay.';
  return duration(r.spare)+' before '+(r.rule.target?'the planning target':r.booked?'booking closes':'ticket sales close')+'.';
}
