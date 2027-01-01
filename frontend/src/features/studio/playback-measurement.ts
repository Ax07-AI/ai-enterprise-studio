/** Mesures locales et bornées : appels canvas, pas présentation physique. */
const LIMIT=20000;
export function latency(values:number[]){
 if(!values.length)return null;
 const sorted=[...values].sort((a,b)=>a-b),n=sorted.length;
 const round=(v:number)=>Math.round(v*1000)/1000;
 return {samples:n,median_ms:round((sorted[Math.floor((n-1)/2)]+sorted[Math.floor(n/2)])/2),p95_ms:round(sorted[Math.ceil(.95*n)-1]),max_ms:round(sorted[n-1])};
}
type NativeSample={decodeUs:number;ipcUs:number;serverUs:number;prefetch?:'miss'|'ready'|'pending'|'bypass'};
type FrameSample={position:number;httpMs:number;paintMs:number;audioPosition?:number;native?:NativeSample;client?:{headersMs:number;bodyMs:number}};
type Span={start:number;end:number};
type LayerTrack={hidden:boolean;type:string;clips:readonly {start:number;duration:number}[]};
export function visualSpans(tracks:readonly LayerTrack[]):Span[]{
 return tracks.filter(t=>!t.hidden&&['video','image','overlay'].includes(t.type))
  .flatMap(t=>t.clips.map(c=>({start:c.start,end:c.start+c.duration})));
}
class TimingBucket{
 private http:number[]=[];
 private paint:number[]=[];
 private total:number[]=[];
 private decode:number[]=[];
 private ipc:number[]=[];
 private server:number[]=[];
 private serverOther:number[]=[];
 private httpOther:number[]=[];
 private headers:number[]=[];
 private body:number[]=[];
 private headersOther:number[]=[];
 private prefetch={miss:0,ready:0,pending:0,bypass:0};
 record(s:FrameSample){
  this.http.push(s.httpMs);this.paint.push(s.paintMs);this.total.push(s.httpMs+s.paintMs);
  const client=s.client;
  const measured=!!client&&[client.headersMs,client.bodyMs].every(v=>Number.isFinite(v)&&v>=0);
  if(measured){this.headers.push(client.headersMs);this.body.push(client.bodyMs);}
  const t=s.native;
  if(!t||![t.decodeUs,t.ipcUs,t.serverUs].every(v=>Number.isSafeInteger(v)&&v>=0&&v<=30000000)||t.prefetch!==undefined&&!['miss','ready','pending','bypass'].includes(t.prefetch)||t.prefetch!=='ready'&&t.prefetch!=='pending'&&t.decodeUs+t.ipcUs>t.serverUs)return;
  this.decode.push(t.decodeUs/1000);this.ipc.push(t.ipcUs/1000);this.server.push(t.serverUs/1000);
  if(t.prefetch)this.prefetch[t.prefetch]++;
  if(t.prefetch!=='ready'&&t.prefetch!=='pending')this.serverOther.push((t.serverUs-t.decodeUs-t.ipcUs)/1000);
  // Reste de la requête mesurée côté client, pas un temps réseau isolé.
  // Garder le signe : les horloges/arrondis indépendants peuvent diverger.
  this.httpOther.push(s.httpMs-t.serverUs/1000);
  if(measured)this.headersOther.push(client.headersMs-t.serverUs/1000);
 }
 report(){
  return {http:latency(this.http),canvas:latency(this.paint),request_plus_canvas:latency(this.total),
   client:{timed_frames:this.headers.length,fetch_to_headers:latency(this.headers),body_read_and_copy:latency(this.body),headers_minus_server:latency(this.headersOther)},
   native:{timed_frames:this.decode.length,missing_frames:this.http.length-this.decode.length,
    mlt_decode:latency(this.decode),ipc:latency(this.ipc),server_inclusive:latency(this.server),prefetch:{...this.prefetch},
    server_minus_decode_ipc:latency(this.serverOther),http_minus_server:latency(this.httpOther)}};
 }
}
export class FrameTimingMeasurement{
 private count=0;
 private all=new TimingBucket();
 private groups=new Map<number,TimingBucket>();
 private readonly spans?:readonly Span[];
 private readonly step:number;
 constructor(spans?:readonly Span[],step=1){this.spans=spans;this.step=step;}
 record(s:FrameSample){
  if(this.count>=LIMIT)return;
  this.count++;this.all.record(s);
  if(this.spans){
   const ticks=s.position*this.step;
   const layers=this.spans.reduce((n,c)=>n+Number(c.start<=ticks&&ticks<c.end),0);
   let group=this.groups.get(layers);
   if(!group){group=new TimingBucket();this.groups.set(layers,group);}
   group.record(s);
  }
 }
 report(){
  return {...this.all.report(),by_visual_layers:[...this.groups.entries()].sort((a,b)=>a[0]-b[0])
   .map(([active_visual_clips,bucket])=>({active_visual_clips,...bucket.report()}))};
 }
}
export class PlaybackMeasurement{
 private readonly started:number;
 private readonly origin:number;
 private last:number;
 private count=0;
 private skipped=0;
 private timings:FrameTimingMeasurement;
 private lagMin:number|null=null;
 private lagMax:number|null=null;
 constructor(origin:number,alreadyPainted:boolean,now:number,spans?:readonly Span[],step=1){
  this.started=now;this.origin=origin;this.last=origin-(alreadyPainted?0:1);
  this.timings=new FrameTimingMeasurement(spans,step);
 }
 record(s:FrameSample){
  if(s.position<=this.last)return;
  this.skipped+=s.position-this.last-1;this.last=s.position;this.count++;
  this.timings.record(s);
  if(s.audioPosition!==undefined){
   const lag=s.audioPosition-s.position;
   this.lagMin=this.lagMin===null?lag:Math.min(this.lagMin,lag);
   this.lagMax=this.lagMax===null?lag:Math.max(this.lagMax,lag);
  }
 }
 finish(now:number,reason:'end'|'pause'|'error'){
  const elapsed=Math.max(1,now-this.started);
  return {reason,origin_frame:this.origin,last_frame:Math.max(this.origin,this.last),elapsed_ms:Math.round(elapsed),
   newly_drawn_frames:this.count,skipped_frames:this.skipped,canvas_updates_per_second:Math.round(this.count*10000/elapsed)/10,
   ...this.timings.report(),audio_render_lag_min_frames:this.lagMin,audio_render_lag_max_frames:this.lagMax};
 }
}
export type PlaybackReport=ReturnType<PlaybackMeasurement['finish']>;
export class ScrubMeasurement{
 private pending:{position:number;at:number}|null=null;
 private values:number[]=[];
 release(position:number,painted:number|null,now:number){
  this.pending=null;
  if(position===painted)this.add(0);
  else this.pending={position,at:now};
 }
 painted(position:number,now:number){
  if(this.pending?.position!==position)return false;
  this.add(Math.max(0,now-this.pending.at));this.pending=null;return true;
 }
 cancel(){this.pending=null;}
 private add(value:number){if(this.values.length<200)this.values.push(value);}
 report(){return latency(this.values);}
 reset(){this.pending=null;this.values=[];}
}
