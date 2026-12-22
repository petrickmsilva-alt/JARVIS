(() => {
  "use strict";
  const $ = (selector) => document.querySelector(selector);
  const form = $("#chat-form"), input = $("#prompt"), send = $("#send"), messages = $("#messages");
  const state = $("#state"), orb = $(".orb"), dictate = $("#dictate"), toggle = $("#speech-toggle");
  const voiceSelect = $("#voice-select"), newChat = $("#new-chat"), mobileNewChat = $("#mobile-new-chat"), logout = $("#logout");
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  const talk = $("#talk"), feedback = $("#voice-feedback"), mode = $("#recognition-mode"), testVoice = $("#test-voice");
  let history = [], busy = false, listening = false, recognition = null, recorder = null, stream = null;
  let voiceAuto = false, voiceText = "", voiceFailed = false, recordingTimer = null, providerAvailable = false, starting = false;
  function voiceStatus(text, kind = "") { feedback.textContent = text; feedback.className = `voice-feedback ${kind}`; }
  function releaseStream() { if (stream) stream.getTracks().forEach(track => track.stop()); stream = null; clearTimeout(recordingTimer); }
  function stopListening(cancel = false) {
    if (cancel) { voiceFailed = true; voiceAuto = false; }
    if (recognition && listening && !recorder) { try { cancel ? recognition.abort() : recognition.stop(); } catch (_) {} }
    if (recorder && recorder.state !== "inactive") recorder.stop();
    else if (cancel) releaseStream();
  }

  function status(text, mode = "") {
    state.textContent = text;
    orb.classList.toggle("is-thinking", mode === "thinking");
    orb.classList.toggle("is-listening", mode === "listening");
  }
  function appendMessage(role, content) {
    const box = document.createElement("div"); box.className = `message ${role}`;
    const avatar = document.createElement("div"); avatar.className = "message-avatar"; avatar.textContent = role === "user" ? "D" : "J";
    const body = document.createElement("div"); body.className = "message-content";
    const meta = document.createElement("div"); meta.className = "message-meta";
    const name = document.createElement("strong"); name.textContent = role === "user" ? "DIRETOR" : "J.A.R.V.I.S";
    const label = document.createElement("span"); label.textContent = role === "user" ? "VOCÊ" : "ASSISTENTE";
    const text = document.createElement("p"); text.textContent = content;
    meta.append(name, label); body.append(meta, text); box.append(avatar, body); messages.append(box);
    if (role === "assistant" && "speechSynthesis" in window) {
      const replay = document.createElement("button"); replay.type = "button"; replay.className = "listen-again"; replay.textContent = "▶ Ouvir resposta";
      replay.addEventListener("click", () => speak(content, true)); body.append(replay);
    }
    messages.scrollTop = messages.scrollHeight;
  }
  function resetInputHeight() {
    input.style.height = "auto";
    input.style.height = `${Math.min(input.scrollHeight, 120)}px`;
  }
  function setBusy(value) {
    busy = value; send.disabled = value; newChat.disabled = value; mobileNewChat.disabled = value; input.disabled = value;
    dictate.disabled = value; talk.disabled = value;
  }
  function voices() {
    if (!("speechSynthesis" in window)) { toggle.disabled = true; voiceSelect.disabled = true; return; }
    const selected = voiceSelect.value;
    const available = window.speechSynthesis.getVoices().filter(v => /^pt(-|_)BR/i.test(v.lang));
    voiceSelect.replaceChildren(new Option("Padrão do dispositivo", ""));
    available.forEach((v) => voiceSelect.add(new Option(v.name, v.voiceURI)));
    if (available.some((v) => v.voiceURI === selected)) voiceSelect.value = selected;
  }
  function speak(text, force = false) {
    if ((!force && !toggle.checked) || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "pt-BR";
    const voice = window.speechSynthesis.getVoices().find(v => v.voiceURI === voiceSelect.value);
    if (voice) utterance.voice = voice;
    utterance.onerror = () => voiceStatus("Não foi possível reproduzir a voz. Verifique o volume e toque em Ouvir resposta.", "error");
    try { window.speechSynthesis.speak(utterance); } catch (_) { voiceStatus("Voz indisponível neste navegador. Confira o volume e tente novamente.", "error"); }
  }
  async function post(url, body) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 105000);
    try {
      return await fetch(url, { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf }, body: JSON.stringify(body), signal: controller.signal });
    } finally { clearTimeout(timer); }
  }
  async function refreshProviderStatus() {
    const label = $("#provider-status");
    label.textContent = "Verificando configuração...";
    try {
      const response = await fetch("/api/status", {credentials: "same-origin"});
      if (response.status === 401) { window.location.assign("/login"); return; }
      if (!response.ok) throw new Error("Falha na verificação");
      const info = await response.json();
      label.textContent = info.message;
      providerAvailable = !!info.transcription_available;
    } catch (_) {
      label.textContent = "Não foi possível verificar a configuração do serviço.";
    }
  }
  $("#refresh-status").addEventListener("click", refreshProviderStatus);
  refreshProviderStatus();
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const prompt = input.value.trim();
    if (!prompt || busy) return;
    if (listening || starting) {
      stopListening();
      status("AGUARDE O DITADO, REVISE E ENVIE NOVAMENTE");
      return;
    }
    const past = history.slice(-20).map(item => ({role: item.role, content: Array.from(item.content).slice(0, 6000).join("")}));
    // Evita exceder o limite de corpo do servidor com texto UTF-8 extenso.
    while (past.length && new Blob([JSON.stringify({ message: prompt, history: past })]).size > 60000) past.shift();
    appendMessage("user", prompt); input.value = ""; resetInputHeight();
    setBusy(true); status("PROCESSANDO SUA MENSAGEM", "thinking");
    try {
      const response = await post("/api/chat", { message: prompt, history: past });
      if (response.status === 401) { window.location.assign("/login"); return; }
      if (response.status === 403) throw new Error("A sessão mudou ou expirou. Atualize a página e entre novamente, se necessário.");
      let data;
      try { data = await response.json(); }
      catch (_) { throw new Error("O serviço retornou uma resposta inesperada. Tente novamente."); }
      if (!response.ok) throw new Error(data.error || "Não foi possível obter uma resposta.");
      appendMessage("assistant", data.answer);
      history.push({role: "user", content: prompt}, {role: "assistant", content: data.answer});
      history = history.slice(-20);
      status("RESPOSTA CONCLUÍDA");
      try { speak(data.answer); } catch (_) { status("RESPOSTA RECEBIDA — VOZ INDISPONÍVEL"); }
    } catch (error) {
      appendMessage("assistant", error.name === "AbortError" ? "A resposta demorou demais. Tente novamente." : (error.message || "Não foi possível conectar ao serviço."));
      status("VERIFIQUE A CONEXÃO");
      // A fala não respondida volta ao campo para o usuário tentar novamente.
      input.value = prompt; resetInputHeight();
    } finally { setBusy(false); input.focus(); }
  });
  input.addEventListener("input", resetInputHeight);
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) { event.preventDefault(); form.requestSubmit(); }
  });
  function resetConversation() {
    if (busy) return;
    if (history.length && !window.confirm("Iniciar uma nova conversa? O histórico atual será apagado desta página.")) return;
    stopListening(true);
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    history = []; messages.replaceChildren();
    appendMessage("assistant", "Nova conversa iniciada. Como posso ajudar, Diretor?");
    input.value = ""; resetInputHeight(); status("PRONTO PARA CONVERSAR"); input.focus();
  }
  newChat.addEventListener("click", resetConversation);
  mobileNewChat.addEventListener("click", resetConversation);
  document.querySelectorAll(".suggestion").forEach(button => button.addEventListener("click", () => {
    if (busy) return;
    input.value = button.dataset.prompt; resetInputHeight(); input.focus();
  }));
  logout.addEventListener("click", async () => {
    if (busy) return;
    stopListening(true);
    try { await post("/api/logout", {}); window.location.assign("/login"); }
    catch (_) { status("NÃO FOI POSSÍVEL SAIR — VERIFIQUE A CONEXÃO"); }
  });
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  function finishVoice(text) {
    listening = false; starting = false; talk.classList.remove("active"); dictate.classList.remove("active");
    talk.textContent = "🎙 FALAR"; releaseStream(); recorder = null;
    if (voiceFailed) return;
    text = (text || "").trim();
    if (!text) { voiceStatus("Nenhuma fala reconhecida. Verifique o microfone e tente novamente.", "error"); status("NENHUMA FALA RECONHECIDA"); return; }
    const hadDraft = !!input.value.trim();
    input.value = [input.value.trim(), text].filter(Boolean).join(" ").slice(0, 4000); resetInputHeight();
    if (voiceAuto && !hadDraft) { voiceStatus("Fala reconhecida. Enviando mensagem...", "success"); form.requestSubmit(); }
    else { voiceStatus("Fala reconhecida. Revise e clique em ENVIAR.", "success"); status("DITADO CONCLUÍDO — REVISE E ENVIE"); input.focus(); }
  }
  function microphoneError(error) {
    const name = error && error.name;
    const msg = name === "NotAllowedError" || name === "SecurityError" ? "Permissão do microfone negada. Libere o microfone nas configurações do navegador e do aparelho." : name === "NotFoundError" ? "Microfone não encontrado. Conecte ou ative um microfone." : "Não foi possível iniciar o microfone. Verifique a permissão, conexão e se outro aplicativo o está usando.";
    voiceStatus(msg, "error"); status("MICROFONE INDISPONÍVEL");
  }
  async function recordProvider() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !window.MediaRecorder) throw new Error("unsupported");
    stream = await navigator.mediaDevices.getUserMedia({audio: true});
    if (voiceFailed) { releaseStream(); return; }
    recorder = new MediaRecorder(stream); const chunks = []; const activeRecorder = recorder;
    activeRecorder.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
    activeRecorder.onerror = () => { voiceFailed = true; releaseStream(); voiceStatus("A gravação falhou. Tente novamente.", "error"); };
    activeRecorder.onstop = async () => {
      releaseStream();
      if (voiceFailed) { finishVoice(""); return; }
      listening = false; starting = true; status("TRANSCREVENDO ÁUDIO", "thinking");
      voiceStatus("Enviando áudio para transcrição pelo provedor de IA...");
      try {
        const data = new FormData(); data.append("audio", new Blob(chunks, {type: activeRecorder.mimeType || "audio/webm"}), "fala");
        const controller = new AbortController(); const timer = setTimeout(() => controller.abort(), 105000);
        let response; try { response = await fetch("/api/transcribe", {method: "POST", credentials: "same-origin", headers: {"X-CSRF-Token": csrf}, body: data, signal: controller.signal}); } finally { clearTimeout(timer); }
        if (response.status === 401) { window.location.assign("/login"); return; }
        const result = await response.json(); if (!response.ok) throw new Error(result.error || "Falha na transcrição.");
        finishVoice(result.text);
      } catch (error) { voiceFailed = true; finishVoice(""); voiceStatus(error.name === "AbortError" ? "A transcrição demorou demais. Tente novamente." : (error.message || "Falha na transcrição."), "error"); status("FALHA NA TRANSCRIÇÃO"); }
    };
    activeRecorder.start(); listening = true; starting = false;
    voiceStatus("Gravando. Toque novamente no botão para parar e enviar o áudio; limite de 30 segundos."); status("OUVINDO — FALE SUA MENSAGEM", "listening");
    recordingTimer = setTimeout(() => { if (activeRecorder.state === "recording") activeRecorder.stop(); }, 30000);
  }
  if (Recognition) {
    recognition = new Recognition(); recognition.lang = "pt-BR"; recognition.interimResults = false; recognition.continuous = false;
    recognition.onstart = () => { listening = true; starting = false; status("OUVINDO — FALE SUA MENSAGEM", "listening"); voiceStatus("Ouvindo pelo navegador. Fale sua mensagem."); };
    recognition.onresult = e => { voiceText += Array.from(e.results).slice(e.resultIndex).filter(r => r.isFinal).map(r => r[0].transcript).join(" "); };
    recognition.onerror = e => { voiceFailed = true; voiceStatus(e.error === "not-allowed" || e.error === "service-not-allowed" ? "Permissão de microfone negada ou serviço de voz bloqueado. Confira as permissões ou use o provedor de IA." : `Reconhecimento do navegador falhou (${e.error || "erro"}). Tente o provedor de IA.`, "error"); status("FALHA NO RECONHECIMENTO"); };
    recognition.onend = () => finishVoice(voiceText);
  }
  async function startVoice(auto) {
    if (busy) return;
    if (listening) { stopListening(); return; }
    if (starting) return;
    voiceAuto = auto; voiceText = ""; voiceFailed = false; starting = true;
    if (auto) toggle.checked = true;
    talk.classList.toggle("active", auto); dictate.classList.toggle("active", !auto); talk.textContent = auto ? "■ PARAR" : "🎙 FALAR";
    const useProvider = mode.value === "provider" || (mode.value === "auto" && !Recognition && providerAvailable);
    try {
      if (useProvider) await recordProvider();
      else if (Recognition) recognition.start();
      else throw new Error("unsupported");
    } catch (error) {
      voiceFailed = true; finishVoice("");
      if (error.message === "unsupported") voiceStatus("Reconhecimento indisponível neste navegador. Use Chrome ou Edge, ou configure transcrição no provedor de IA.", "error");
      else microphoneError(error);
    }
  }
  talk.addEventListener("click", () => startVoice(true));
  dictate.addEventListener("click", () => startVoice(false));
  testVoice.addEventListener("click", () => { if (!("speechSynthesis" in window)) { voiceStatus("Este navegador não oferece reprodução de voz.", "error"); return; } voiceStatus("Testando saída de voz. Confira o volume do aparelho."); speak("Olá, Diretor. O sistema de voz está funcionando.", true); });
  window.addEventListener("pagehide", () => { stopListening(true); releaseStream(); });
  if ("speechSynthesis" in window) { voices(); window.speechSynthesis.addEventListener("voiceschanged", voices); }
  else { toggle.disabled = true; voiceSelect.disabled = true; }
  toggle.addEventListener("change", () => { if (!toggle.checked && "speechSynthesis" in window) window.speechSynthesis.cancel(); });
  function tick() { $("#clock").textContent = new Intl.DateTimeFormat("pt-BR", {hour: "2-digit", minute: "2-digit", second: "2-digit"}).format(new Date()); }
  tick(); setInterval(tick, 1000);
})();
