import assert from 'node:assert/strict';
import {test} from 'node:test';
import {teamLocationPins} from '../src/lib/gameMap.ts';
const now=Date.parse('2026-11-18T00:00:00Z');
const fix=(device_id:string,lat:number,lng:number,accuracy_m=10)=>({team_id:'team',team_name:'Team',device_id,lat,lng,accuracy_m,revision:1,updated_at:new Date(now).toISOString()});
test('a team pin follows one actual player rather than averaging coordinates',()=>{
 const old={...fix('a',1,103),updated_at:new Date(now-1000).toISOString()};
 const chosen=fix('b',2,104,25);
 assert.deepEqual(teamLocationPins([old,chosen],now),[chosen]);
 assert.deepEqual(teamLocationPins([chosen,old],now),[chosen]);
});
test('selection is deterministic and teams stay separate',()=>{
 const a=fix('a',1,103),b=fix('b',2,104);
 assert.equal(teamLocationPins([b,a],now)[0].device_id,'a');
 assert.equal(teamLocationPins([a,b],now)[0].device_id,'a');
 assert.equal(teamLocationPins([a,{...b,team_id:'other'}],now).length,2);
});
test('stale and invalid fixes disappear without moving another players pin',()=>{
 const stale={...fix('a',1,103),updated_at:new Date(now-120000).toISOString()};
 assert.deepEqual(teamLocationPins([stale,fix('b',2,104)],now),[fix('b',2,104)]);
 assert.deepEqual(teamLocationPins([stale,fix('bad',NaN,104),{...fix('date',1,103),updated_at:'invalid'}],now),[]);
});
test('duplicate device readings use their newest revision',()=>{
 assert.equal(teamLocationPins([fix('a',1,103),{...fix('a',2,104),revision:2}],now)[0].lng,104);
});
