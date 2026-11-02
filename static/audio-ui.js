/* Local preview controls. Files never leave the browser. */
(function (root) {
  'use strict';
  const $ = (id) => document.getElementById(id);
  let fileRevision = 0;
  const player = new root.TonePreviewPlayer({onState(state) {
    const busy = ['rendering','loading'].includes(state.status);
    $('audio-play').disabled = !state.ready || busy || state.status === 'playing';
    $('audio-stop').disabled = !['rendering','loading','playing'].includes(state.status);
    $('audio-progress').value = state.elapsed;
    $('audio-time').textContent = `${state.elapsed.toFixed(1)} / 10 с`;
    $('audio-error').textContent = state.error;
    $('audio-error').hidden = !state.error;
    $('audio-reset').disabled = !state.customSource && state.status !== 'loading';
    const messages = {idle:state.ready ? 'Готово к прослушиванию' : 'Сначала сгенерируйте пресет',loading:'Читаем локальную DI-запись…',rendering:'Готовим 10-секундное превью…',playing:'Воспроизведение',ended:'Прослушивание завершено',error:'Не удалось подготовить превью'};
    $('audio-status').textContent = messages[state.status] || '';
    if (!state.customSource) {
      $('audio-source-name').textContent = 'Встроенный синтетический гитарный рифф';
      if (state.status !== 'loading') $('audio-file').value = '';
    }
  }});
  $('audio-play').addEventListener('click', () => { void player.play(); });
  $('audio-stop').addEventListener('click', () => { fileRevision += 1; player.stop(); });
  $('audio-mode').addEventListener('change', (event) => player.setWet(event.target.value === 'wet'));
  $('audio-volume').addEventListener('input', (event) => {
    player.setVolume(Number(event.target.value) / 100);
    $('audio-volume-value').textContent = `${event.target.value}%`;
  });
  $('audio-file').addEventListener('change', async () => {
    const revision = ++fileRevision; const file = $('audio-file').files[0];
    if (!file) { player.resetSource(); return; }
    const loaded = await player.loadFile(file);
    if (revision !== fileRevision) return;
    if (loaded) $('audio-source-name').textContent = `DI: ${file.name}`;
    else $('audio-file').value = '';
  });
  $('audio-reset').addEventListener('click', () => {
    fileRevision += 1; $('audio-file').value = ''; player.resetSource();
  });
  document.addEventListener('visibilitychange', () => { if (document.hidden) player.stop(); });
  root.addEventListener('pagehide', (event) => { if (event.persisted) player.stop(); else player.dispose(); });
  root.tonePreviewUI = Object.freeze({setPlan(plan) {
    fileRevision += 1; player.setPlan(plan);
    $('audio-route-hint').textContent = plan && plan.output !== 'headphones_line' ?
      (plan.output === 'amp_input' ? 'AMP и CAB обходятся. Внешний усилитель и кабинет в браузере не воспроизводятся.' : 'CAB обходится. Внешний усилитель мощности и кабинет в браузере не воспроизводятся.') : '';
  }});
  player.setPlan(null);
})(window);
