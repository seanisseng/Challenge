import {test} from 'node:test';
import assert from 'node:assert/strict';
import {stateTag,syncDelay} from '../src/lib/statePolling.ts';
test('only server-provided revision tags are used',()=>{
 assert.equal(stateTag({_etag:'1:2:3'}),'1:2:3');
 assert.equal(stateTag(undefined),undefined);assert.equal(stateTag({_etag:23}),undefined);
});
test('healthy consistency checks are slower and both modes have bounded jitter',()=>{
 assert.equal(syncDelay(true,()=>0),54_000);assert.equal(syncDelay(true,()=>1),66_000);
 assert.equal(syncDelay(false,()=>0),4500);assert.equal(syncDelay(false,()=>1),5500);
});
