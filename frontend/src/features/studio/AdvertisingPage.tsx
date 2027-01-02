import {useState,type FormEvent} from 'react';
import AdvertisingAgentPanel from './AdvertisingAgentPanel';
import {useAdvertisingCampaign} from './use-advertising-campaign';
import {emptyAgent} from './advertising-campaign';
import {ArrowLeftIcon,ClapperboardIcon,SparklesIcon,CheckIcon} from 'lucide-react';
import {Card,CardHeader,CardTitle,CardDescription,CardContent} from '@/components/ui/card';
import {Button} from '@/components/ui/button';
import {Input} from '@/components/ui/input';
import {NativeSelect,NativeSelectOption} from '@/components/ui/native-select';
import {Textarea} from '@/components/ui/textarea';
import {Badge} from '@/components/ui/badge';
import {updateBrief,prepareStoryboard,reviewStoryboard,objectiveLabels,objectives,formats,languages,durations,limits,type Brief,type Objective,type AdFormat,type Language,type Duration,type Scene} from './advertising-brief';

const roles:Record<Scene['role'],string>={hook:'Accroche',benefit:'Bénéfice',detail:'Démonstration',cta:'Appel à l’action'};
const formatLabels:Record<AdFormat,string>={'9:16':'9:16 · Vertical','16:9':'16:9 · Horizontal','1:1':'1:1 · Carré'};
export default function AdvertisingPage(){
 const c=useAdvertisingCampaign(),{state,setState,agent,setAgent}=c;
 const [error,setError]=useState(''),[creating,setCreating]=useState(false),[backup,setBackup]=useState('');
 const {draft,proposal,reviewed}=state;
 function change<K extends keyof Brief>(key:K,value:Brief[K]){
  if(state.draft[key]===value)return;setState(s=>updateBrief(s,key,value));setAgent(emptyAgent());setError('');
 }
 function prepare(e:FormEvent<HTMLFormElement>){e.preventDefault();try{setState(prepareStoryboard(state));setAgent(emptyAgent());setError('');}catch(e){setError(e instanceof Error?e.message:'Brief invalide.');}}
 function review(){if(!proposal)return;try{setState(reviewStoryboard(state,proposal));setError('');}catch(e){setError(e instanceof Error?e.message:'Storyboard invalide.');}}
 return <main id="main" tabIndex={-1} className="grid min-w-0 content-start gap-5">
  <header className="grid gap-2"><a className="inline-flex w-fit items-center gap-1 text-sm text-primary underline" href="/react-preview/index.html#/studio"><ArrowLeftIcon className="size-4" aria-hidden="true"/> Studio vidéo</a>
   <div className="flex flex-wrap items-center justify-between gap-2"><div className="flex items-center gap-3"><ClapperboardIcon className="size-7 text-primary shrink-0" aria-hidden="true"/><h1 className="text-3xl font-semibold">Créer une publicité IA</h1></div><Badge variant="outline">Simulation locale</Badge></div>
   <p className="text-sm text-muted-foreground">Prépare le brief et vérifie le storyboard. Le Studio ne déclenche aucun appel fournisseur, média ni montage. La demande IA peut être préparée après la validation locale.</p>
  </header>
  <Card><CardHeader><CardTitle>Campagnes enregistrées</CardTitle><CardDescription>Enregistrement local dans la base Studio.</CardDescription></CardHeader><CardContent className="grid gap-3">
   <div className="flex flex-wrap gap-2 items-center">
    <NativeSelect aria-label="Campagnes enregistrées" value={c.rows.some(r=>r.id===state.id)?state.id:''} disabled={!c.ready||c.loading||c.saving||c.dirty||creating} onChange={e=>{if(e.target.value)void c.open(e.target.value);}}><NativeSelectOption value="">Nouveau brouillon</NativeSelectOption>{c.rows.map(r=><NativeSelectOption key={r.id} value={r.id}>{r.name||'Brouillon sans nom'}{r.approved?' · validé':''}</NativeSelectOption>)}</NativeSelect>
    <Button type="button" variant="outline" disabled={!c.ready||c.loading||c.saving||c.dirty||creating} onClick={()=>c.fresh()}>Nouvelle campagne</Button>
    <Button type="button" variant="outline" disabled={!c.ready||c.loading||c.saving||c.dirty||creating||!state.draft.product.trim()} onClick={()=>c.fresh(true)}>Dupliquer le brief</Button>
    <p role="status" className="text-sm">{c.loading?'Lecture…':c.error?'Sauvegarde non confirmée':c.saving||c.dirty?'Sauvegarde en cours…':c.rows.some(r=>r.id===state.id)?'Campagne enregistrée':'Nouveau brouillon'}</p>
   </div>
   {c.error&&<><p role="alert" className="text-destructive text-sm">{c.error}</p><Button type="button" variant="outline" onClick={()=>void c.reconcile()} disabled={c.loading||c.saving||creating}>Relire et reprendre la sauvegarde</Button></>}
   <details><summary className="cursor-pointer text-sm">Récupérer un storyboard JSON</summary><Textarea rows={5} maxLength={20000} value={backup} onChange={e=>setBackup(e.target.value)} placeholder="Colle le contenu du fichier storyboard sauvegardé."/><Button type="button" disabled={!backup.trim()||!c.ready||c.loading||c.saving||c.dirty||creating} onClick={()=>{try{c.recover(backup);setBackup('');setError('');}catch(e){setError(e instanceof Error?e.message:'Import impossible.');}}}>Importer comme nouvelle campagne</Button>{error&&<p role="alert" className="text-sm text-destructive">{error}</p>}</details>
  </CardContent></Card>
  {!c.ready||c.loading?<p>Chargement des campagnes…</p>:<div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] items-start">
   <Card><CardHeader><CardTitle>Brief publicitaire</CardTitle><CardDescription>Indique uniquement les informations et bénéfices que tu peux justifier.</CardDescription></CardHeader>
    <CardContent>{agent.approved&&<p className="text-sm mb-3">Brief validé protégé. Duplique-le pour préparer une variante.</p>}<form onSubmit={prepare}><fieldset disabled={creating||c.loading||agent.approved} className="grid gap-4 min-w-0">
     <label className="grid gap-1 text-sm font-medium">Produit ou service<Input required maxLength={limits.product} value={draft.product} placeholder="Ex. Offre de création de sites" onChange={e=>change('product',e.target.value)}/></label>
     <label className="grid gap-1 text-sm font-medium">Public cible<Input required maxLength={limits.audience} value={draft.audience} placeholder="Ex. Artisans et petites entreprises" onChange={e=>change('audience',e.target.value)}/></label>
     <label className="grid gap-1 text-sm font-medium">Objectif<NativeSelect value={draft.objective} onChange={e=>change('objective',e.target.value as Objective)}>{objectives.map(v=><NativeSelectOption key={v} value={v}>{objectiveLabels[v]}</NativeSelectOption>)}</NativeSelect></label>
     <label className="grid gap-1 text-sm font-medium">Bénéfice ou message principal<Textarea required rows={2} maxLength={limits.benefit} value={draft.benefit} placeholder="Ce que la publicité doit communiquer" onChange={e=>change('benefit',e.target.value)}/></label>
     <label className="grid gap-1 text-sm font-medium">Appel à l’action<Input required maxLength={limits.cta} value={draft.cta} placeholder="Ex. Demandez votre devis" onChange={e=>change('cta',e.target.value)}/></label>
     <div className="grid gap-3 sm:grid-cols-3">
      <label className="grid gap-1 text-sm font-medium">Format<NativeSelect value={draft.format} onChange={e=>change('format',e.target.value as AdFormat)}>{formats.map(v=><NativeSelectOption key={v} value={v}>{formatLabels[v]}</NativeSelectOption>)}</NativeSelect></label>
      <label className="grid gap-1 text-sm font-medium">Durée<NativeSelect value={String(draft.duration)} onChange={e=>change('duration',Number(e.target.value) as Duration)}>{durations.map(v=><NativeSelectOption key={v} value={String(v)}>{v} secondes</NativeSelectOption>)}</NativeSelect></label>
      <label className="grid gap-1 text-sm font-medium">Langue<NativeSelect value={draft.language} onChange={e=>change('language',e.target.value as Language)}>{languages.map(v=><NativeSelectOption key={v} value={v}>{v==='fr'?'Français':'Anglais'}</NativeSelectOption>)}</NativeSelect></label>
     </div>
     <label className="grid gap-1 text-sm font-medium">Marque (facultatif)<Input maxLength={limits.brand} value={draft.brand} onChange={e=>change('brand',e.target.value)}/></label>
     <label className="grid gap-1 text-sm font-medium">Consignes et références (facultatif)<Textarea rows={3} maxLength={limits.notes} value={draft.notes} onChange={e=>change('notes',e.target.value)}/></label>
     <p className="text-xs text-muted-foreground">Les textes saisis sont repris sans traduction. Les consignes sont conservées dans le brief, sans génération automatique dans cette simulation.</p>
     {error&&<p role="alert" className="text-sm text-destructive">{error}</p>}
     <Button type="submit" className="w-full sm:w-fit"><SparklesIcon className="size-4" aria-hidden="true"/>Préparer le storyboard</Button>
    </fieldset></form></CardContent>
   </Card>
   <Card><CardHeader><CardTitle>Storyboard</CardTitle><CardDescription>{proposal?proposal.brief.duration+' s · '+formatLabels[proposal.brief.format]+' · révision '+proposal.revision:'Aperçu textuel du découpage de la publicité.'}</CardDescription></CardHeader>
    <CardContent className="grid gap-4 min-w-0">
     {!proposal?<div className="grid place-items-center gap-2 rounded-lg border border-dashed p-8 text-center"><ClapperboardIcon className="size-8 text-muted-foreground" aria-hidden="true"/><p className="text-sm text-muted-foreground">Renseigne le brief puis prépare le storyboard.</p></div>:<>
      <div className="flex flex-wrap gap-2"><Badge variant="outline">{objectiveLabels[proposal.brief.objective]}</Badge>{proposal.brief.brand&&<Badge variant="outline">{proposal.brief.brand}</Badge>}</div>
      <p className="text-sm break-words"><span className="font-medium">Public : </span>{proposal.brief.audience}</p>
      <ol className="grid gap-3">{proposal.scenes.map(s=><li key={s.role} className="rounded-lg border p-3 grid gap-2 min-w-0">
       <div className="flex justify-between gap-2 flex-wrap"><h3 className="text-sm font-semibold">{roles[s.role]}</h3><span className="text-xs text-muted-foreground tabular-nums">{s.start}–{s.start+s.duration} s</span></div>
       <p className="font-medium break-words">{s.screen}</p><p className="text-sm break-words"><span className="text-muted-foreground">Voix : </span>{s.narration}</p><p className="text-xs text-muted-foreground break-words"><span className="font-medium">Visuel à préparer : </span>{s.visual}</p>
      </li>)}</ol>
      <Button type="button" onClick={review} disabled={reviewed||creating||c.loading} variant={reviewed?'outline':'default'}><CheckIcon className="size-4" aria-hidden="true"/>{reviewed?'Storyboard validé localement':'Valider le storyboard local'}</Button>
      <p role="status" className="text-xs text-muted-foreground">{reviewed?'Validation locale de cette révision. Aucun projet ni tâche n’a été créé.':'Proposition déterministe sans IA. La durée réelle de narration devra être vérifiée lors du rendu.'}</p>
     </>}
     {reviewed&&<AdvertisingAgentPanel key={state.id+':'+state.revision} state={state} agent={agent} setAgent={setAgent} saved={!c.dirty&&!c.saving&&!c.error&&!c.loading} onBusy={setCreating}/>}
     <p className="text-xs text-muted-foreground">Le brief, la demande et le storyboard sont sauvegardés automatiquement. Attends « Campagne enregistrée » avant de fermer. Toute modification du brief invalide la proposition.</p>
    </CardContent>
   </Card>
  </div>}
 </main>;
}

