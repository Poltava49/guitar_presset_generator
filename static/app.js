'use strict';
const $ = (id) => document.getElementById(id);
let plan = null;
let templateXml = null;
const labels = {gate:'NOISE GATE',compressor:'COMPRESSOR',drive:'DRIVE',amp:'AMPLIFIER',cabinet:'CABINET',delay:'DELAY',reverb:'REVERB'};
function showError(id, message) { $(id).textContent = message || ''; $(id).hidden = !message; }
async function api(path, body) {
  const response = await fetch(path, {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(typeof data.detail === 'string' ? data.detail : 'Не удалось обработать запрос. Проверь поля и попробуй ещё раз.');
  }
  return response;
}
function download(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a'); a.href = url; a.download = filename; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function line(parent, text, tag='p', cls='') {
  const el = document.createElement(tag); el.textContent = text; el.className = cls; parent.append(el); return el;
}
function nativeBody() { return {template_xml:templateXml, intent:plan.intent, output:plan.output}; }
async function refreshExport() {
  $('download-prst').disabled = true; $('export-preview').hidden = true;
  showError('export-error', '');
  if (!plan || !templateXml) return;
  try {
    const data = await (await api('/api/template/preview', nativeBody())).json();
    $('export-preview').replaceChildren();
    line($('export-preview'), 'Будут применены: ' + data.applied.join(' · '));
    for (const text of data.warnings) line($('export-preview'), text);
    $('export-preview').hidden = false; $('download-prst').disabled = false;
  } catch (error) { showError('export-error', error.message); }
}
$('tone-form').addEventListener('submit', async (event) => {
  event.preventDefault(); showError('error',''); $('generate').disabled = true;
  $('generate').textContent = 'Собираем твой звук…';
  plan = null; window.tonePreviewUI.setPlan(null); $('download-native').disabled = true; $('native-status').hidden = true; $('result').hidden = true; $('empty').hidden = false; await refreshExport();
  try {
    const body = Object.fromEntries(['prompt','processor','guitar','pickup','output','mode'].map(key => [key,$(key).value]));
    const data = await (await api('/api/generate', body)).json(); plan = data.plan; window.tonePreviewUI.setPlan(plan);
    $('tone-name').textContent = plan.intent.name; $('screen-name').textContent = plan.intent.name.toUpperCase();
    $('explanation').textContent = plan.intent.explanation;
    $('source').textContent = plan.source === 'demo' ? 'ДЕМО · ПРАВИЛА' : 'AI · НЕЙРОСЕТЬ';
    $('chain').replaceChildren();
    for (const block of plan.chain) {
      const card = document.createElement('div'); card.className = 'block';
      const title = line(card, labels[block.kind] || block.kind, 'div', 'block-title');
      line(title, block.enabled ? 'ON' : 'BYPASS', 'span');
      line(card, block.recommendation);
      const controls = document.createElement('div'); controls.className = 'controls';
      for (const [key,value] of Object.entries(block.controls)) line(controls,`${key} ${value}`,'span','control');
      card.append(controls); $('chain').append(card);
    }
    $('warnings').replaceChildren();
    line($('warnings'),'Значения — относительные ориентиры, а не номера параметров GP-100.');
    for (const warning of plan.warnings) line($('warnings'), warning);
    $('empty').hidden = true; $('result').hidden = false; await refreshNative(); await refreshExport();
  } catch (error) { showError('error',error.message); }
  finally { $('generate').disabled = false; $('generate').replaceChildren(document.createTextNode('Сгенерировать звук ')); line($('generate'),'↗','span'); }
});
for (const button of document.querySelectorAll('[data-prompt]')) button.addEventListener('click', () => { $('prompt').value = button.dataset.prompt; $('prompt').focus(); });
$('download-json').addEventListener('click', () => { if (plan) download(new Blob([JSON.stringify(plan,null,2)],{type:'application/json'}),'tone-plan.json'); });
$('template').addEventListener('change', async () => {
  templateXml = null; $('template-info').textContent = ''; $('template-name').textContent = 'Файл не выбран'; await refreshExport();
  const file = $('template').files[0]; if (!file) return;
  try {
    if (file.size > 262144) throw new Error('Шаблон слишком большой: максимум 256 КиБ.');
    const text = new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer());
    const info = await (await api('/api/template/inspect',{template_xml:text})).json();
    templateXml = text; $('template-name').textContent = file.name;
    $('template-info').textContent = `${info.preset_name} · Firmware ${info.firmware || '?'} · ${info.effects.map(e => e.module + ': ' + e.name).join(' → ')}`;
    await refreshExport();
  } catch (error) { showError('export-error',error.message); }
});
$('download-prst').addEventListener('click', async () => {
  if (!plan || !templateXml) return;
  $('download-prst').disabled = true;
  try { const response = await api('/api/template/export',nativeBody()); download(await response.blob(),'tonecraft.prst'); }
  catch (error) { showError('export-error',error.message); }
  finally { $('download-prst').disabled = false; }
});
fetch('/api/health').then(r => r.json()).then(d => {
  $('status').textContent = `LOCAL API · ${d.model || d.provider || 'READY'}`;
  $('mode').options[0].textContent = d.provider === 'ollama' ? `Локальная нейросеть · ${d.model}` : `AI · ${d.model}`;
}).catch(() => { $('status').textContent = 'API недоступен'; });

async function refreshNative() {
  $('download-native').disabled = true;
  if (!plan) return;
  $('native-status').replaceChildren();
  try {
    const data = await (await api('/api/preset/preview', {intent:plan.intent,output:plan.output})).json();
    line($('native-status'), 'Native .prst · исходный файл не нужен');
    line($('native-status'), data.preset.effects.map(e => `${e.module}: ${e.name} ${e.enabled ? 'ON' : 'BYPASS'}`).join(' → '));
    for (const text of data.warnings) line($('native-status'), text);
    $('download-native').disabled = false;
  } catch (error) { line($('native-status'), error.message); }
  $('native-status').hidden = false;
}
$('download-native').addEventListener('click', async () => {
  if (!plan) return;
  $('download-native').disabled = true;
  try {
    const response = await api('/api/preset/export', {intent:plan.intent,output:plan.output});
    download(await response.blob(), 'tonecraft.prst');
  } catch (error) { showError('error', error.message); }
  finally { $('download-native').disabled = false; }
});
