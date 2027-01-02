import {useEffect,useRef,useState} from 'react';
import {getCampaigns,getCampaign,saveCampaign} from '../../api/studio.ts';
import {canonical} from './model.ts';
import {ApiError} from '../../api/agents.ts';
import {newBrief,type BriefSession} from './advertising-brief.ts';
import {emptyAgent,snapshot,restore,recoverPlan,type AgentDraft,type Campaign,type CampaignSummary} from './advertising-campaign.ts';

// Une écriture à la fois. Une réponse incertaine suspend les enregistrements.
export function useAdvertisingCampaign(){
 const [state,setState]=useState<BriefSession>(()=>newBrief(crypto.randomUUID()));
 const [agent,setAgent]=useState<AgentDraft>(emptyAgent);
 const [rows,setRows]=useState<CampaignSummary[]>([]);
 const [loading,setLoading]=useState(true),[ready,setReady]=useState(false),[saving,setSaving]=useState(false),[error,setError]=useState('');
 const baseline=useRef(canonical(snapshot(state,agent))),version=useRef(0),lastAttempt=useRef('');
 const lock=useRef(false);
 const current=canonical(snapshot(state,agent));
 const dirty=current!==baseline.current;
 function adopt(c:Campaign){
  const next=restore(c.id,c.data);
  version.current=c.version;baseline.current=canonical(snapshot(next.state,next.agent));
  setState(next.state);setAgent(next.agent);setReady(true);
 }
 async function start(){
  if(lock.current)return;
  lock.current=true;setLoading(true);setError('');
  try{const items=await getCampaigns();setRows(items);if(items.length)adopt(await getCampaign(items[0].id));else setReady(true);}
  catch(e){setError(e instanceof Error?e.message:'Lecture impossible.');}
  finally{lock.current=false;setLoading(false);}
 }
 useEffect(()=>{void start();},[]);
 async function write(){
  if(!ready||loading||saving||lock.current||error||!dirty)return;
  const data=snapshot(state,agent),serialized=canonical(data),id=state.id;
  lock.current=true;setSaving(true);lastAttempt.current=serialized;
  try{
   const c=await saveCampaign(id,version.current,data);
   version.current=c.version;baseline.current=serialized;
   setRows(old=>[{id:c.id,version:c.version,name:c.data.draft.product,approved:c.data.approved,updated:c.updated},...old.filter(r=>r.id!==c.id)]);
  }catch(e){setError(e instanceof Error?e.message:'Enregistrement non confirmé.');}
  finally{lock.current=false;setSaving(false);}
 }
 useEffect(()=>{void write();},[state,agent,ready,loading,saving,error]);
 useEffect(()=>{
  if(!dirty&&!saving)return;
  const warn=(e:BeforeUnloadEvent)=>{e.preventDefault();e.returnValue='';};
  window.addEventListener('beforeunload',warn);return()=>window.removeEventListener('beforeunload',warn);
 },[dirty,saving]);
 async function reconcile(){
  if(lock.current)return;
  if(!ready){await start();return;}
  lock.current=true;setLoading(true);
  try{
   try{
    const c=await getCampaign(state.id),p=restore(c.id,c.data),saved=canonical(snapshot(p.state,p.agent));
    if(c.version!==version.current&&saved!==lastAttempt.current)throw Error('Une autre fenêtre a modifié cette campagne. Conserve tes textes avant de la rouvrir.');
    version.current=c.version;baseline.current=saved;
    setRows(old=>[{id:c.id,version:c.version,name:c.data.draft.product,approved:c.data.approved,updated:c.updated},...old.filter(r=>r.id!==c.id)]);
   }catch(e){if(!(e instanceof ApiError&&e.status===404&&version.current===0))throw e;}
   setError('');
  }catch(e){setError(e instanceof Error?e.message:'Relecture impossible.');}
  finally{lock.current=false;setLoading(false);}
 }
 async function open(id:string){
  if(!ready||dirty||saving||loading||lock.current)return;
  lock.current=true;setLoading(true);setError('');
  try{adopt(await getCampaign(id));}catch(e){setError(e instanceof Error?e.message:'Lecture impossible.');}
  finally{lock.current=false;setLoading(false);}
 }
 function fresh(copy=false){
  if(!ready||dirty||saving||loading||lock.current)return;
  const s=newBrief(crypto.randomUUID()),a=emptyAgent();if(copy)s.draft={...state.draft};version.current=0;baseline.current=copy?'':canonical(snapshot(s,a));lastAttempt.current='';setState(s);setAgent(a);setError('');
 }
 function recover(raw:string){
  if(!ready||dirty||saving||loading||lock.current)throw Error('Attends la sauvegarde en cours.');
  const next=recoverPlan(raw,crypto.randomUUID(),crypto.randomUUID());
  version.current=0;baseline.current='';lastAttempt.current='';setError('');setState(next.state);setAgent(next.agent);
 }
 return {state,setState,agent,setAgent,rows,ready,loading,saving,error,dirty,open,fresh,reconcile,recover};
}
