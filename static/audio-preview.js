/* Explicit, cancellable playback of a local approximate tone preview. */
(function (root) {
  'use strict';
  const MAX_FILE_BYTES = 12 * 1024 * 1024;
  function validateWav(bytes) {
    if (!(bytes instanceof ArrayBuffer) || bytes.byteLength < 44 || bytes.byteLength > MAX_FILE_BYTES) throw new Error('WAV должен быть не больше 12 МиБ.');
    const view = new DataView(bytes);
    const text = (at, length) => String.fromCharCode(...new Uint8Array(bytes, at, length));
    if (text(0, 4) !== 'RIFF' || text(8, 4) !== 'WAVE' || view.getUint32(4,true) !== bytes.byteLength - 8) throw new Error('Выберите несжатый PCM или float WAV.');
    let format = null; let dataBytes = 0; let dataChunks = 0;
    for (let at = 12; at + 8 <= bytes.byteLength;) {
      const size = view.getUint32(at + 4, true); const start = at + 8;
      if (size > bytes.byteLength - start) throw new Error('WAV повреждён: неполный блок данных.');
      if (text(at, 4) === 'fmt ') {
        if (format) throw new Error('Повторный fmt-блок WAV не поддерживается.');
        if (size < 16) throw new Error('Неполный заголовок WAV.');
        format = {code:view.getUint16(start,true), channels:view.getUint16(start+2,true), rate:view.getUint32(start+4,true), byteRate:view.getUint32(start+8,true), align:view.getUint16(start+12,true), bits:view.getUint16(start+14,true)};
      }
      if (text(at, 4) === 'data') {
        dataChunks += 1;
        if (dataChunks > 1) throw new Error('Повторный data-блок WAV не поддерживается.');
        dataBytes = size;
      }
      at = start + size + (size % 2);
    }
    if (!format || !dataBytes || ![1, 2].includes(format.channels) || format.rate < 8000 || format.rate > 96000 ||
        !((format.code === 1 && [8,16,24,32].includes(format.bits)) || (format.code === 3 && format.bits === 32)) ||
        format.align !== format.channels * format.bits / 8 || format.byteRate !== format.rate * format.align || dataBytes % format.align !== 0) {
      throw new Error('Нужен PCM/float WAV: 1–2 канала, 8–96 кГц.');
    }
    const duration = dataBytes / format.byteRate;
    if (duration > 60) throw new Error('Запись должна быть не длиннее 60 секунд. Используются первые 10 секунд.');
    return {...format, duration};
  }

  class TonePreviewPlayer {
    constructor(options = {}) {
      this.engine = options.engine || root.TonePreviewAudio;
      this.createContext = options.createContext || (() => {
        const Context = root.AudioContext || root.webkitAudioContext;
        if (!Context) throw new Error('Браузер не поддерживает Web Audio.');
        return new Context();
      });
      this.onState = options.onState || (() => {});
      this.timers = options.timers || root;
      this.plan = null; this.input = null; this.context = null; this.outputGain = null;
      this.source = null; this.interval = null; this.revision = 0; this.cache = new Map();
      this.wet = true; this.volume = 0.3; this.status = 'idle'; this.error = ''; this.elapsed = 0;
    }
    _emit(status, error = '') {
      this.status = status; this.error = error;
      this.onState({status, error, elapsed:this.elapsed, ready:!!this.plan, wet:this.wet, volume:this.volume, customSource:!!this.input});
    }
    _stopSource() {
      const source = this.source; this.source = null;
      if (source) { try { source.stop(); } catch (_) {} source.disconnect(); }
      if (this.interval !== null) this.timers.clearInterval(this.interval);
      this.interval = null;
    }
    _invalidate() {
      this.revision += 1; this._stopSource(); this.cache = new Map(); this.elapsed = 0;
      return this.revision;
    }
    _context() {
      if (!this.context) {
        this.context = this.createContext(); this.outputGain = this.context.createGain();
        this.outputGain.gain.value = this.volume; this.outputGain.connect(this.context.destination);
      }
      return this.context;
    }
    setPlan(plan) {
      this._invalidate();
      this.plan = plan ? {intent:{...plan.intent}, output:plan.output} : null;
      this._emit('idle');
    }
    setWet(value) { this._invalidate(); this.wet = !!value; this._emit('idle'); }
    setVolume(value) {
      if (!Number.isFinite(value)) return;
      this.volume = Math.max(0, Math.min(1, value));
      if (this.outputGain) this.outputGain.gain.value = this.volume;
    }
    resetSource() { this._invalidate(); this.input = null; this._emit('idle'); }
    stop() { this._invalidate(); this._emit('idle'); }
    async loadFile(file) {
      const token = this._invalidate(); this.input = null;
      this._emit('loading');
      try {
        if (!file || !Number.isFinite(file.size) || file.size > MAX_FILE_BYTES || file.size < 44) throw new Error('WAV должен быть не больше 12 МиБ.');
        const bytes = await file.arrayBuffer();
        if (token !== this.revision) return false;
        validateWav(bytes);
        const decoded = await this._context().decodeAudioData(bytes).catch(() => {
          throw new Error('Не удалось декодировать WAV. Проверьте формат записи.');
        });
        if (token !== this.revision) return false;
        if (!Number.isFinite(decoded.duration) || decoded.duration <= 0 || decoded.duration > 60 || decoded.numberOfChannels < 1 || decoded.numberOfChannels > 2) throw new Error('Нужна запись до 60 секунд, mono или stereo.');
        this.input = decoded; this._emit('idle'); return true;
      } catch (error) {
        if (token === this.revision) this._emit('error', error.message || 'Не удалось декодировать WAV.');
        return false;
      }
    }
    async play() {
      if (!this.plan) { this._emit('error', 'Сначала сгенерируйте пресет.'); return false; }
      const token = ++this.revision; this._stopSource(); this.elapsed = 0;
      this._emit('rendering');
      try {
        const context = this._context();
        await context.resume();
        if (token !== this.revision) return false;
        const cache = this.cache; const mode = this.wet ? 'wet' : 'dry';
        if (!cache.has(mode)) {
          const snapshot = {intent:{...this.plan.intent}, output:this.plan.output};
          cache.set(mode, this.wet ? this.engine.render(snapshot.intent,snapshot.output,this.input) : this.engine.renderDry(this.input));
        }
        const buffer = await cache.get(mode);
        if (token !== this.revision) return false;
        if (!buffer || !Number.isFinite(buffer.duration) || Math.abs(buffer.duration - 10) > 1 / 44100) throw new Error('Аудиопревью должно длиться ровно 10 секунд.');
        const source = context.createBufferSource(); source.buffer = buffer;
        source.connect(this.outputGain); this.source = source;
        const started = context.currentTime;
        source.onended = () => {
          if (this.source !== source || token !== this.revision) return;
          this.source = null; source.disconnect();
          if (this.interval !== null) this.timers.clearInterval(this.interval);
          this.interval = null; this.elapsed = 10; this._emit('ended');
        };
        source.start(0, 0, 10); this._emit('playing');
        this.interval = this.timers.setInterval(() => {
          if (this.source === source) { this.elapsed = Math.min(10, context.currentTime - started); this._emit('playing'); }
        }, 100);
        return true;
      } catch (error) {
        if (token === this.revision) { this._stopSource(); this.cache = new Map(); this._emit('error', error.message || 'Не удалось проиграть превью.'); }
        return false;
      }
    }
    dispose() { this.stop(); const context = this.context; this.context = null; this.outputGain = null; if (context) context.close().catch(() => {}); }
  }
  root.TonePreviewPlayer = TonePreviewPlayer;
  root.TonePreviewFiles = Object.freeze({validateWav, maxBytes:MAX_FILE_BYTES});
})(typeof window !== 'undefined' ? window : globalThis);
