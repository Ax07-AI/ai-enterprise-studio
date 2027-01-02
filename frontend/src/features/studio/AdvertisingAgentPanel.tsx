import {useState} from 'react';
import {Button} from '@/components/ui/button';
import {Textarea} from '@/components/ui/textarea';
import {Input} from '@/components/ui/input';
import {Badge} from '@/components/ui/badge';
import {requestStoryboard,importStoryboard,type StoryboardRequest,type ImportedStoryboard} from './advertising-agent';
import type {BriefSession} from './advertising-brief';

export default function AdvertisingAgentPanel({state}:{state:BriefSession}){
 const [request,setRequest]=useState<StoryboardRequest|null>(null);
 const [raw,setRaw]=useState(''),[result,setResult]=useState<ImportedStoryboard|null>(null),[approved,setApproved]=useState(false),[error,setError]=useState('');
 function prepare(){
  try{setRequest(requestStoryboard(state,crypto.randomUUID()));setRaw('');setResult(null);setApproved(false);setError('');}
  catch(e){setError(e instanceof Error?e.message:'Demande invalide.');}
 }
 function receive(){
  if(!request)return;
  setApproved(false);setResult(null);
  try{setResult(importStoryboard(state,request,raw));setError('');}
  catch(e){setError(e instanceof Error?e.message:'Réponse invalide.');}
 }
 return <section className="grid gap-3 border-t pt-4 min-w-0">
  <h3 className="font-semibold">Storyboard par l’agent Vidéo</h3>
  <p className="text-sm text-muted-foreground">Prépare une tâche texte à copier dans le mode individuel de Command HQ. Garde cette page ouverte. Aucun appel IA ne part du Studio.</p>
  <Button type="button" variant="outline" onClick={prepare}>{request?'Préparer une nouvelle demande':'Préparer la demande IA'}</Button>
  {request&&<>
   <label className="grid gap-1 text-sm">Titre de la tâche<Input readOnly value={request.title} onFocus={e=>e.target.select()}/></label>
   <label className="grid gap-1 text-sm">Consigne à copier<Textarea readOnly rows={7} value={request.prompt} onFocus={e=>e.target.select()}/></label>
   <p className="text-xs text-muted-foreground">Dans le mode individuel, choisis l’agent Vidéo et copie le titre et la consigne. Vérifie le fournisseur, le coût estimé et le plafond avant toute exécution. Ne lance pas une tâche de rendu. Colle ici uniquement le JSON de la réponse.</p>
   <label className="grid gap-1 text-sm">Réponse JSON<Textarea rows={6} maxLength={12000} value={raw} onChange={e=>{setRaw(e.target.value);setResult(null);setApproved(false);setError('');}}/></label>
   <Button type="button" onClick={receive} disabled={!raw.trim()}>Vérifier et importer la réponse</Button>
  </>}
  {error&&<p role="alert" className="text-sm text-destructive">{error}</p>}
  {result&&<>
   <Badge variant="outline">Réponse importée · provenance non vérifiée</Badge>
   <ol className="grid gap-2">{result.scenes.map(s=><li key={s.role} className="rounded-lg border p-3 grid gap-1 min-w-0">
    <p className="text-xs text-muted-foreground">{s.start}–{s.start+s.duration} s</p><p className="font-medium break-words">{s.screen}</p><p className="text-sm break-words">Voix : {s.narration}</p><p className="text-xs break-words">Visuel : {s.visual}</p>
   </li>)}</ol>
   <p className="text-xs text-muted-foreground">Vérifie les affirmations, les visuels proposés et la durée de narration. Ce contrôle ne prouve ni la provenance ni la validité commerciale.</p>
   <Button type="button" disabled={approved} onClick={()=>setApproved(true)}>{approved?'Storyboard importé validé':'Valider le storyboard importé'}</Button>
   {approved&&<p role="status" className="text-sm">Validation locale. Aucun montage ni média créé.</p>}
  </>}
 </section>;
}
