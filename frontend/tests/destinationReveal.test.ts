import assert from 'node:assert/strict';
import {test} from 'node:test';
import {destinationRevealKey} from '../src/lib/destinationReveal.ts';
test('no popup key exists before an explicit destination reveal',()=>{
 assert.equal(destinationRevealKey('room','team',0,undefined),null);
 assert.equal(destinationRevealKey('room','team',0,{destination_revealed_at:null,revealed_destination:null}),null);
});
test('acknowledgement is scoped to the team, round and reveal event',()=>{
 const map={destination_revealed_at:'2026-12-03T01:00:00Z',revealed_destination:{lat:1.3,lng:103.9}};
 const first=destinationRevealKey('room','team',0,map);
 assert.ok(first);
 assert.equal(destinationRevealKey('room','team',0,map),first);
 assert.notEqual(destinationRevealKey('room','other',0,map),first);
 assert.notEqual(destinationRevealKey('room','team',1,map),first);
});
