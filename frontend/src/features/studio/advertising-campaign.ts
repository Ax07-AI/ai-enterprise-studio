import {newBrief,prepareStoryboard,reviewStoryboard,normalizeBrief,limits,formats,durations,languages,objectives,type Brief,type BriefSession} from './advertising-brief.ts';
import {requestStoryboard,importStoryboard} from './advertising-agent.ts';
export type AgentDraft={requestId:string;raw:string;imported:boolean;approved:boolean;projectStatus:'none'|'created'|'uncertain'};
export type CampaignData=AgentDraft&{draft:Brief;revision:number;prepared:boolean;reviewed:boolean};
export type Campaign={id:string;version:number;updated:string;data:CampaignData};
export type CampaignSummary={id:string;version:number;updated:string;name:string;approved:boolean};
export const emptyAgent=():AgentDraft=>({requestId:'',raw:'',imported:false,approved:false,projectStatus:'none'});
export const campaignId=(x:unknown):x is string=>typeof x==='string'&&/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(x);
const object=(x:unknown):x is Record<string,unknown>=>!!x&&typeof x==='object'&&!Array.isArray(x);
const exact=(x:unknown,keys:string[]):x is Record<string,unknown>=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const version=(x:unknown):x is number=>typeof x==='number'&&Number.isSafeInteger(x)&&x>=1;
export function snapshot(state:BriefSession,agent:AgentDraft):CampaignData{
 return {draft:state.draft,revision:state.revision,prepared:!!state.proposal,reviewed:state.reviewed,...agent};
}
export function restore(id:string,data:unknown):{state:BriefSession;agent:AgentDraft}{
 if(!campaignId(id)||!exact(data,['draft','revision','prepared','reviewed','requestId','raw','imported','approved','projectStatus'])||!version(data.revision)||!exact(data.draft,[...Object.keys(limits),'format','duration','language','objective']))throw Error('Campagne invalide.');
 const d=data.draft;
 for(const [k,n] of Object.entries(limits))if(typeof d[k]!=='string'||(d[k] as string).length>n||/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/.test(d[k] as string))throw Error('Brief invalide.');
 if(!formats.includes(d.format as Brief['format'])||!durations.includes(d.duration as Brief['duration'])||!languages.includes(d.language as Brief['language'])||!objectives.includes(d.objective as Brief['objective']))throw Error('Brief invalide.');
 if(typeof data.prepared!=='boolean'||typeof data.reviewed!=='boolean'||typeof data.imported!=='boolean'||typeof data.approved!=='boolean'||typeof data.raw!=='string'||data.raw.length>12000||typeof data.requestId!=='string'||typeof data.projectStatus!=='string'||!['none','created','uncertain'].includes(data.projectStatus))throw Error('État invalide.');
 let state:BriefSession={...newBrief(id),revision:data.revision,draft:d as Brief};
 if(data.prepared)state=prepareStoryboard(state);
 if(data.reviewed){if(!state.proposal)throw Error('Revue périmée.');state=reviewStoryboard(state,state.proposal);}
 const agent:AgentDraft={requestId:data.requestId,raw:data.raw,imported:data.imported,approved:data.approved,projectStatus:data.projectStatus as AgentDraft['projectStatus']};
 if(agent.requestId){const req=requestStoryboard(state,agent.requestId);if(agent.imported)importStoryboard(state,req,agent.raw);}
 else if(agent.raw||agent.imported)throw Error('Réponse sans demande.');
 if((agent.approved&&!agent.imported)||(agent.projectStatus!=='none'&&!agent.approved))throw Error('État de validation invalide.');
 return {state,agent};
}
export function parseCampaign(x:unknown):Campaign|null{
 try{if(!object(x)||!campaignId(x.id)||!version(x.version)||typeof x.updated!=='string')return null;restore(x.id,x.data);return x as Campaign;}catch{return null;}
}
export function parseCampaigns(x:unknown):CampaignSummary[]|null{
 if(!Array.isArray(x)||x.length>200||!x.every(r=>object(r)&&campaignId(r.id)&&version(r.version)&&typeof r.updated==='string'&&typeof r.name==='string'&&typeof r.approved==='boolean'))return null;
 return x as CampaignSummary[];
}
// Import volontaire d'un ancien fichier, avec nouvelle identité et nouvelle revue.
export function recoverPlan(text:string,id:string,rid:string):{state:BriefSession;agent:AgentDraft}{
 if(text.length>20000)throw Error('Fichier trop volumineux.');
 const x:unknown=JSON.parse(text);
 if(!object(x)||!Array.isArray(x.storyboard))throw Error('Fichier storyboard invalide.');
 let state=prepareStoryboard({...newBrief(id),draft:normalizeBrief(x.brief)});
 state=reviewStoryboard(state,state.proposal!);
 const req=requestStoryboard(state,rid);
 const raw=JSON.stringify({schema:1,request_id:rid,brief_id:id,revision:state.revision,scenes:x.storyboard},null,2);
 importStoryboard(state,req,raw);
 return {state,agent:{...emptyAgent(),requestId:rid,raw,imported:true}};
}
