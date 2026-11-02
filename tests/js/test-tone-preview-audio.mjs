// Node built-ins only. Graph tests use a fake context, not a DSP emulator.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import vm from 'node:vm';
const code = await readFile(new URL('../../static/tone-preview-audio.js', import.meta.url), 'utf8');
let latest;
class Buffer {
  constructor(channels, length, rate) {
    this.numberOfChannels = channels; this.length = length; this.sampleRate = rate;
    this.duration = length / rate; this.data = Array.from({ length: channels }, () => new Float32Array(length));
  }
  getChannelData(i) { return this.data[i]; }
  copyToChannel(data, i) { this.data[i].set(data); }
}
class Offline {
  constructor(channels, length, rate) {
    Object.assign(this, { channels, length, rate, nodes: [], destination: {} }); latest = this;
  }
  node(kind) {
    const node = { kind, connections: [], connect(other) { this.connections.push(other); }, start() {} };
    for (const key of ['gain', 'frequency', 'Q', 'threshold', 'knee', 'ratio', 'attack', 'release', 'delayTime']) node[key] = { value: 0 };
    this.nodes.push(node); return node;
  }
  createBuffer(...args) { return new Buffer(...args); }
  createBufferSource() { return this.node('source'); }
  createGain() { return this.node('gain'); }
  createBiquadFilter() { return this.node('filter'); }
  createDynamicsCompressor() { return this.node('compressor'); }
  createWaveShaper() { return this.node('shaper'); }
  createDelay() { return this.node('delay'); }
  createConvolver() { return this.node('convolver'); }
  async startRendering() {
    const result = new Buffer(this.channels, this.length, this.rate);
    for (const channel of result.data) channel.set(this.nodes.find(node => node.kind === 'source').buffer.data[0]);
    return result;
  }
}
const sandbox = { OfflineAudioContext: Offline };
vm.runInNewContext(code, sandbox);
const engine = sandbox.TonePreviewAudio;
const intent = { gain: 65, bass: 40, mids: 65, treble: 70, presence: 80, compression: 10, gate: 12, delay_mix: 20, delay_ms: 240, reverb_mix: 5, character: 'high_gain' };
const demo = engine.makeDemoSamples();
assert.equal(demo.length, 441000);
assert.ok(demo.every(Number.isFinite));
assert.deepEqual(demo, engine.makeDemoSamples(), 'repeatable original signal');
assert.ok(Math.max(...demo.subarray(0, 10000).map(Math.abs)) > 0.02);
assert.equal(demo[0], 0); assert.equal(demo.at(-1), 0);
for (const key of ['gain', 'gate', 'delay_mix', 'delay_ms']) {
  assert.throws(() => engine.normalizeIntent({ ...intent, [key]: NaN }));
  assert.throws(() => engine.normalizeIntent({ ...intent, [key]: Infinity }));
  assert.throws(() => engine.normalizeIntent({ ...intent, [key]: -1 }));
}
assert.throws(() => engine.normalizeIntent({ ...intent, delay_mix: 51 }));
await assert.rejects(engine.render(intent, 'invalid'));
let statuses = [];
const result = await engine.render(intent, 'headphones_line', null, state => statuses.push(state));
assert.equal(result.duration, 10); assert.equal(result.numberOfChannels, 2);
assert.deepEqual(statuses, ['preparing', 'rendering', 'ready']);
assert.ok(latest.nodes.some(node => node.kind === 'convolver'));
const shaper = latest.nodes.find(node => node.kind === 'shaper');
assert.equal(shaper.oversample, '4x');
for (let i = 0; i < shaper.curve.length; i++) {
  assert.ok(Number.isFinite(shaper.curve[i]) && Math.abs(shaper.curve[i]) <= 1);
  if (i) assert.ok(shaper.curve[i] >= shaper.curve[i - 1]);
}
assert.ok(latest.nodes.some(node => node.type === 'lowpass' && node.frequency.value === 5100));
await engine.render(intent, 'amp_return');
assert.ok(latest.nodes.some(node => node.kind === 'shaper'));
assert.ok(!latest.nodes.some(node => node.frequency.value === 5100));
await engine.render(intent, 'amp_input');
assert.ok(!latest.nodes.some(node => node.kind === 'shaper'));
assert.ok(!latest.nodes.some(node => node.type === 'lowshelf'));
await engine.render({ ...intent, character: 'clean', gain: 0 }, 'headphones_line');
const cleanDriveA = latest.nodes.find(node => node.connections.some(next => next.kind === 'shaper')).gain.value;
await engine.render({ ...intent, character: 'clean', gain: 100 }, 'headphones_line');
const cleanDriveB = latest.nodes.find(node => node.connections.some(next => next.kind === 'shaper')).gain.value;
assert.equal(cleanDriveA, cleanDriveB, 'clean uses fixed low drive');
const source = new Buffer(1, 22050, 22050); source.data[0].fill(4);
const limited = await engine.render({ ...intent, gate: 0 }, 'amp_input', source);
assert.ok(limited.data[0].every(value => Number.isFinite(value) && Math.abs(value) <= 0.9));
assert.equal(limited.data[0][44100], 0, 'short DI is zero padded');
source.data[0][100] = NaN;
await assert.rejects(engine.render(intent, 'headphones_line', source), /invalid samples/);
await assert.rejects(engine.render(intent, 'headphones_line', { ...source, duration: 121 }), /120 seconds/);
const dryResult = await engine.renderDry();
assert.equal(dryResult.duration, 10);
assert.deepEqual(latest.nodes.map(node => node.kind), ['source', 'gain']);
assert.equal(latest.nodes[1].gain.value, 0.32);
assert.equal(dryResult.data[0][0], 0); assert.equal(dryResult.data[0].at(-1), 0);
console.log('PASS: deterministic source, bounds, ten-second buffers, route/clean behavior, graph and finite-output contracts');
