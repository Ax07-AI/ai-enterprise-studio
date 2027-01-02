// Local qualification contract. Not an agent/provider request or a saved project.
export const objectives=['presentation','clients','offer','awareness'] as const;
export const formats=['9:16','16:9','1:1'] as const;
export const languages=['fr','en'] as const;
export const durations=[15,30] as const;
export type Objective=typeof objectives[number];
export type AdFormat=typeof formats[number];
export type Language=typeof languages[number];
export type Duration=typeof durations[number];
export const objectiveLabels:Record<Objective,string>={presentation:'Présenter un produit ou service',clients:'Attirer des clients',offer:'Promouvoir une offre',awareness:'Développer la notoriété'};
export const limits={product:80,audience:160,benefit:180,cta:80,brand:80,notes:800} as const;
type TextField=keyof typeof limits;
export type Brief=Record<TextField,string>&{objective:Objective;format:AdFormat;language:Language;duration:Duration};
export type Scene={role:'hook'|'benefit'|'detail'|'cta';start:number;duration:number;screen:string;narration:string;visual:string};
export type Proposal={schema:1;mode:'local-simulation';briefId:string;revision:number;brief:Brief;scenes:Scene[]};
export type BriefSession={id:string;revision:number;draft:Brief;proposal:Proposal|null;reviewed:boolean};

const required=new Set<TextField>(['product','audience','benefit','cta']);
const fields=Object.keys(limits) as TextField[];
export function normalizeBrief(value:unknown):Brief{
 if(!value||typeof value!=='object'||Array.isArray(value))throw Error('Brief invalide.');
 const v=value as Record<string,unknown>;
 const keys=[...fields,'objective','format','language','duration'];
 if(Object.keys(v).length!==keys.length||keys.some(k=>!Object.hasOwn(v,k)))throw Error('Champs du brief invalides.');
 const result={} as Record<TextField,string>;
 for(const key of fields){
  const raw=v[key];if(typeof raw!=='string'||raw.length>limits[key]||/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/.test(raw))throw Error('Texte invalide : '+key);
  const text=raw.trim().replace(/\s+/gu,' ');
  if(required.has(key)&&!text)throw Error('Renseigne le produit, le public, le bénéfice et l’appel à l’action.');
  result[key]=text;
 }
 if(!objectives.includes(v.objective as Objective)||!formats.includes(v.format as AdFormat)||!languages.includes(v.language as Language)||!durations.includes(v.duration as Duration))throw Error('Format, durée, langue ou objectif invalide.');
 return {...result,objective:v.objective as Objective,format:v.format as AdFormat,language:v.language as Language,duration:v.duration as Duration};
}
export function newBrief(id:string):BriefSession{
 if(!/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/.test(id))throw Error('Identifiant de brief invalide.');
 return {id,revision:1,draft:{product:'',audience:'',benefit:'',cta:'',brand:'',notes:'',objective:'presentation',format:'9:16',language:'fr',duration:15},proposal:null,reviewed:false};
}
export function updateBrief<K extends keyof Brief>(state:BriefSession,key:K,value:Brief[K]):BriefSession{
 if(state.draft[key]===value)return state;
 if(!Number.isSafeInteger(state.revision+1))throw Error('Révision invalide.');
 return {...state,revision:state.revision+1,draft:{...state.draft,[key]:value},proposal:null,reviewed:false};
}
const copy={
 fr:{hook:'Plan d’ouverture du produit ou service.',benefit:'Illustration du bénéfice fourni, à vérifier.',detail:'Démonstration ou mise en situation à fournir.',cta:'Plan de fin avec identité de marque et appel à l’action.',discover:'Découvrez',detailText:'Découvrez le produit en situation.'},
 en:{hook:'Opening shot of the product or service.',benefit:'Illustrate the supplied benefit; verify it.',detail:'Demonstration or use case to supply.',cta:'End card with brand and call to action.',discover:'Discover',detailText:'See the product in use.'},
};
export function localProposal(state:BriefSession):Proposal{
 const brief=normalizeBrief(state.draft),c=copy[brief.language];
 const plan:Omit<Scene,'start'>[]=[
  {role:'hook',duration:brief.duration===15?3:5,screen:brief.product,narration:c.discover+' '+brief.product+'.',visual:c.hook},
  {role:'benefit',duration:brief.duration===15?8:12,screen:brief.benefit,narration:brief.benefit,visual:c.benefit},
  ...(brief.duration===30?[{role:'detail' as const,duration:7,screen:brief.product,narration:c.detailText,visual:c.detail}]:[]),
  {role:'cta',duration:brief.duration===15?4:6,screen:brief.cta,narration:brief.cta,visual:c.cta},
 ];
 let start=0;
 const scenes=plan.map(scene=>{const result={...scene,start};start+=scene.duration;return result;});
 return {schema:1,mode:'local-simulation',briefId:state.id,revision:state.revision,brief,scenes};
}
export function prepareStoryboard(state:BriefSession):BriefSession{
 return {...state,proposal:localProposal(state),reviewed:false};
}
export function reviewStoryboard(state:BriefSession,proposal:Proposal):BriefSession{
 // Accept only the exact current local proposal; edits always invalidate it.
 if(!state.proposal||JSON.stringify(proposal)!==JSON.stringify(localProposal(state))||JSON.stringify(state.proposal)!==JSON.stringify(proposal))
  throw Error('Storyboard obsolète ou modifié. Prépare une nouvelle proposition.');
 return {...state,reviewed:true};
}
