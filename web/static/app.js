(() => {
  "use strict";
  const $ = (selector) => document.querySelector(selector);
  const form = $("#chat-form"), input = $("#prompt"), send = $("#send"), messages = $("#messages");
  const state = $("#state"), orb = $(".orb"), dictate = $("#dictate"), toggle = $("#speech-toggle");
  const voiceSelect = $("#voice-select"), newChat = $("#new-chat"), mobileNewChat = $("#mobile-new-chat"), logout = $("#logout");
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  const talk = $("#talk"), feedback = $("#voice-feedback"), mode = $("#recognition-mode"), testVoice = $("#test-voice");
  const continuousButton = $("#continuous-voice"), interrupt = $("#interrupt-voice");
  const rate = $("#voice-rate"), rateValue = $("#voice-rate-value");
  const saveHistory = $("#save-history"), memoryText = $("#memory-text"), storageFeedback = $("#storage-feedback"), sessionNote = $("#session-note");
  const STORAGE = {enabled: "jarvis.web.history.enabled", history: "jarvis.web.history.v1", memory: "jarvis.web.preferences.v1", voice: "jarvis.web.voice.v1", rate: "jarvis.web.rate.v1"};
  let savedMemory = "", storedVoice = "";
  function storageGet(key) { try { return window.localStorage.getItem(key); } catch (_) { return null; } }
  function storageSet(key, value) { try { window.localStorage.setItem(key, value); return true; } catch (_) { return false; } }
  function storageRemove(key) { try { window.localStorage.removeItem(key); return true; } catch (_) { return false; } }
  function storageMessage(message) { storageFeedback.textContent = message; }
  function storeHistory() {
    if (!saveHistory.checked) return;
    if (!storageSet(STORAGE.history, JSON.stringify(history.slice(-20)))) storageMessage("Não foi possível salvar a conversa neste navegador.");
  }
  const micState = $("#mic-state"), micLabel = $("#mic-state span");
  function showMicrophone(active) {
    micState.classList.toggle("active", active);
    micLabel.textContent = active ? "MICROFONE ATIVO" : "MICROFONE INATIVO";
  }
  let continuous = false, resumeTimer = null, speaking = false, speechGeneration = 0, listeningSince = 0, rapidEnds = 0;
  let history = [], busy = false, listening = false, recognition = null, recorder = null, stream = null;
  let voiceAuto = false, voiceText = "", voiceFailed = false, recordingTimer = null, providerAvailable = false, starting = false;
  function voiceStatus(text, kind = "") { feedback.textContent = text; feedback.className = `voice-feedback ${kind}`; }
  function releaseStream() { if (stream) { stream.getTracks().forEach(track => track.stop()); showMicrophone(false); } stream = null; clearTimeout(recordingTimer); }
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
    orb.classList.toggle("is-speaking", mode === "speaking");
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
    dictate.disabled = value || continuous; talk.disabled = value || continuous; continuousButton.disabled = value && !continuous;
  }
  function voices() {
    if (!("speechSynthesis" in window)) { toggle.disabled = true; voiceSelect.disabled = true; return; }
    const selected = voiceSelect.value || storedVoice;
    const available = window.speechSynthesis.getVoices().filter(v => /^pt(-|_)BR/i.test(v.lang));
    voiceSelect.replaceChildren(new Option("Padrão do dispositivo", ""));
    available.forEach((v) => voiceSelect.add(new Option(v.name, v.voiceURI)));
    if (available.some((v) => v.voiceURI === selected)) voiceSelect.value = selected;
  }
  // Somente a versão falada é simplificada; a resposta na conversa permanece intacta.
  function speechText(text) {
    return String(text)
      .replace(/```[\s\S]*?```/g, " Trecho de código exibido na tela. ")
      .replace(/`([^`]+)`/g, "$1")
      .replace(/!\[([^\]]*)\]\([^)]*\)/g, "$1")
      .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
      .replace(/https?:\/\/[^\s]+/g, " link disponível na tela ")
      .replace(/(^|\n)\s{0,3}#{1,6}\s*/g, "$1")
      .replace(/(^|\n)\s*(?:[-+*]\s+|\d+[.)]\s+)/g, "$1")
      .replace(/(\d)\s*\*\s*(?=\d)/g, "$1 vezes ")
      .replace(/[*_~#>|\\]/g, "")
      .replace(/[\p{Extended_Pictographic}\uFE0F\u200D]/gu, "")
      .replace(/\s+/g, " ").trim();
  }
  function speak(text, force = false) {
    if ((!force && !toggle.checked) || !("speechSynthesis" in window)) return false;
    // Nunca reproduzir uma amostra sobre uma gravação: isso poderia transcrever a própria voz.
    if (listening || starting) {
      if (continuous && recognition && !recorder) {
        voiceFailed = true;
        try { recognition.abort(); } catch (_) { voiceFailed = false; voiceStatus("Pare a escuta antes de testar a voz.", "error"); return false; }
      } else { voiceStatus("Encerre a gravação antes de reproduzir a voz.", "error"); return false; }
    }
    const generation = ++speechGeneration; speaking = true;
    window.speechSynthesis.cancel();
    const cleaned = speechText(text);
    if (!cleaned) { speaking = false; scheduleContinuous(); return false; }
    status("JARVIS ESTÁ FALANDO", "speaking");
    const utterance = new SpeechSynthesisUtterance(cleaned);
    utterance.lang = "pt-BR";
    utterance.rate = Math.max(0.9, Math.min(1.4, Number(rate.value) || 1.18));
    interrupt.hidden = false;
    const voice = window.speechSynthesis.getVoices().find(v => v.voiceURI === voiceSelect.value);
    if (voice) utterance.voice = voice;
    const finished = (failed = false) => {
      if (generation !== speechGeneration) return;
      speaking = false; interrupt.hidden = true;
      if (!busy) status(continuous ? "AGUARDANDO SUA FALA" : "PRONTO PARA CONVERSAR");
      if (failed) voiceStatus("Não foi possível reproduzir a voz. Verifique o volume e toque em Ouvir resposta.", "error");
      scheduleContinuous();
    };
    let boundaryTimer;
    utterance.onboundary = () => { orb.classList.add("boundary"); clearTimeout(boundaryTimer); boundaryTimer = setTimeout(() => orb.classList.remove("boundary"), 160); };
    utterance.onend = () => { clearTimeout(boundaryTimer); orb.classList.remove("boundary"); finished(); };
    utterance.onerror = () => { clearTimeout(boundaryTimer); orb.classList.remove("boundary"); finished(true); };
    try { window.speechSynthesis.speak(utterance); return true; }
    catch (_) { finished(true); return false; }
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
    const past = history.slice(savedMemory ? -19 : -20).map(item => ({role: item.role, content: Array.from(item.content).slice(0, 6000).join("")}));
    if (savedMemory) past.unshift({role: "user", content: `Preferências pessoais fornecidas pelo usuário para esta conversa: ${savedMemory}`});
    // Evita exceder o limite de corpo do servidor com texto UTF-8 extenso.
    while (past.length > (savedMemory ? 1 : 0) && new Blob([JSON.stringify({ message: prompt, history: past })]).size > 60000) past.splice(savedMemory ? 1 : 0, 1);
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
      history = history.slice(-20); storeHistory();
      status("RESPOSTA CONCLUÍDA");
      try { speak(data.answer); } catch (_) { status("RESPOSTA RECEBIDA — VOZ INDISPONÍVEL"); }
    } catch (error) {
      appendMessage("assistant", error.name === "AbortError" ? "A resposta demorou demais. Tente novamente." : (error.message || "Não foi possível conectar ao serviço."));
      status("VERIFIQUE A CONEXÃO");
      // A fala não respondida volta ao campo para o usuário tentar novamente.
      input.value = prompt; resetInputHeight();
      if (continuous) stopContinuous("Conversa contínua pausada após erro. Revise a mensagem e tente novamente.");
    } finally { setBusy(false); input.focus(); scheduleContinuous(); }
  });
  input.addEventListener("input", resetInputHeight);
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) { event.preventDefault(); form.requestSubmit(); }
  });
  function resetConversation() {
    if (busy) return;
    if (history.length && !window.confirm("Iniciar uma nova conversa? O histórico atual será apagado desta página.")) return;
    stopContinuous(); stopListening(true);
    if ("speechSynthesis" in window) { ++speechGeneration; speaking = false; interrupt.hidden = true; window.speechSynthesis.cancel(); }
    history = []; storeHistory(); messages.replaceChildren();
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
    stopContinuous(); stopListening(true);
    try { await post("/api/logout", {}); window.location.assign("/login"); }
    catch (_) { status("NÃO FOI POSSÍVEL SAIR — VERIFIQUE A CONEXÃO"); }
  });
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  function stopContinuous(message = "Conversa contínua desligada. O microfone foi interrompido.") {
    const wasContinuous = continuous; continuous = false; clearTimeout(resumeTimer);
    continuousButton.textContent = "INICIAR CONVERSA CONTÍNUA"; continuousButton.classList.remove("active");
    continuousButton.setAttribute("aria-pressed", "false");
    dictate.disabled = busy; talk.disabled = busy; continuousButton.disabled = busy;
    if (wasContinuous) {
      voiceFailed = true;
      if (recognition && (listening || starting)) { try { recognition.abort(); } catch (_) {} }
      voiceStatus(message); status("CONVERSA CONTÍNUA DESLIGADA");
    }
  }
  function scheduleContinuous() {
    clearTimeout(resumeTimer);
    if (!continuous || busy || speaking || listening || starting) return;
    resumeTimer = setTimeout(() => {
      if (!continuous || busy || speaking || listening || starting) return;
      voiceAuto = true; voiceText = ""; voiceFailed = false; starting = true;
      try { recognition.start(); }
      catch (_) { starting = false; stopContinuous("Não foi possível reiniciar a escuta. Confira o microfone e tente novamente."); }
    }, 600);
  }
  function startContinuous() {
    if (busy || listening || starting) { voiceStatus("Encerre a gravação atual antes de iniciar a conversa contínua.", "error"); return; }
    if (!Recognition) { voiceStatus("Conversa contínua indisponível neste navegador. Tente Chrome no computador; o modo provedor é apenas por gravação.", "error"); return; }
    if (input.value.trim()) { voiceStatus("Envie ou apague o texto do campo antes de iniciar a conversa contínua.", "error"); return; }
    rapidEnds = 0; continuous = true; continuousButton.textContent = "■ PARAR CONVERSA CONTÍNUA"; continuousButton.classList.add("active"); continuousButton.setAttribute("aria-pressed", "true");
    dictate.disabled = true; talk.disabled = true; toggle.checked = true;
    voiceStatus("Conversa contínua ativada. O navegador usará o microfone e poderá enviar áudio ao serviço de reconhecimento.");
    // Inicia dentro do clique para respeitar políticas de permissão dos navegadores.
    voiceAuto = true; voiceText = ""; voiceFailed = false; starting = true;
    try { recognition.start(); } catch (_) { starting = false; stopContinuous("A inicialização automática foi bloqueada. Clique em INICIAR CONVERSA CONTÍNUA e permita o microfone."); }
  }
  continuousButton.addEventListener("click", () => {
    if (continuous) stopContinuous(); else startContinuous();
  });
  function finishVoice(text) {
    listening = false; starting = false; talk.classList.remove("active"); dictate.classList.remove("active");
    talk.textContent = "🎙 FALAR"; releaseStream(); recorder = null;
    if (voiceFailed) return;
    text = (text || "").trim();
    if (continuous && !text) {
      rapidEnds = Date.now() - listeningSince < 2000 ? rapidEnds + 1 : 0;
      if (rapidEnds >= 3) { stopContinuous("O navegador encerrou a escuta repetidamente. Verifique o microfone e tente novamente."); return; }
      voiceStatus("Conversa contínua ativa. Aguardando sua fala; use PARAR para desligar."); scheduleContinuous(); return;
    }
    rapidEnds = 0;
    if (!text) { voiceStatus("Nenhuma fala reconhecida. Verifique o microfone e tente novamente.", "error"); status("NENHUMA FALA RECONHECIDA"); return; }
    const hadDraft = !!input.value.trim();
    if (continuous && hadDraft) stopContinuous("Conversa contínua pausada para preservar seu texto. Revise antes de enviar.");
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
    activeRecorder.start(); showMicrophone(true); listening = true; starting = false;
    voiceStatus("Gravando. Toque novamente no botão para parar e enviar o áudio; limite de 30 segundos."); status("OUVINDO — FALE SUA MENSAGEM", "listening");
    recordingTimer = setTimeout(() => { if (activeRecorder.state === "recording") activeRecorder.stop(); }, 30000);
  }
  if (Recognition) {
    recognition = new Recognition(); recognition.lang = "pt-BR"; recognition.interimResults = false; recognition.continuous = false;
    recognition.onstart = () => { if (voiceFailed) { try { recognition.abort(); } catch (_) {} return; } listening = true; starting = false; listeningSince = Date.now(); showMicrophone(true); status("OUVINDO — FALE SUA MENSAGEM", "listening"); voiceStatus(continuous ? "Conversa contínua ativa: estou ouvindo. O áudio pode ser enviado ao serviço do navegador." : "Ouvindo pelo navegador. Fale sua mensagem."); };
    recognition.onresult = e => { voiceText += Array.from(e.results).slice(e.resultIndex).filter(r => r.isFinal).map(r => r[0].transcript).join(" "); };
    recognition.onerror = e => { if (voiceFailed) return; if (continuous && e.error === "no-speech") return; if (continuous) stopContinuous(); voiceFailed = true; voiceStatus(e.error === "not-allowed" || e.error === "service-not-allowed" ? "Microfone ou início automático bloqueado. Permita o microfone e clique em INICIAR CONVERSA CONTÍNUA. Se persistir, verifique as permissões do navegador." : `Reconhecimento do navegador falhou (${e.error || "erro"}). Tente o provedor de IA.`, "error"); status("FALHA NO RECONHECIMENTO"); };
    recognition.onend = () => { showMicrophone(false); if (continuous && !voiceText && !voiceFailed) status("AGUARDANDO SUA FALA"); finishVoice(voiceText); };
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
  interrupt.addEventListener("click", () => {
    if (!speaking) return;
    ++speechGeneration; speaking = false; interrupt.hidden = true; orb.classList.remove("boundary");
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    status(continuous ? "AGUARDANDO SUA FALA" : "FALA INTERROMPIDA");
    voiceStatus(continuous ? "Fala interrompida. Pode falar novamente." : "Fala interrompida.");
    scheduleContinuous();
  });
  voiceSelect.addEventListener("change", () => { storedVoice = voiceSelect.value; storageSet(STORAGE.voice, storedVoice); });
  rate.addEventListener("input", () => { rateValue.textContent = `${Number(rate.value).toFixed(2).replace(".", ",")}×`; storageSet(STORAGE.rate, rate.value); });
  saveHistory.addEventListener("change", () => {
    if (saveHistory.checked) {
      if (!storageSet(STORAGE.enabled, "yes")) { saveHistory.checked = false; storageMessage("O armazenamento do navegador está indisponível."); return; }
      storeHistory(); sessionNote.textContent = "SALVA NESTE NAVEGADOR"; storageMessage("Conversa atual será salva neste navegador.");
    } else {
      const removed = storageRemove(STORAGE.enabled) && storageRemove(STORAGE.history);
      sessionNote.textContent = "SESSÃO TEMPORÁRIA";
      storageMessage(removed ? "Cópia salva apagada; a conversa atual continua nesta aba." : "Não foi possível apagar a cópia salva. Verifique os dados do navegador.");
    }
  });
  $("#clear-history").addEventListener("click", () => {
    if (busy) { storageMessage("Aguarde a resposta antes de apagar a conversa."); return; }
    if (!window.confirm("Apagar a conversa atual e a cópia salva neste navegador?")) return;
    stopContinuous(); stopListening(true);
    if ("speechSynthesis" in window) { ++speechGeneration; speaking = false; interrupt.hidden = true; window.speechSynthesis.cancel(); }
    history = []; messages.replaceChildren(); appendMessage("assistant", "Conversa apagada. Como posso ajudar, Diretor?");
    input.value = ""; resetInputHeight(); status("PRONTO PARA CONVERSAR");
    storageMessage(storageRemove(STORAGE.history) ? "Conversa atual e cópia salva apagadas." : "Conversa atual apagada, mas não foi possível apagar a cópia salva.");
  });
  $("#save-memory").addEventListener("click", () => {
    const value = memoryText.value.trim().slice(0, 1500);
    if (!value) { storageMessage("Escreva uma preferência ou use Apagar preferências."); return; }
    if (storageSet(STORAGE.memory, value)) { savedMemory = value; storageMessage("Preferências salvas. Elas serão enviadas ao provedor em cada mensagem."); }
    else storageMessage("Não foi possível salvar as preferências neste navegador.");
  });
  $("#clear-memory").addEventListener("click", () => {
    if (storageRemove(STORAGE.memory)) { savedMemory = ""; memoryText.value = ""; storageMessage("Preferências apagadas neste navegador."); }
    else storageMessage("Não foi possível apagar as preferências. Verifique os dados do navegador.");
  });
  testVoice.addEventListener("click", () => { if (!("speechSynthesis" in window)) { voiceStatus("Este navegador não oferece reprodução de voz.", "error"); return; } voiceStatus("Testando saída de voz. Confira o volume do aparelho."); speak("Olá, Diretor. O sistema de voz está funcionando.", true); });
  window.addEventListener("pagehide", () => {
    stopContinuous(); stopListening(true); releaseStream();
    if ("speechSynthesis" in window) { ++speechGeneration; speaking = false; interrupt.hidden = true; window.speechSynthesis.cancel(); }
  });
  if ("speechSynthesis" in window) { voices(); window.speechSynthesis.addEventListener("voiceschanged", voices); }
  else { toggle.disabled = true; voiceSelect.disabled = true; }
  toggle.addEventListener("change", () => { if (!toggle.checked && "speechSynthesis" in window) { ++speechGeneration; speaking = false; interrupt.hidden = true; window.speechSynthesis.cancel(); scheduleContinuous(); } });
  function tick() { $("#clock").textContent = new Intl.DateTimeFormat("pt-BR", {hour: "2-digit", minute: "2-digit", second: "2-digit"}).format(new Date()); }
  tick(); setInterval(tick, 1000);
  storedVoice = storageGet(STORAGE.voice) || ""; voices();
  const savedRate = Number(storageGet(STORAGE.rate));
  if (savedRate >= 0.9 && savedRate <= 1.4) rate.value = String(savedRate);
  rateValue.textContent = `${(Number(rate.value) || 1.18).toFixed(2).replace(".", ",")}×`;
  savedMemory = (storageGet(STORAGE.memory) || "").slice(0, 1500); memoryText.value = savedMemory;
  saveHistory.checked = storageGet(STORAGE.enabled) === "yes";
  if (saveHistory.checked) {
    sessionNote.textContent = "SALVA NESTE NAVEGADOR";
    try {
      const saved = JSON.parse(storageGet(STORAGE.history) || "[]");
      if (Array.isArray(saved)) history = saved.filter(item => item && ["user", "assistant"].includes(item.role) && typeof item.content === "string" && item.content.trim() && item.content.length <= 6000).slice(-20);
      if (history.length) { messages.replaceChildren(); history.forEach(item => appendMessage(item.role, item.content)); }
    } catch (_) { storageMessage("Não foi possível restaurar a conversa salva."); }
  }
  // O usuário solicitou início automático; o navegador pode exigir permissão ou clique.
  startContinuous();
})();
