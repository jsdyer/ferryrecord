import {test} from 'node:test';
import assert from 'node:assert/strict';
import {example,minute,clock,compare,policy,routes} from '../web/nanaimo/plan.mjs';
import {upcoming} from '../web/nanaimo/board.mjs';

test('vehicles need advance payment in one direction, with no guessed ETA on that option',()=>{
  const {choices:[north,south],title}=compare(example('drive'));
  assert.equal(north.eligible,false);
  assert.equal(north.rule.blocked,true);
  assert.deepEqual(north.segments,[]);
  assert.equal(south.eligible,true);
  assert.equal(south.spare,30);
  assert.equal(title,'Only Tsawwassen fits');
  const back=compare(example('return')).choices;
  assert.ok(back.every(r=>r.eligible));
  assert.deepEqual(back.map(r=>r.route.code),['NANHSB','DUKTSA']);
  assert.deepEqual(back.map(r=>r.rule.close),[5,5]);
});

test('a longer crossing wins the booked example until traffic costs a check-in',()=>{
  const trip=example('booked');
  const {choices:[north,south]}=compare(trip);
  assert.equal(north.end-south.end,17);
  assert.deepEqual([clock(north.end),clock(south.end)],['10:32','10:15']);
  assert.deepEqual([north.spare,south.spare],[25,5]);
  for(const r of [north,south])assert.equal(r.segments.reduce((a,b)=>a+b),r.end-r.leave);
  trip.delay=5;
  assert.equal(compare(trip).choices[1].spare,0);
  trip.delay=20;
  const delayed=compare(trip);
  assert.deepEqual(delayed.choices.map(r=>r.spare),[5,-15]);
  assert.equal(delayed.title,'Only Horseshoe Bay fits');
  trip.delay=26;
  assert.match(compare(trip).title,/Neither/);
});

test('replacement has its own booking and timing, including a day change',()=>{
  const trip=example('booked'), north=trip.plans[0];
  north.useLater=true;
  assert.equal(compare(trip).choices[0].rule.blocked,true);
  north.laterBooked=true;
  const later=compare(trip).choices[0];
  assert.equal(later.sail-later.first,150);
  assert.equal(later.waitOutside,95);
  assert.equal(later.ready,later.open+north.queue);
  north.later='05:00';
  assert.ok(compare(trip).choices[0].error);
  north.laterDay=1;
  assert.equal(clock(compare(trip).choices[0].end),'06:57 next day');
  north.queue=100;
  assert.equal(compare(trip).choices[0].lastStart,null);
});

test('the four routes keep different ticket and booking windows',()=>{
  for(const direction of ['island','mainland']){
    for(const r of routes(direction)){
      assert.deepEqual(policy(r.from,'foot',true),{open:60,close:30});
      assert.equal(policy(r.from,'vehicle',true).open,r.number==='02'?120:60);
      assert.equal(policy(r.from,'foot',false).close,r.from==='HSB'?30:10);
      assert.equal(policy(r.from,'foot',false).target===true,r.from==='HSB');
    }
  }
});

test('invalid durations, missing data and invalid times never produce an apparent winner',()=>{
  for(const bad of [null,NaN,0,-3,361,2.5,Infinity]){
    const trip=example('booked');
    trip.plans[0].crossing=bad;
    assert.equal(compare(trip).title,'Check the times below');
  }
  for(const t of ['24:00','22:73','00:61','00:00:30',''])assert.equal(minute(t),null);
  assert.equal(clock(-5),'23:55 previous day');
  assert.equal(clock(1440),'00:00 next day');
  const night=example('booked');
  night.start='22:00';
  Object.assign(night.plans[0],{departure:'00:45',day:1});
  assert.equal(clock(compare(night).choices[0].end),'02:42 next day');
});

test('equal arrival times are explicit',()=>{
  const trip=example('booked');
  trip.plans[1].after+=17;
  assert.match(compare(trip).title,/same time/);
});

const now=Date.parse('2026-12-22T07:04:00Z');
const serviceDate='2026-12-22';
const checkedAt=new Date(now-180000).toISOString();
const status={serviceDate,status:'scheduled',sailingStatus:'future',carCapacityKnown:true,carFill:30,observedAt:checkedAt};
const route={serviceDate,routeCode:'DUKTSA',checkedAt,dataStatus:'available',
  sailings:[{...status,scheduledTime:'12:45 pm'}, {...status,scheduledTime:'12:02 am'}, {...status,scheduledTime:'12:15 am'},
  {...status,scheduledTime:'11:61 am'}, {...status,scheduledTime:'1:45 pm',sailingStatus:'past'},
  {...status,scheduledTime:'4:30 pm',status:'cancelled'}, {...status,scheduledTime:'3:50 am',serviceDate:'2026-12-23',carCapacityKnown:false},
  {...status,scheduledTime:'7:00 pm',serviceDate:'2026-12-24'}]};
const feed={routes:[route],meta:{stale:false}};

test('feed uses BC time at midnight, tomorrow, 12-hour parsing and only future scheduled departures',()=>{
  const list=upcoming(feed,'DUKTSA',now);
  assert.equal(list.today,serviceDate);
  assert.deepEqual(list.rows.map(r=>r.time),['00:15','12:45','03:50']);
  assert.equal(list.rows[0].fill,'30% shown filled');
  assert.equal(list.rows.at(-1).fill,'Unavailable');
});

test('missing or stale feeds fail closed',()=>{
  assert.throws(()=>upcoming(feed,'HSBNAN',now));
  assert.throws(()=>upcoming(feed,'DUKTSA',now+1800000));
  assert.throws(()=>upcoming({...feed,meta:{stale:true}},'DUKTSA',now));
  assert.throws(()=>upcoming({...feed,routes:[{...route,sailings:null}]},'DUKTSA',now));
});
