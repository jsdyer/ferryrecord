import {checkedRoute,capacityReading} from '../sailings.mjs?v=na1';

// BC adopted year-round UTC−7 in 2026. Older browser timezone tables still change in November.
export const pacificISO = ms => new Date(ms-7*3600000).toISOString();
export function upcoming(feed, code, now=Date.now()) {
  const today=pacificISO(now).slice(0,10);
  const tomorrow=pacificISO(now+86400000).slice(0,10);
  const {checked,route}=checkedRoute(feed,code,now,today);
  const result=[];
  for(const row of route.sailings) {
    if(!row || ![today,tomorrow].includes(row.serviceDate) || row.status!=='scheduled' || row.sailingStatus!=='future')continue;
    const match=/^(1[0-2]|[1-9]):([0-5]\d)\s+(am|pm)$/i.exec(row.scheduledTime);
    if(!match)continue;
    const h=Number(match[1])%12+(match[3].toLowerCase()==='pm'?12:0);
    const time=String(h).padStart(2,'0')+':'+match[2];
    const when=Date.parse(row.serviceDate+'T'+time+':00-07:00');
    if(when<=now)continue;
    result.push({date:row.serviceDate,time,when,fill:capacityReading(row,now)});
  }
  return {today, checked, rows:result.sort((a,b)=>a.when-b.when)};
}
