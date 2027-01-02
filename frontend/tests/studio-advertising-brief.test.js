import test from 'node:test';
import assert from 'node:assert/strict';
import {newBrief,normalizeBrief,updateBrief,prepareStoryboard,reviewStoryboard,localProposal,formats,languages,durations,objectives} from '../src/features/studio/advertising-brief.ts';
const id='c0000000-0000-4000-8000-000000000001';
function filled(){
 let s=newBrief(id);
 for(const [key,value] of Object.entries({product:'  Mon service  ',audience:'PME',benefit:'Gestion centralisée',cta:'Demander un devis',brand:'Ma marque',notes:'Éviter les promesses non prouvées'}))s=updateBrief(s,key,value);
 return s;
}
test('brief strict, limites et champs obligatoires',()=>{
 assert.throws(()=>normalizeBrief(newBrief(id).draft));
 assert.throws(()=>newBrief('not-an-id'));
 const v=filled().draft;
 assert.equal(normalizeBrief(v).product,'Mon service');
 for(const bad of [{...v,duration:20},{...v,format:'4:3'},{...v,language:'it'},{...v,objective:'random'},{...v,product:' '},{...v,cta:'x'.repeat(81)},{...v,brand:'\u0000'},{...v,provider:'runway'}])assert.throws(()=>normalizeBrief(bad));
});
test('all supported choices give contiguous exact-duration local proposals',()=>{
 for(const format of formats)for(const language of languages)for(const duration of durations)for(const objective of objectives){
  let s=filled();for(const [k,v] of Object.entries({format,language,duration,objective}))s=updateBrief(s,k,v);
  const p=localProposal(s);
  assert.equal(p.mode,'local-simulation');assert.equal(p.briefId,id);assert.equal(p.revision,s.revision);assert.equal(p.brief.duration,duration);
  let end=0;for(const scene of p.scenes){assert.equal(scene.start,end);assert.ok(scene.duration>0);end+=scene.duration;}assert.equal(end,duration);
  assert.equal(p.scenes[1].screen,'Gestion centralisée');assert.equal(p.scenes.at(-1).screen,'Demander un devis');
  assert.equal(p.brief.notes,s.draft.notes);assert.deepEqual(p,localProposal(s));
 }
});
test('edits invalidate proposal and review, no stale or altered acceptance',()=>{
 let s=prepareStoryboard(filled());const p=s.proposal;
 assert.equal(reviewStoryboard(s,p).reviewed,true);
 assert.throws(()=>reviewStoryboard(s,{...p,scenes:[]}));
 assert.throws(()=>reviewStoryboard(s,{...p,briefId:'another'}));
 s=updateBrief(reviewStoryboard(s,p),'benefit','Nouveau message');
 assert.equal(s.proposal,null);assert.equal(s.reviewed,false);assert.equal(s.revision,p.revision+1);
 assert.throws(()=>reviewStoryboard(s,p));
 s=prepareStoryboard(s);assert.throws(()=>reviewStoryboard(s,p));assert.equal(reviewStoryboard(s,s.proposal).reviewed,true);
});
