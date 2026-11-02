/* Generic local audition DSP. This is not a Valeton firmware emulator. */
(function (root) {
  "use strict";
  const SAMPLE_RATE = 44100;
  const DURATION = 10;
  const LENGTH = SAMPLE_RATE * DURATION;
  const OUTPUTS = new Set(["headphones_line", "amp_input", "amp_return"]);

  function normalizeIntent(intent) {
    if (!intent || typeof intent !== "object") throw new Error("Missing tone intent");
    const result = {};
    for (const key of ["gain", "bass", "mids", "treble", "presence", "compression", "gate", "delay_mix", "reverb_mix", "delay_ms"]) {
      const value = intent[key];
      const maximum = key.endsWith("_mix") ? 50 : key === "delay_ms" ? 1000 : 100;
      const minimum = key === "delay_ms" ? 20 : 0;
      if (typeof value !== "number" || !Number.isFinite(value) || value < minimum || value > maximum) {
        throw new Error("Invalid tone parameter: " + key);
      }
      result[key] = value;
    }
    if (!["clean", "crunch", "high_gain"].includes(intent.character)) throw new Error("Invalid amp character");
    result.character = intent.character;
    return result;
  }

  function randomGenerator(seed) {
    let state = seed >>> 0;
    return function () {
      state ^= state << 13;
      state ^= state >>> 17;
      state ^= state << 5;
      return (state >>> 0) / 4294967296;
    };
  }

  // An original, deliberately simple plucked-string exercise, never a song sample.
  function makeDemoSamples() {
    const data = new Float32Array(LENGTH);
    const random = randomGenerator(170100);
    const notes = [40, 40, 47, 43, 40, 45, 43, 47, 40, 40, 43, 45, 47, 43, 42, 40];
    for (let note = 0; note < notes.length; note += 1) {
      const start = Math.round((0.08 + note * 0.48) * SAMPLE_RATE);
      const frequency = 440 * Math.pow(2, (notes[note] - 69) / 12);
      const period = Math.round(SAMPLE_RATE / frequency);
      const string = new Float32Array(period);
      for (let i = 0; i < period; i += 1) string[i] = (random() * 2 - 1) * 0.5;
      const muted = note % 4 === 0 || note % 4 === 1;
      const seconds = muted ? 0.35 : 1.15;
      const end = Math.min(LENGTH, start + Math.round(seconds * SAMPLE_RATE));
      let position = 0;
      for (let i = start; i < end; i += 1) {
        const value = string[position];
        string[position] = (value + string[(position + 1) % period]) * (muted ? 0.485 : 0.498);
        position = (position + 1) % period;
        const elapsed = (i - start) / SAMPLE_RATE;
        const envelope = Math.min(1, elapsed / 0.003) * Math.exp(-elapsed / (muted ? 0.1 : 0.55));
        data[i] += value * envelope * 0.6;
      }
    }
    return data;
  }

  function sourceSamples(sourceBuffer) {
    if (sourceBuffer == null) return makeDemoSamples();
    if (typeof sourceBuffer.getChannelData !== "function" || !Number.isFinite(sourceBuffer.duration) ||
        sourceBuffer.duration <= 0 || sourceBuffer.duration > 120 ||
        !Number.isInteger(sourceBuffer.numberOfChannels) || sourceBuffer.numberOfChannels < 1 || sourceBuffer.numberOfChannels > 2 ||
        !Number.isFinite(sourceBuffer.sampleRate) || sourceBuffer.sampleRate < 8000 || sourceBuffer.sampleRate > 192000 ||
        !Number.isInteger(sourceBuffer.length) || sourceBuffer.length < 1 || sourceBuffer.length > 120 * 192000) {
      throw new Error("Use a mono/stereo recording up to 120 seconds (8–192 kHz)");
    }
    const channels = [];
    for (let channel = 0; channel < sourceBuffer.numberOfChannels; channel += 1) {
      const data = sourceBuffer.getChannelData(channel);
      if (!data || data.length !== sourceBuffer.length) throw new Error("Invalid source audio");
      channels.push(data);
    }
    const data = new Float32Array(LENGTH);
    let peak = 0;
    // Bound copying and resampling to the first ten seconds, regardless of upload length.
    for (let i = 0; i < LENGTH; i += 1) {
      const position = i * sourceBuffer.sampleRate / SAMPLE_RATE;
      const left = Math.floor(position);
      if (left >= sourceBuffer.length) break;
      const right = Math.min(left + 1, sourceBuffer.length - 1);
      let value = 0;
      for (const channel of channels) {
        const a = channel[left];
        const b = channel[right];
        if (!Number.isFinite(a) || !Number.isFinite(b)) throw new Error("Source contains invalid samples");
        value += a + (b - a) * (position - left);
      }
      value /= channels.length;
      data[i] = value;
      peak = Math.max(peak, Math.abs(value));
    }
    // Attenuate pathological/overfull inputs; never amplify quiet recordings.
    if (peak > 0.8) for (let i = 0; i < LENGTH; i += 1) data[i] *= 0.8 / peak;
    return data;
  }

  function gateSamples(samples, amount) {
    if (amount === 0) return samples;
    const threshold = 0.0002 + amount / 100 * 0.008;
    let envelope = 0;
    let gain = 0;
    for (let i = 0; i < samples.length; i += 1) {
      const magnitude = Math.abs(samples[i]);
      envelope += (magnitude - envelope) * (magnitude > envelope ? 0.08 : 0.0005);
      const target = Math.min(1, envelope / threshold);
      gain += (target * target - gain) * (target > gain ? 0.05 : 0.001);
      samples[i] *= gain;
    }
    return samples;
  }

  function saturationCurve() {
    const curve = new Float32Array(16385);
    for (let i = 0; i < curve.length; i += 1) curve[i] = Math.tanh(3 * (i * 2 / (curve.length - 1) - 1)) / Math.tanh(3);
    return curve;
  }

  function roomImpulse(context) {
    const length = Math.round(SAMPLE_RATE * 0.8);
    const buffer = context.createBuffer(2, length, SAMPLE_RATE);
    const random = randomGenerator(100170);
    for (let channel = 0; channel < 2; channel += 1) {
      const data = buffer.getChannelData(channel);
      for (let i = 0; i < length; i += 1) data[i] = (random() * 2 - 1) * Math.pow(1 - i / length, 3) * 0.15;
      for (const [seconds, level] of [[0.019, 0.4], [0.037, 0.25], [0.061, 0.16]]) data[Math.round((seconds + channel * 0.001) * SAMPLE_RATE)] += level;
    }
    return buffer;
  }

  function finish(rendered) {
    let peak = 0;
    for (let channel = 0; channel < rendered.numberOfChannels; channel += 1) {
      const data = rendered.getChannelData(channel);
      for (let i = 0; i < data.length; i += 1) {
        if (!Number.isFinite(data[i])) throw new Error("Audio rendering produced invalid samples");
        peak = Math.max(peak, Math.abs(data[i]));
      }
    }
    const attenuation = peak > 0.9 ? 0.9 / peak : 1;
    const fade = Math.round(SAMPLE_RATE * 0.015);
    for (let channel = 0; channel < rendered.numberOfChannels; channel += 1) {
      const data = rendered.getChannelData(channel);
      for (let i = 0; i < data.length; i += 1) data[i] *= attenuation * Math.min(1, i / fade, (data.length - 1 - i) / fade);
    }
    return rendered;
  }

  async function renderDry(sourceBuffer) {
    const OfflineContext = root.OfflineAudioContext || root.webkitOfflineAudioContext;
    if (!OfflineContext) throw new Error("This browser does not support offline audio previews");
    const samples = sourceSamples(sourceBuffer);
    const context = new OfflineContext(2, LENGTH, SAMPLE_RATE);
    const source = context.createBufferSource();
    source.buffer = context.createBuffer(1, LENGTH, SAMPLE_RATE);
    source.buffer.copyToChannel(samples, 0);
    const master = context.createGain(); master.gain.value = 0.32;
    source.connect(master); master.connect(context.destination); source.start(0);
    return finish(await context.startRendering());
  }

  async function render(rawIntent, output, sourceBuffer, onprogress) {
    const intent = normalizeIntent(rawIntent);
    if (!OUTPUTS.has(output)) throw new Error("Invalid output route");
    const OfflineContext = root.OfflineAudioContext || root.webkitOfflineAudioContext;
    if (!OfflineContext) throw new Error("This browser does not support offline audio previews");
    const progress = typeof onprogress === "function" ? onprogress : function () {};
    progress("preparing");
    const samples = gateSamples(sourceSamples(sourceBuffer), intent.gate);
    const context = new OfflineContext(2, LENGTH, SAMPLE_RATE);
    const source = context.createBufferSource();
    source.buffer = context.createBuffer(1, LENGTH, SAMPLE_RATE);
    source.buffer.copyToChannel(samples, 0);
    let tail = source;
    function append(node) { tail.connect(node); tail = node; return node; }
    function filter(type, frequency, gain, q) {
      const node = context.createBiquadFilter();
      node.type = type; node.frequency.value = frequency;
      node.gain.value = gain || 0; node.Q.value = q || 0.707;
      return append(node);
    }
    if (intent.compression > 0) {
      const compressor = context.createDynamicsCompressor();
      compressor.threshold.value = -12 - intent.compression * 0.18;
      compressor.knee.value = 12;
      compressor.ratio.value = 1 + intent.compression * 0.04;
      compressor.attack.value = 0.008; compressor.release.value = 0.12;
      append(compressor);
    }
    if (output !== "amp_input") {
      filter("highpass", 55);
      const drive = context.createGain();
      drive.gain.value = intent.character === "clean" ? 0.65 : intent.character === "crunch" ? 1.2 + intent.gain * 0.06 : 2 + intent.gain * 0.17;
      append(drive);
      const distortion = context.createWaveShaper();
      distortion.curve = saturationCurve(); distortion.oversample = "4x";
      append(distortion);
      filter("lowshelf", 180, (intent.bass - 50) * 0.18);
      filter("peaking", 800, (intent.mids - 50) * 0.18, 0.8);
      filter("highshelf", 2500, (intent.treble - 50) * 0.16);
      if (intent.character !== "clean") filter("peaking", 3800, (intent.presence - 50) * 0.12, 0.7);
      if (output === "headphones_line") {
        // Generic band-limited speaker response; no proprietary cabinet IR.
        filter("highpass", 85);
        filter("peaking", 1800, -3, 1.1);
        filter("lowpass", 5100);
        filter("lowpass", 6500);
      }
    }
    if (intent.delay_mix > 0) {
      const bus = context.createGain();
      const dry = context.createGain(); dry.gain.value = 1 - intent.delay_mix / 100;
      const wet = context.createGain(); wet.gain.value = intent.delay_mix / 100;
      const delay = context.createDelay(1); delay.delayTime.value = intent.delay_ms / 1000;
      const feedback = context.createGain(); feedback.gain.value = 0.3;
      const dull = context.createBiquadFilter(); dull.type = "lowpass"; dull.frequency.value = 3800;
      tail.connect(dry); dry.connect(bus); tail.connect(delay); delay.connect(dull);
      dull.connect(wet); wet.connect(bus); dull.connect(feedback); feedback.connect(delay); tail = bus;
    }
    if (intent.reverb_mix > 0) {
      const bus = context.createGain();
      const dry = context.createGain(); dry.gain.value = 1 - intent.reverb_mix / 100;
      const wet = context.createGain(); wet.gain.value = intent.reverb_mix / 100;
      const predelay = context.createDelay(0.1); predelay.delayTime.value = 0.02;
      const reverb = context.createConvolver(); reverb.buffer = roomImpulse(context);
      tail.connect(dry); dry.connect(bus); tail.connect(predelay); predelay.connect(reverb);
      reverb.connect(wet); wet.connect(bus); tail = bus;
    }
    const master = context.createGain(); master.gain.value = 0.32;
    append(master); tail.connect(context.destination);
    source.start(0); progress("rendering");
    const rendered = await context.startRendering();
    finish(rendered);
    progress("ready");
    return rendered;
  }

  root.TonePreviewAudio = Object.freeze({ render, renderDry, makeDemoSamples, normalizeIntent, duration: DURATION, sampleRate: SAMPLE_RATE });
})(typeof window !== "undefined" ? window : globalThis);
