import test from 'node:test';
import assert from 'node:assert/strict';
import {newBrief,updateBrief,prepareStoryboard,reviewStoryboard} from '../src/features/studio/advertising-brief.ts';
import {requestStoryboard,importStoryboard} from '../src/features/studio/advertising-agent.ts';
import {buildAdvertisingProject} from '../src/features/studio/advertising-project.ts';
const id='c0000000-0000-4000-8000-000000000001',rid='c0000000-0000-4000-8000-000000000002';
function fixture(format,duration){
 let s=newBrief(id);
 for(const [k,v] of Object.entries({product:'Produit',audience:'PME',benefit:'Message',cta:'Découvrir',format,duration}))s=updateBrief(s,k,v);
 s=prepareStoryboard(s);s=reviewStoryboard(s,s.proposal);
 const request=requestStoryboard(s,rid);
 const raw=JSON.stringify({schema:1,request_id:rid,brief_id:id,revision:s.revision,scenes:request.slots.map(slot=>({...slot,screen:'Titre',narration:'Voix',visual:'Plan'}))});
 return {s,request,raw,approved:importStoryboard(s,request,raw)};
}
test('real timeline contract, all formats and durations',()=>{
 for(const [format,w,h] of [['9:16',1080,1920],['16:9',1920,1080],['1:1',1080,1080]])for(const dur of [15,30]){
  const {s,request,raw,approved}=fixture(format,dur),p=buildAdvertisingProject(s,request,raw,approved);
  assert.equal(p.project_id,rid.replaceAll('-',''));
  assert.deepEqual(p.document.settings,{width:w,height:h,fps_num:30,fps_den:1});
  assert.deepEqual(p.document.asset_ids,[]);
  assert.deepEqual(p.document.tracks.map(t=>t.type),['video','text','narration']);
  const clips=p.document.tracks[1].clips;
  assert.equal(clips.at(-1).start+clips.at(-1).duration,dur*240000);
  assert.deepEqual(clips.map(c=>[c.start,c.duration,c.text]),approved.scenes.map(s=>[s.start*240000,s.duration*240000,s.screen]));
  assert.equal(new Set([...p.document.tracks,...clips].map(x=>x.id)).size,3+clips.length);
 }
});
test('refuse modified or stale storyboard',()=>{
 const {s,request,raw,approved}=fixture('9:16',30);
 assert.throws(()=>buildAdvertisingProject(s,request,raw,{...approved,scenes:[]}));
 assert.throws(()=>buildAdvertisingProject(updateBrief(s,'product','Autre'),request,raw,approved));
});
