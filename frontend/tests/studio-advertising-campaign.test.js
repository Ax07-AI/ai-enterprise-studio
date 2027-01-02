import test from 'node:test';
import assert from 'node:assert/strict';
import {newBrief,updateBrief} from '../src/features/studio/advertising-brief.ts';
import {snapshot,emptyAgent,restore,recoverPlan} from '../src/features/studio/advertising-campaign.ts';
const id='c0000000-0000-4000-8000-000000000001',rid='c0000000-0000-4000-8000-000000000002';
test('unfinished brief survives round trip',()=>{
 const state=updateBrief(newBrief(id),'product','Hybrid Synth Pro');
 assert.deepEqual(restore(id,JSON.parse(JSON.stringify(snapshot(state,emptyAgent())))),{state,agent:emptyAgent()});
});
test('recover backup under new identity, require new review, preserve all scene text',()=>{
 const brief={...newBrief(id).draft,product:'Synth',audience:'Producteurs',benefit:'Message',cta:'Découvrir'};
 const storyboard=[['hook',0,3],['benefit',3,8],['cta',11,4]].map(([role,start,duration])=>({role,start,duration,screen:'Titre',narration:'Voix',visual:'Plan'}));
 const recovered=recoverPlan(JSON.stringify({brief,storyboard}),id,rid);
 assert.equal(recovered.agent.approved,false);
 assert.equal(recovered.agent.imported,true);
 assert.deepEqual(JSON.parse(recovered.agent.raw).scenes,storyboard);
 recovered.agent.approved=true;recovered.agent.projectStatus='created';
 const saved=snapshot(recovered.state,recovered.agent);
 assert.deepEqual(restore(id,JSON.parse(JSON.stringify(saved))),recovered);
 assert.throws(()=>restore(rid,saved));
 assert.throws(()=>restore(id,{...saved,raw:'{}'}));
});
