import test from 'node:test';
import assert from 'node:assert/strict';
import {latency,PlaybackMeasurement,ScrubMeasurement,FrameTimingMeasurement,visualSpans} from '../src/features/studio/playback-measurement.ts';
test('latences médiane paire, P95 nearest rank, absence de données',()=>{
 assert.equal(latency([]),null);
 assert.deepEqual(latency([4,1,3,2]),{samples:4,median_ms:2.5,p95_ms:4,max_ms:4});
 assert.equal(latency(Array.from({length:100},(_,i)=>i+1)).p95_ms,95);
});
test('image initiale déjà peinte non comptée comme saut, lag signé',()=>{
 const m=new PlaybackMeasurement(0,true,100);
 m.record({position:1,httpMs:12,paintMs:2,audioPosition:2});
 m.record({position:3,httpMs:20,paintMs:3,audioPosition:2});
 const report=m.finish(200,'end');
 assert.equal(report.newly_drawn_frames,2);assert.equal(report.skipped_frames,1);
 assert.equal(report.canvas_updates_per_second,20);
 assert.equal(report.request_plus_canvas.median_ms,18.5);
 assert.equal(report.audio_render_lag_min_frames,-1);assert.equal(report.audio_render_lag_max_frames,1);
});
test('première image non peinte et lecture sans audio',()=>{
 const m=new PlaybackMeasurement(0,false,0);
 m.record({position:2,httpMs:5,paintMs:1});
 assert.equal(m.finish(100,'pause').skipped_frames,2);
 assert.equal(m.finish(100,'pause').audio_render_lag_max_frames,null);
});
test('scrub : seule la cible finale stabilisée compte, annulation et reset',()=>{
 const m=new ScrubMeasurement();
 m.release(30,10,100);
 assert.equal(m.painted(20,105),false);assert.equal(m.report(),null);
 assert.equal(m.painted(30,120),true);
 m.release(30,30,125);assert.equal(m.report().median_ms,10);
 m.release(40,30,130);m.cancel();assert.equal(m.painted(40,140),false);
 m.reset();assert.equal(m.report(),null);
});

test('native : agrégation des durées imbriquées par image, absence et résidu signé',()=>{
 const m=new PlaybackMeasurement(0,false,0);
 m.record({position:0,httpMs:12,paintMs:1,native:{decodeUs:4000,ipcUs:2000,serverUs:9000}});
 m.record({position:1,httpMs:9,paintMs:2,native:{decodeUs:6000,ipcUs:1000,serverUs:10000}});
 m.record({position:2,httpMs:13,paintMs:1});
 m.record({position:3,httpMs:13,paintMs:1,native:{decodeUs:9000,ipcUs:4000,serverUs:10000}});
 m.record({position:3,httpMs:500,paintMs:1,native:{decodeUs:1,ipcUs:1,serverUs:2}});
 const r=m.finish(100,'end');
 assert.equal(r.http.samples,4);
 assert.equal(r.native.timed_frames,2);
 assert.equal(r.native.missing_frames,2);
 assert.equal(r.native.mlt_decode.median_ms,5);
 assert.equal(r.native.ipc.median_ms,1.5);
 assert.equal(r.native.server_inclusive.median_ms,9.5);
 assert.equal(r.native.server_minus_decode_ipc.median_ms,3);
 assert.equal(r.native.http_minus_server.median_ms,1);
 assert.equal(r.native.http_minus_server.max_ms,3);
});
test('groupement : clips visuels actifs [début, fin), pistes cachées/audio ignorées',()=>{
 const spans=visualSpans([
  {type:'video',hidden:false,clips:[{start:10,duration:20}]},
  {type:'overlay',hidden:false,clips:[{start:20,duration:10}]},
  {type:'audio',hidden:false,clips:[{start:0,duration:100}]},
  {type:'image',hidden:true,clips:[{start:0,duration:100}]}
 ]);
 const m=new FrameTimingMeasurement(spans,10);
 for(const position of [0,1,2,3,2]){
  m.record({position,httpMs:position+10,paintMs:2,native:{decodeUs:1000,ipcUs:1000,serverUs:4000}});
 }
 const r=m.report();
 assert.deepEqual(r.by_visual_layers.map(x=>[x.active_visual_clips,x.http.samples]),[[0,2],[1,1],[2,2]]);
 assert.equal(r.by_visual_layers[2].native.mlt_decode.samples,2);
 assert.equal(r.http.samples,5);
});
test('mesures bornées globalement même avec plusieurs couches',()=>{
 const m=new FrameTimingMeasurement([{start:0,end:1}],1);
 for(let i=0;i<20005;i++)m.record({position:i%2,httpMs:1,paintMs:1});
 const r=m.report();
 assert.equal(r.http.samples,20000);
 assert.equal(r.native.mlt_decode,null);
 assert.equal(r.by_visual_layers.reduce((n,x)=>n+x.http.samples,0),20000);
});

test('chronométrage client : en-têtes, lecture RGB, écart signé et couverture',()=>{
 const m=new FrameTimingMeasurement();
 m.record({position:0,httpMs:12,paintMs:1,native:{decodeUs:4000,ipcUs:1000,serverUs:8000},client:{headersMs:9,bodyMs:2}});
 m.record({position:1,httpMs:10,paintMs:1,native:{decodeUs:2000,ipcUs:1000,serverUs:6000},client:{headersMs:5,bodyMs:4}});
 m.record({position:2,httpMs:15,paintMs:1,client:{headersMs:10,bodyMs:3}});
 m.record({position:3,httpMs:8,paintMs:1});
 const r=m.report();
 assert.equal(r.client.timed_frames,3);
 assert.equal(r.client.fetch_to_headers.median_ms,9);
 assert.equal(r.client.body_read_and_copy.median_ms,3);
 assert.equal(r.client.headers_minus_server.samples,2);
 assert.equal(r.client.headers_minus_server.median_ms,0);
});

test('RGB 3 : décodage anticipé hors intervalle HTTP, pas de soustraction invalide',()=>{
 const m=new FrameTimingMeasurement();
 m.record({position:0,httpMs:12,paintMs:1,native:{decodeUs:12000,ipcUs:1000,serverUs:4000,prefetch:'ready'},client:{headersMs:11,bodyMs:1}});
 m.record({position:1,httpMs:15,paintMs:1,native:{decodeUs:10000,ipcUs:1000,serverUs:7000,prefetch:'pending'}});
 m.record({position:2,httpMs:20,paintMs:1,native:{decodeUs:10000,ipcUs:1000,serverUs:15000,prefetch:'miss'}});
 const r=m.report();
 assert.deepEqual(r.native.prefetch,{ready:1,pending:1,miss:1,bypass:0});
 assert.equal(r.native.timed_frames,3);
 assert.equal(r.native.server_minus_decode_ipc.samples,1);
 assert.equal(r.native.server_minus_decode_ipc.median_ms,4);
 assert.equal(r.native.http_minus_server.samples,3);
});

test('RGB 4 : bypass distinct et temps de décodage inclus dans la requête',()=>{
 const m=new FrameTimingMeasurement();
 m.record({position:0,httpMs:50,paintMs:1,native:{decodeUs:31000,ipcUs:1000,serverUs:37000,prefetch:'bypass'}});
 m.record({position:1,httpMs:50,paintMs:1,native:{decodeUs:31000,ipcUs:1000,serverUs:10000,prefetch:'bypass'}});
 const r=m.report();
 assert.deepEqual(r.native.prefetch,{miss:0,ready:0,pending:0,bypass:1});
 assert.equal(r.native.timed_frames,1);
 assert.equal(r.native.server_minus_decode_ipc.median_ms,5);
});
