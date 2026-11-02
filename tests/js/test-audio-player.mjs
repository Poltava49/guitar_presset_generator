import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';
import test from 'node:test';

const candidates = [new URL('../../static/audio-preview.js', import.meta.url), new URL('../audio-preview.js', import.meta.url)];
const script = readFileSync(candidates.find((url) => existsSync(fileURLToPath(url))), 'utf8');
const deferred = () => { let resolve; let reject; const promise = new Promise((yes, no) => { resolve = yes; reject = no; }); return { promise, resolve, reject }; };
const flush = async () => { await Promise.resolve(); await Promise.resolve(); };
const plan = () => ({intent:{name:'Rhythm',gain:65},output:'headphones_line'});
function wav({channels=1,rate=8000,bits=16,code=1,seconds=1} = {}) {
  const align = channels * bits / 8;
  const bytes = new ArrayBuffer(44 + rate * align * seconds);
  const data = new DataView(bytes);
  const tag = (offset, value) => [...value].forEach((letter, index) => data.setUint8(offset + index, letter.charCodeAt(0)));
  tag(0,'RIFF'); data.setUint32(4,bytes.byteLength-8,true); tag(8,'WAVE'); tag(12,'fmt '); data.setUint32(16,16,true);
  data.setUint16(20,code,true); data.setUint16(22,channels,true); data.setUint32(24,rate,true);
  data.setUint32(28,rate*align,true); data.setUint16(32,align,true); data.setUint16(34,bits,true);
  tag(36,'data'); data.setUint32(40,bytes.byteLength-44,true); return bytes;
}
function setup({render,decode,resume,start} = {}) {
  const sandbox = {ArrayBuffer,DataView,Uint8Array}; vm.createContext(sandbox); vm.runInContext(script,sandbox);
  const sources=[]; const renders=[]; const states=[]; const jobs=new Map(); let created=0; let decoded=0; let nextTimer=0;
  const gain={gain:{value:0},connect(){}};
  const context={currentTime:0,destination:{},createGain:()=>gain,resume:resume || (async()=>{}),closed:0,close:async()=>{context.closed++;},
    decodeAudioData:async(bytes)=>{decoded++; return decode ? decode(bytes) : {duration:1,numberOfChannels:1};},
    createBufferSource(){const source={starts:[],stops:0,disconnects:0,connect(){},disconnect(){this.disconnects++;},start(...args){this.starts.push(args);if(start)start();},stop(){this.stops++;}};sources.push(source);return source;}};
  const engine={render(...args){renders.push(args);return render ? render(...args) : Promise.resolve({duration:10});},renderDry:async()=>({duration:10})};
  const player=new sandbox.TonePreviewPlayer({engine,createContext:()=>{created++;return context;},onState:(s)=>states.push(s),timers:{setInterval:(fn)=>{jobs.set(++nextTimer,fn);return nextTimer;},clearInterval:(id)=>jobs.delete(id)}});
  return {player,context,gain,sources,renders,states,jobs,files:sandbox.TonePreviewFiles,get created(){return created;},get decoded(){return decoded;}};
}

test('setting a plan never creates an audio context or starts sound; playback uses a copied plan',async()=>{
  const h=setup();const input=plan();h.player.setPlan(input);input.intent.gain=0;input.output='amp_input';
  assert.equal(h.created,0);assert.equal(h.sources.length,0);
  assert.equal(await h.player.play(),true);assert.equal(h.renders[0][0].gain,65);assert.equal(h.renders[0][1],'headphones_line');
  assert.deepEqual(h.sources[0].starts,[[0,0,10]]);
});
test('stop during context resume cancels rendering and playback',async()=>{
  const pending=deferred();const h=setup({resume:()=>pending.promise});h.player.setPlan(plan());const playing=h.player.play();
  h.player.stop();pending.resolve();assert.equal(await playing,false);assert.equal(h.renders.length,0);assert.equal(h.sources.length,0);
});
test('stop during rendering prevents late playback',async()=>{
  const pending=deferred();const h=setup({render:()=>pending.promise});h.player.setPlan(plan());const playing=h.player.play();await flush();
  assert.equal(h.renders.length,1);h.player.stop();pending.resolve({duration:10});assert.equal(await playing,false);assert.equal(h.sources.length,0);assert.equal(h.player.status,'idle');
});
test('new preset invalidates rendering and cached audio',async()=>{
  const pending=deferred();const h=setup({render:()=>pending.promise});h.player.setPlan(plan());const old=h.player.play();await flush();
  h.player.setPlan({...plan(),output:'amp_return'});pending.resolve({duration:10});assert.equal(await old,false);assert.equal(h.sources.length,0);
  assert.equal(await h.player.play(),true);assert.equal(h.renders.length,2);assert.equal(h.renders[1][1],'amp_return');
});
test('concurrent play calls share a render but only latest call starts a source',async()=>{
  const pending=deferred();const h=setup({render:()=>pending.promise});h.player.setPlan(plan());const first=h.player.play();await flush();const second=h.player.play();await flush();
  pending.resolve({duration:10});assert.deepEqual(await Promise.all([first,second]),[false,true]);assert.equal(h.renders.length,1);assert.equal(h.sources.length,1);
  h.player.stop();assert.equal(h.sources[0].stops,1);assert.equal(h.sources[0].disconnects,1);assert.equal(h.jobs.size,0);
});
test('ended playback clears progress timer; repeat playback uses a fresh source',async()=>{
  const h=setup();h.player.setPlan(plan());await h.player.play();h.context.currentTime=3;[...h.jobs.values()][0]();assert.equal(h.player.elapsed,3);
  h.sources[0].onended();assert.equal(h.jobs.size,0);assert.equal(h.player.status,'ended');assert.equal(h.player.elapsed,10);
  await h.player.play();assert.equal(h.sources.length,2);assert.equal(h.renders.length,1);
});
test('oversized file is rejected before reading or decoding',async()=>{
  const h=setup();let read=false;assert.equal(await h.player.loadFile({size:h.files.maxBytes+1,arrayBuffer:async()=>{read=true;return wav();}}),false);
  assert.equal(read,false);assert.equal(h.created,0);assert.equal(h.decoded,0);assert.equal(h.player.status,'error');
});
test('reset source invalidates a pending file read before decoding',async()=>{
  const pending=deferred();const h=setup();const loading=h.player.loadFile({size:16044,arrayBuffer:()=>pending.promise});h.player.resetSource();pending.resolve(wav());
  assert.equal(await loading,false);assert.equal(h.decoded,0);assert.equal(h.player.input,null);assert.equal(h.player.status,'idle');
});
test('a later file wins when an earlier decode completes late; upload never starts sound',async()=>{
  const pending=deferred();let calls=0;const second={duration:2,numberOfChannels:2};const h=setup({decode:()=>++calls===1?pending.promise:second});
  const first=h.player.loadFile({size:16044,arrayBuffer:async()=>wav()});await flush();
  assert.equal(await h.player.loadFile({size:16044,arrayBuffer:async()=>wav()}),true);pending.resolve({duration:1,numberOfChannels:1});
  assert.equal(await first,false);assert.equal(h.player.input,second);assert.equal(h.sources.length,0);
});
test('WAV parser accepts bounded PCM/float and rejects malformed or costly input',()=>{
  const h=setup();assert.equal(h.files.validateWav(wav()).duration,1);assert.equal(h.files.validateWav(wav({code:3,bits:32,channels:2,rate:96000})).channels,2);
  for(const bytes of [wav({code:6}),wav({channels:3}),wav({rate:7999}),wav({rate:96001}),wav({seconds:61})]) assert.throws(()=>h.files.validateWav(bytes));
  const truncated=wav();new DataView(truncated).setUint32(40,truncated.byteLength,true);assert.throws(()=>h.files.validateWav(truncated));
  const invalidAlign=wav();new DataView(invalidAlign).setUint16(32,1,true);assert.throws(()=>h.files.validateWav(invalidAlign));
});
test('decoder failure and invalid decoded duration leave recoverable error state',async()=>{
  for(const decode of [async()=>{throw Error('bad decode');},async()=>({duration:61,numberOfChannels:1})]){
    const h=setup({decode});assert.equal(await h.player.loadFile({size:16044,arrayBuffer:async()=>wav()}),false);assert.equal(h.player.status,'error');assert.equal(h.player.input,null);
    h.player.resetSource();assert.equal(h.player.status,'idle');
  }
});
test('playback rejects non-ten-second buffers and recovers on next play',async()=>{
  let count=0;const h=setup({render:async()=>({duration:++count===1?9:10})});h.player.setPlan(plan());assert.equal(await h.player.play(),false);assert.equal(h.sources.length,0);assert.equal(await h.player.play(),true);
});
test('volume starts conservatively and clamps finite updates without starting audio',async()=>{
  const h=setup();assert.equal(h.player.volume,0.3);h.player.setVolume(NaN);assert.equal(h.player.volume,0.3);h.player.setVolume(-10);assert.equal(h.player.volume,0);
  h.player.setVolume(10);assert.equal(h.player.volume,1);assert.equal(h.created,0);h.player.setPlan(plan());await h.player.play();assert.equal(h.gain.gain.value,1);h.player.setVolume(0.2);assert.equal(h.gain.gain.value,0.2);
});
test('RIFF declared size must match the actual file',()=>{
  const h=setup();for(const offset of [-1,1]){const bytes=wav();new DataView(bytes).setUint32(4,bytes.byteLength-8+offset,true);assert.throws(()=>h.files.validateWav(bytes));}
});
test('duplicate format or audio chunks are rejected even with valid overall RIFF length',()=>{
  const h=setup();
  for(const [begin,end] of [[12,36],[36,16044]]){
    const original=wav();const chunk=new Uint8Array(original.slice(begin,end));const appended=new Uint8Array(original.byteLength+chunk.length);
    appended.set(new Uint8Array(original));appended.set(chunk,original.byteLength);new DataView(appended.buffer).setUint32(4,appended.byteLength-8,true);
    assert.throws(()=>h.files.validateWav(appended.buffer));
  }
});
test('failed source start disconnects and clears it before allowing recovery',async()=>{
  let attempts=0;const h=setup({start:()=>{if(++attempts===1)throw Error('device unavailable');}});h.player.setPlan(plan());
  assert.equal(await h.player.play(),false);assert.equal(h.player.source,null);assert.equal(h.sources[0].stops,1);assert.equal(h.sources[0].disconnects,1);assert.equal(h.jobs.size,0);assert.equal(h.player.status,'error');
  assert.equal(await h.player.play(),true);assert.equal(h.sources.length,2);
});
test('dispose cancels active work, closes context once, and subsequent play obtains a fresh context',async()=>{
  const h=setup();h.player.setPlan(plan());await h.player.play();h.player.dispose();
  assert.equal(h.context.closed,1);assert.equal(h.sources[0].stops,1);assert.equal(h.jobs.size,0);
  assert.equal(h.player.context,null);assert.equal(h.player.outputGain,null);
  h.player.dispose();assert.equal(h.context.closed,1);
  assert.equal(await h.player.play(),true);assert.equal(h.created,2);
});
test('stop preserves context for bfcache-style resume without recreating audio resources',async()=>{
  const h=setup();h.player.setPlan(plan());await h.player.play();h.player.stop();assert.equal(h.context.closed,0);
  assert.equal(await h.player.play(),true);assert.equal(h.created,1);assert.equal(h.sources.length,2);
});
