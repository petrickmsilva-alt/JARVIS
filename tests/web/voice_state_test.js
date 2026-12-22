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
let starts = 0, recognition, utterances = [], chats = 0;
class Recognition {
  constructor() { recognition = this; }
  start() { starts++; this.onstart(); }
  abort() { this.onerror({error: 'aborted'}); this.onend(); }
  stop() { this.onend(); }
}
const synthesis = {getVoices: () => [], addEventListener() {}, cancel() {}, speak(u) { utterances.push(u); }};
const window = {SpeechRecognition: Recognition, speechSynthesis: synthesis, addEventListener() {}, location: {assign() {}}, confirm: () => true};
const document = {querySelector: get, querySelectorAll: () => [], createElement: () => new Element()};
const context = {window, document, navigator: {}, SpeechSynthesisUtterance: class {constructor(text) {this.text = text;}}, Option: class {}, Blob, AbortController, Intl, Date, setTimeout, clearTimeout, setInterval: () => 0,
  fetch: async url => url === '/api/status' ? {ok:true, json:async()=>({message:'ok'})} : (chats++, {ok:true, json:async()=>({answer:`Resposta ${chats}`})})};
vm.runInNewContext(fs.readFileSync('web/static/app.js', 'utf8'), context);
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
const say = text => {recognition.onresult({resultIndex:0, results:[Object.assign([{transcript:text}], {isFinal:true})]}); recognition.onend();};
(async () => {
  get('#continuous-voice').fire('click'); assert.equal(starts, 1);
  say('Olá'); await wait(20); assert.equal(chats, 1); assert.equal(utterances.length, 1);
  await wait(700); assert.equal(starts, 1, 'microphone must not restart during speech');
  utterances[0].onend(); await wait(700); assert.equal(starts, 2);
  say('Outra pergunta'); await wait(20); assert.equal(chats, 2);
  get('#continuous-voice').fire('click'); utterances[1].onend(); await wait(700); assert.equal(starts, 2, 'stop must prevent restart');
  get('#continuous-voice').fire('click'); assert.equal(starts, 3);
  recognition.onerror({error:'not-allowed'}); recognition.onend(); await wait(700);
  assert.equal(starts, 3, 'permission failure must not retry');
  assert.match(get('#voice-feedback').textContent, /Permissão/);
  console.log('Continuous voice state tests passed (mocked browser APIs)');
})().catch(e => { console.error(e); process.exitCode = 1; });
