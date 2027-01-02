import test from 'node:test';
import assert from 'node:assert/strict';
import {newBrief,updateBrief,prepareStoryboard,reviewStoryboard} from '../src/features/studio/advertising-brief.ts';
import {requestStoryboard,importStoryboard} from '../src/features/studio/advertising-agent.ts';
const id='c0000000-0000-4000-8000-000000000001', rid='c0000000-0000-4000-8000-000000000002';
function setup(duration=15){
 let s=newBrief(id);
 for(const [k,v] of Object.entries({product:'Produit',audience:'PME',benefit:'Message',cta:'Découvrir',duration}))s=updateBrief(s,k,v);
 s=prepareStoryboard(s);return reviewStoryboard(s,s.proposal);
}
function response(s,r){return {schema:1,request_id:r.id,brief_id:s.id,revision:s.revision,scenes:r.slots.map(slot=>({...slot,screen:'Texte',narration:'Voix',visual:'Plan'}))};}
test('request only from reviewed current brief',()=>{
 const s=setup();assert.throws(()=>requestStoryboard({...s,reviewed:false},rid));
 const r=requestStoryboard(s,rid);assert.ok(r.prompt.includes(rid));assert.ok(r.prompt.includes('Produit'));
 assert.equal(r.slots.length,3);assert.equal(r.slots.at(-1).start+r.slots.at(-1).duration,15);
});
test('import both durations; preserve exact slots',()=>{
 for(const duration of [15,30]){const s=setup(duration),r=requestStoryboard(s,rid),v=response(s,r);
 const result=importStoryboard(s,r,JSON.stringify(v));assert.deepEqual(result.scenes,v.scenes);assert.equal(result.mode,'manual-agent-response');}
});
test('reject stale, modified requests and mismatched response identifiers',()=>{
 const s=setup(),r=requestStoryboard(s,rid),v=response(s,r),raw=JSON.stringify(v);
 for(const variant of [{...v,request_id:id},{...v,brief_id:rid},{...v,revision:0},{...v,schema:2},{...v,foo:1}])assert.throws(()=>importStoryboard(s,r,JSON.stringify(variant)));
 assert.throws(()=>importStoryboard(s,{...r,prompt:'altered'},raw));assert.throws(()=>importStoryboard(updateBrief(s,'benefit','new'),r,raw));
 const fresh=requestStoryboard(s,'c0000000-0000-4000-8000-000000000003');assert.throws(()=>importStoryboard(s,fresh,raw));
});
test('reject arbitrary operations, malformed, oversized or mistimed scenes',()=>{
 const s=setup(),r=requestStoryboard(s,rid),v=response(s,r);
 for(const patch of [{role:'cta'},{duration:0},{start:99},{screen:''},{narration:'x'.repeat(241)},{visual:'x\u0000'},{operation:'render'}]){
 const scenes=[{...v.scenes[0],...patch},...v.scenes.slice(1)];assert.throws(()=>importStoryboard(s,r,JSON.stringify({...v,scenes})));
 }for(const raw of ['not json','x'.repeat(12001),JSON.stringify({...v,scenes:[]})])assert.throws(()=>importStoryboard(s,r,raw));
});
