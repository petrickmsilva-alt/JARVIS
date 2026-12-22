// Deterministic browser-API simulation: no real microphone, network or audio device.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
class Element {
  constructor() { this.listeners = {}; this.classList = {toggle() {}, add() {}, remove() {}}; this.value = ''; this.textContent = ''; this.dataset = {}; this.checked = false; this.style = {}; }
  addEventListener(name, fn) { this.listeners[name] = fn; }
  fire(name, event = {}) { return this.listeners[name]?.({preventDefault() {}, ...event}); }
  setAttribute() {} append() {} replaceChildren() {} add() {} focus() {}
  requestSubmit() { return this.fire('submit'); }
}
const els = new Map();
const get = s => { if (!els.has(s)) els.set(s, new Element()); return els.get(s); };
get('meta[name="csrf-token"]').content = 'test';
let starts = 0, recognition, utterances = [], chats = 0, lastBody;
const storage = new Map();
class Recognition {
  constructor() { recognition = this; }
  start() { starts++; this.onstart(); }
  abort() { this.onerror({error: 'aborted'}); this.onend(); }
  stop() { this.onend(); }
}
const synthesis = {getVoices: () => [], addEventListener() {}, cancel() {}, speak(u) { utterances.push(u); }};
const window = {localStorage: {getItem: key => storage.get(key) ?? null, setItem: (key, value) => storage.set(key, value), removeItem: key => storage.delete(key)}, SpeechRecognition: Recognition, speechSynthesis: synthesis, addEventListener() {}, location: {assign() {}}, confirm: () => true};
const document = {querySelector: get, querySelectorAll: () => [], createElement: () => new Element()};
const context = {window, document, navigator: {}, SpeechSynthesisUtterance: class {constructor(text) {this.text = text;}}, Option: class {}, Blob, AbortController, Intl, Date, setTimeout, clearTimeout, setInterval: () => 0,
  fetch: async (url, options) => url === '/api/status' ? {ok:true, json:async()=>({message:'ok'})} : (lastBody = JSON.parse(options.body), chats++, {ok:true, json:async()=>({answer: chats === 1 ? '**Olá**, Diretor! Veja [detalhes](https://example.com). 2 * 3 = 6.\n- Tudo certo.\n```js\nalert(1)\n```' : `Resposta ${chats}`})})};
vm.runInNewContext(fs.readFileSync('web/static/app.js', 'utf8'), context);
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
const say = text => {recognition.onresult({resultIndex:0, results:[Object.assign([{transcript:text}], {isFinal:true})]}); recognition.onend();};
(async () => {
  assert.equal(starts, 1, 'continuous listening starts on page load');
  assert.equal(get('#save-history').checked, false);
  get('#memory-text').value = 'Prefiro respostas curtas'; get('#save-memory').fire('click');
  get('#save-history').checked = true; get('#save-history').fire('change');
  assert.equal(get('#mic-state span').textContent, 'MICROFONE ATIVO');
  say('Olá'); await wait(20); assert.equal(chats, 1); assert.equal(utterances.length, 1);
  assert.equal(get('#mic-state span').textContent, 'MICROFONE INATIVO');
  assert.match(lastBody.history[0].content, /Prefiro respostas curtas/);
  assert.match(storage.get('jarvis.web.history.v1'), /Olá/);
  assert.equal(get('#state').textContent, 'JARVIS ESTÁ FALANDO');
  assert.equal(utterances[0].rate, 1.18);
  assert.equal(utterances[0].text, 'Olá, Diretor! Veja detalhes. 2 vezes 3 = 6. Tudo certo. Trecho de código exibido na tela.');
  await wait(700); assert.equal(starts, 1, 'microphone must not restart during speech');
  get('#interrupt-voice').fire('click'); utterances[0].onend(); await wait(700); assert.equal(starts, 2, 'interruption resumes once');
  say('Outra pergunta'); await wait(20); assert.equal(chats, 2);
  get('#continuous-voice').fire('click'); utterances[1].onend(); await wait(700); assert.equal(starts, 2, 'stop must prevent restart');
  get('#continuous-voice').fire('click'); assert.equal(starts, 3);
  recognition.onerror({error:'not-allowed'}); recognition.onend(); await wait(700);
  assert.equal(starts, 3, 'permission failure must not retry');
  assert.match(get('#voice-feedback').textContent, /Permita/);
  get('#clear-memory').fire('click'); assert.equal(storage.has('jarvis.web.preferences.v1'), false);
  get('#save-history').checked = false; get('#save-history').fire('change');
  assert.equal(storage.has('jarvis.web.history.v1'), false);
  const blockedElements = new Map();
  const blockedGet = key => {if (!blockedElements.has(key)) blockedElements.set(key, new Element()); return blockedElements.get(key);};
  blockedGet('meta[name="csrf-token"]').content = 'test';
  class BlockedRecognition {start() {throw new Error('gesture required');}}
  const blockedWindow = {...window, SpeechRecognition: BlockedRecognition};
  const blockedDocument = {...document, querySelector: blockedGet};
  vm.runInNewContext(fs.readFileSync('web/static/app.js', 'utf8'), {...context, window: blockedWindow, document: blockedDocument});
  assert.match(blockedGet('#voice-feedback').textContent, /bloqueada/);
  assert.match(blockedGet('#continuous-voice').textContent, /INICIAR/);
  console.log('Continuous voice state tests passed (mocked browser APIs)');
})().catch(e => { console.error(e); process.exitCode = 1; });
