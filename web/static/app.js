(() => {
  "use strict";
  const $ = (selector) => document.querySelector(selector);
  const form = $("#chat-form"), input = $("#prompt"), send = $("#send"), messages = $("#messages");
  const state = $("#state"), orb = $(".orb"), dictate = $("#dictate"), toggle = $("#speech-toggle");
  const voiceSelect = $("#voice-select"), newChat = $("#new-chat"), mobileNewChat = $("#mobile-new-chat"), logout = $("#logout");
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  let history = [], busy = false, listening = false, recognition = null;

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
    messages.scrollTop = messages.scrollHeight;
  }
  function resetInputHeight() {
    input.style.height = "auto";
    input.style.height = `${Math.min(input.scrollHeight, 120)}px`;
  }
  function setBusy(value) {
    busy = value; send.disabled = value; newChat.disabled = value; mobileNewChat.disabled = value; input.disabled = value;
    dictate.disabled = value || !("SpeechRecognition" in window || "webkitSpeechRecognition" in window);
  }
  function voices() {
    if (!("speechSynthesis" in window)) { toggle.disabled = true; voiceSelect.disabled = true; return; }
    const selected = voiceSelect.value;
    const available = window.speechSynthesis.getVoices().filter(v => /^pt(-|_)BR/i.test(v.lang));
    voiceSelect.replaceChildren(new Option("Padrão do dispositivo", ""));
    available.forEach((v) => voiceSelect.add(new Option(v.name, v.voiceURI)));
    if (available.some((v) => v.voiceURI === selected)) voiceSelect.value = selected;
  }
  function speak(text) {
    if (!toggle.checked || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "pt-BR";
    const voice = window.speechSynthesis.getVoices().find(v => v.voiceURI === voiceSelect.value);
    if (voice) utterance.voice = voice;
    window.speechSynthesis.speak(utterance);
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
    if (listening && recognition) {
      recognition.stop();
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
    if (listening && recognition) recognition.stop();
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
    try { await post("/api/logout", {}); window.location.assign("/login"); }
    catch (_) { status("NÃO FOI POSSÍVEL SAIR — VERIFIQUE A CONEXÃO"); }
  });
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (Recognition) {
    recognition = new Recognition(); recognition.lang = "pt-BR"; recognition.interimResults = false; recognition.continuous = false;
    dictate.addEventListener("click", () => {
      if (busy) return;
      if (listening) { recognition.stop(); return; }
      try { recognition.start(); } catch (_) { status("NÃO FOI POSSÍVEL INICIAR O MICROFONE"); }
    });
    recognition.onstart = () => { listening = true; dictate.classList.add("active"); dictate.setAttribute("aria-label", "Parar ditado"); status("OUVINDO — FALE SUA MENSAGEM", "listening"); };
    recognition.onresult = (event) => {
      const text = Array.from(event.results).slice(event.resultIndex).filter(result => result.isFinal).map(result => result[0].transcript).join(" ").trim();
      if (text) { input.value = [input.value.trim(), text].filter(Boolean).join(" ").slice(0, 4000); resetInputHeight(); input.focus(); }
      status("DITADO CONCLUÍDO — REVISE ANTES DE ENVIAR");
    };
    recognition.onerror = () => status("MICROFONE INDISPONÍVEL — VERIFIQUE A PERMISSÃO");
    recognition.onend = () => { listening = false; dictate.classList.remove("active"); dictate.setAttribute("aria-label", "Ditar mensagem"); if (state.textContent.startsWith("OUVINDO")) status("DITADO ENCERRADO"); };
  } else { dictate.disabled = true; dictate.title = "Ditado não suportado neste navegador"; }
  if ("speechSynthesis" in window) { voices(); window.speechSynthesis.addEventListener("voiceschanged", voices); }
  else { toggle.disabled = true; voiceSelect.disabled = true; }
  toggle.addEventListener("change", () => { if (!toggle.checked && "speechSynthesis" in window) window.speechSynthesis.cancel(); });
  function tick() { $("#clock").textContent = new Intl.DateTimeFormat("pt-BR", {hour: "2-digit", minute: "2-digit", second: "2-digit"}).format(new Date()); }
  tick(); setInterval(tick, 1000);
})();
