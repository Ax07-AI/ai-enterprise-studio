import {useRef,useState} from 'react';
import {createAdvertisingProject} from '@/api/studio';
import {studioHref} from '@/components/layout/navigation';
import {buildAdvertisingProject} from './advertising-project';
import {ApiError} from '@/api/agents';
import type {Project} from './model';
import {Button} from '@/components/ui/button';
import {Textarea} from '@/components/ui/textarea';
import {Input} from '@/components/ui/input';
import {Badge} from '@/components/ui/badge';
import {requestStoryboard,importStoryboard,type StoryboardRequest,type ImportedStoryboard} from './advertising-agent';
import type {BriefSession} from './advertising-brief';

export default function AdvertisingAgentPanel({state,onBusy}:{state:BriefSession;onBusy:(busy:boolean)=>void}){
 const [request,setRequest]=useState<StoryboardRequest|null>(null);
 const [raw,setRaw]=useState(''),[result,setResult]=useState<ImportedStoryboard|null>(null),[approved,setApproved]=useState(false),[error,setError]=useState('');
 const [project,setProject]=useState<Project|null>(null),[creating,setCreating]=useState(false),[uncertainId,setUncertainId]=useState('');
 const lock=useRef(false);
 async function create(){
  if(!request||!result||!approved||lock.current||project||uncertainId)return;
  let input;
  try{input=buildAdvertisingProject(state,request,raw,result);}catch(e){setError(e instanceof Error?e.message:'Projet invalide.');return;}
  lock.current=true;setCreating(true);onBusy(true);setError('');
  try{setProject(await createAdvertisingProject(input));}
  catch(e){if(!(e instanceof ApiError)||e.status===409)setUncertainId(input.project_id);setError(e instanceof Error?e.message:'Création non confirmée.');}
  finally{lock.current=false;setCreating(false);onBusy(false);}
 }
 function downloadPlan(){
  if(!request||!result||!approved||!state.proposal)return;
  const blob=new Blob([JSON.stringify({brief:state.proposal.brief,request_id:request.id,brief_id:request.briefId,revision:request.revision,storyboard:result.scenes},null,2)],{type:'application/json'});
  const url=URL.createObjectURL(blob),a=document.createElement('a');
  a.href=url;a.download='storyboard-'+request.id+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 }
 function prepare(){
  if(creating||project||uncertainId)return;
  try{setRequest(requestStoryboard(state,crypto.randomUUID()));setRaw('');setResult(null);setApproved(false);setError('');}
  catch(e){setError(e instanceof Error?e.message:'Demande invalide.');}
 }
 function fillFixture(){
  if(!request||!state.proposal||creating||project||uncertainId)return;
  // Exemple déterministe issu du storyboard local, pas une réponse fournisseur.
  const scenes=state.proposal.scenes.map(s=>({...s,screen:[...s.screen].slice(0,120).join('')}));
  setRaw(JSON.stringify({schema:1,request_id:request.id,brief_id:request.briefId,revision:request.revision,scenes},null,2));
  setResult(null);setApproved(false);setError('');
 }
 function receive(){
  if(!request||creating||project||uncertainId)return;
  setApproved(false);setResult(null);
  try{setResult(importStoryboard(state,request,raw));setError('');}
  catch(e){setError(e instanceof Error?e.message:'Réponse invalide.');}
 }
 return <section className="grid gap-3 border-t pt-4 min-w-0">
  <h3 className="font-semibold">Storyboard par l’agent Vidéo</h3>
  <p className="text-sm text-muted-foreground">Prépare une tâche texte à copier dans le mode individuel de Command HQ. Garde cette page ouverte. Aucun appel IA ne part du Studio.</p>
  <Button type="button" variant="outline" disabled={creating||!!project||!!uncertainId} onClick={prepare}>{request?'Préparer une nouvelle demande':'Préparer la demande IA'}</Button>
  {request&&<>
   <label className="grid gap-1 text-sm">Titre de la tâche<Input readOnly value={request.title} onFocus={e=>e.target.select()}/></label>
   <label className="grid gap-1 text-sm">Consigne à copier<Textarea readOnly rows={7} value={request.prompt} onFocus={e=>e.target.select()}/></label>
   <p className="text-xs text-muted-foreground">Dans le mode individuel, choisis l’agent Vidéo et copie le titre et la consigne. Vérifie le fournisseur, le coût estimé et le plafond avant toute exécution. Ne lance pas une tâche de rendu. Colle ici uniquement le JSON de la réponse.</p>
   <Button type="button" variant="outline" disabled={creating||!!project||!!uncertainId} onClick={fillFixture}>Remplir une réponse de test (sans IA)</Button>
   <label className="grid gap-1 text-sm">Réponse JSON<Textarea rows={6} maxLength={12000} disabled={creating||!!project||!!uncertainId} value={raw} onChange={e=>{setRaw(e.target.value);setResult(null);setApproved(false);setError('');}}/></label>
   <Button type="button" onClick={receive} disabled={!raw.trim()||creating||!!project||!!uncertainId}>Vérifier et importer la réponse</Button>
  </>}
  {error&&<p role="alert" className="text-sm text-destructive">{error}</p>}
  {result&&<>
   <Badge variant="outline">Réponse importée · provenance non vérifiée</Badge>
   <ol className="grid gap-2">{result.scenes.map(s=><li key={s.role} className="rounded-lg border p-3 grid gap-1 min-w-0">
    <p className="text-xs text-muted-foreground">{s.start}–{s.start+s.duration} s</p><p className="font-medium break-words">{s.screen}</p><p className="text-sm break-words">Voix : {s.narration}</p><p className="text-xs break-words">Visuel : {s.visual}</p>
   </li>)}</ol>
   <p className="text-xs text-muted-foreground">Vérifie les affirmations, les visuels proposés et la durée de narration. Ce contrôle ne prouve ni la provenance ni la validité commerciale.</p>
   <Button type="button" disabled={approved} onClick={()=>setApproved(true)}>{approved?'Storyboard importé validé':'Valider le storyboard importé'}</Button>
   {approved&&<>
    <p className="text-sm">Crée un montage avec les titres du storyboard et deux pistes vides : visuels et voix off. Aucun média, rendu ou appel IA.</p>
    <Button type="button" variant="outline" onClick={downloadPlan}>Enregistrer le storyboard JSON (voix et visuels)</Button>
    <Button type="button" disabled={creating||!!project||!!uncertainId} onClick={create}>{creating?'Création…':'Créer le projet vidéo'}</Button>
    {project&&<div role="status" className="grid gap-2"><p>Projet enregistré · {project.document.name}. Les indications de voix et de visuels restent dans le JSON du storyboard.</p><a className="text-primary underline" href={studioHref(project.id)}>Ouvrir la timeline React</a></div>}
    {uncertainId&&<div role="alert" className="grid gap-2"><p>Vérifie le registre avant toute nouvelle demande. Aucun renvoi automatique.</p><a className="text-primary underline" href={studioHref(uncertainId)}>Rechercher le projet dans la timeline</a><a href="/react-preview/index.html#/studio" className="text-primary underline">Voir les projets Studio</a></div>}
   </>}
  </>}
 </section>;
}
