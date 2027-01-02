import {importStoryboard,type StoryboardRequest,type ImportedStoryboard} from './advertising-agent.ts';
import type {BriefSession} from './advertising-brief.ts';
import type {Doc,Track} from './model.ts';

export type AdvertisingProject={project_id:string;document:Doc};
export function buildAdvertisingProject(state:BriefSession,request:StoryboardRequest,raw:string,approved:ImportedStoryboard,makeId=()=>crypto.randomUUID().replaceAll('-','')):AdvertisingProject{
 const result=importStoryboard(state,request,raw);
 if(JSON.stringify(result)!==JSON.stringify(approved)||!state.proposal)throw Error('Storyboard non validé ou modifié.');
 const brief=state.proposal.brief;
 const [width,height]=brief.format==='9:16'?[1080,1920]:brief.format==='16:9'?[1920,1080]:[1080,1080];
 const track=(type:Track['type'],name:string,clips:Track['clips']=[]):Track=>({id:makeId(),type,name,locked:false,muted:false,hidden:false,clips});
 const clips=result.scenes.map(s=>({id:makeId(),asset_id:null,start:s.start*240000,duration:s.duration*240000,source_in:0,text:s.screen}));
 return {project_id:request.id.replaceAll('-',''),document:{schema_version:2,name:brief.product+' — publicité',archived:false,settings:{width,height,fps_num:30,fps_den:1},asset_ids:[],tracks:[track('video','Visuels'),track('text','Titres publicitaires',clips),track('narration','Voix off')]}};
}
