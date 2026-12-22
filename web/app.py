"""JARVIS web: conversa sem automação local e com acesso protegido por senha."""
from __future__ import annotations

import hmac
import logging
import os
import secrets
import threading
import time
from collections import deque
from dataclasses import replace
from datetime import timedelta

from flask import Flask, abort, jsonify, redirect, render_template, request, session, url_for
import openai
import requests

from ai.engine import AIEngine
from core.services.settings import Settings


class FailureLimiter:
    """Limite global por processo para uma instância pequena, não substitui WAF."""
    def __init__(self, limit: int, window: int):
        self.limit = limit
        self.window = window
        self.events = deque()
        self.lock = threading.Lock()

    def acquire(self) -> bool:
        now = time.monotonic()
        with self.lock:
            while self.events and self.events[0] <= now - self.window:
                self.events.popleft()
            if len(self.events) >= self.limit:
                return False
            self.events.append(now)
            return True


def _same(left: str, right: str) -> bool:
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


def _provider_error(exc: Exception) -> tuple[str, str]:
    """Mensagens sem conteúdo da exceção, prompt, credenciais ou URL do provedor."""
    if isinstance(exc, openai.APITimeoutError) or isinstance(exc, requests.Timeout):
        return "provider_timeout", "A IA demorou para responder. Tente novamente em instantes."
    if isinstance(exc, (openai.AuthenticationError, openai.PermissionDeniedError)):
        return "provider_auth", "A IA recusou a autenticação ou permissão. Verifique a chave do provedor no Render."
    if isinstance(exc, openai.RateLimitError):
        return "provider_limit", "O provedor atingiu um limite de uso. Aguarde e confira os limites do seu plano."
    if isinstance(exc, (openai.NotFoundError, openai.BadRequestError)):
        return "provider_request", "O provedor recusou a solicitação. Confira o modelo configurado e sua disponibilidade."
    if isinstance(exc, (openai.APIConnectionError, requests.ConnectionError)):
        return "provider_connection", "Não foi possível conectar ao provedor de IA. Tente novamente mais tarde."
    if isinstance(exc, openai.APIStatusError):
        return "provider_unavailable", "O provedor de IA está indisponível ou recusou a solicitação. Tente novamente."
    return "provider_error", "Não foi possível obter uma resposta da IA. Confira a configuração e tente novamente."


def _web_settings() -> Settings:
    settings = Settings.from_environment()
    # Maior margem apenas na versão web; respeita configuração explícita.
    if not os.getenv("OPENAI_TIMEOUT", "").strip():
        settings = replace(settings, openai_timeout=45.0)
    return settings


def _configuration_status() -> dict[str, str | bool]:
    settings = _web_settings()
    if settings.ai_enabled:
        return {"configured": True, "transcription_available": settings.ai_provider in {"groq", "openai"}, "message": "IA configurada; conexão ainda não verificada."}
    requested = os.getenv("AI_PROVIDER", "groq").strip().lower()
    if requested == "groq":
        message = "IA não configurada: adicione GROQ_API_KEY nas variáveis do Render."
    elif requested == "openai":
        message = "IA não configurada: confira OPENAI_API_KEY e a autorização de uso pago."
    else:
        message = "IA desativada ou configuração inválida: confira AI_PROVIDER no Render."
    return {"configured": False, "transcription_available": False, "message": message}


def create_app(config_override: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("JARVIS_SESSION_SECRET", ""),
        WEB_PASSWORD=os.getenv("JARVIS_WEB_PASSWORD", ""),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("JARVIS_INSECURE_LOCAL") != "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        MAX_CONTENT_LENGTH=2 * 1024 * 1024 + 64 * 1024,
    )
    if config_override:
        app.config.update(config_override)
    if len(app.config["SECRET_KEY"]) < 32:
        raise RuntimeError("Defina JARVIS_SESSION_SECRET com pelo menos 32 caracteres aleatórios.")
    if len(app.config["WEB_PASSWORD"]) < 12:
        raise RuntimeError("Defina JARVIS_WEB_PASSWORD com pelo menos 12 caracteres.")

    login_limiter = FailureLimiter(10, 10 * 60)
    chat_limiter = FailureLimiter(30, 60)
    audio_limiter = FailureLimiter(15, 60)

    @app.after_request
    def secure_headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
            "connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        )
        response.headers["Permissions-Policy"] = "microphone=(self), camera=(), geolocation=()"
        return response

    def csrf_token():
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(32)
        return session["csrf"]

    def check_csrf():
        candidate = request.headers.get("X-CSRF-Token", "") or request.form.get("csrf", "")
        expected = session.get("csrf", "")
        if not isinstance(candidate, str) or not expected or not _same(candidate, expected):
            abort(403)

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        error = ""
        if request.method == "POST":
            check_csrf()
            if not login_limiter.acquire():
                return render_template("login.html", csrf=csrf_token(), error="Muitas tentativas. Aguarde alguns minutos."), 429
            entered = request.form.get("password", "")
            if _same(entered, app.config["WEB_PASSWORD"]):
                session.clear()
                session.permanent = True
                session["authenticated"] = True
                return redirect(url_for("index"))
            error = "Senha incorreta."
        return render_template("login.html", csrf=csrf_token(), error=error)

    @app.get("/")
    def index():
        if not session.get("authenticated"):
            return redirect(url_for("login"))
        return render_template("index.html", csrf=csrf_token())

    @app.get("/api/status")
    def provider_status():
        if not session.get("authenticated"):
            return jsonify(error="Sessão encerrada. Entre novamente."), 401
        return jsonify(_configuration_status())

    @app.errorhandler(413)
    def request_too_large(_error):
        if request.path == "/api/transcribe":
            return jsonify(error="Áudio muito grande. Grave uma fala mais curta.", code="audio_too_large"), 413
        if request.path.startswith("/api/"):
            return jsonify(error="A conversa está longa demais. Inicie uma nova conversa e tente novamente.", code="request_too_large"), 413
        return "Solicitação muito grande.", 413

    @app.post("/api/logout")
    def logout():
        if not session.get("authenticated"):
            return jsonify(error="Sessão encerrada."), 401
        check_csrf()
        session.clear()
        return jsonify(ok=True)

    @app.post("/api/chat")
    def chat():
        if not session.get("authenticated"):
            return jsonify(error="Sessão encerrada. Entre novamente."), 401
        check_csrf()
        if not chat_limiter.acquire():
            return jsonify(error="Muitas mensagens em sequência. Aguarde um minuto."), 429
        if request.content_length is not None and request.content_length > 80 * 1024:
            return jsonify(error="A conversa está longa demais. Inicie uma nova conversa e tente novamente.", code="request_too_large"), 413
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(error="Mensagem inválida."), 400
        prompt = payload.get("message")
        history = payload.get("history", [])
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 4000:
            return jsonify(error="Digite uma mensagem de até 4.000 caracteres."), 400
        if not isinstance(history, list) or len(history) > 20:
            return jsonify(error="Histórico inválido."), 400
        sanitized = []
        for item in history:
            if not isinstance(item, dict) or item.get("role") not in ("user", "assistant"):
                return jsonify(error="Histórico inválido."), 400
            content = item.get("content")
            if not isinstance(content, str) or not content.strip() or len(content) > 6000:
                return jsonify(error="Histórico inválido."), 400
            sanitized.append({"role": item["role"], "content": content})
        sanitized.append({"role": "user", "content": prompt.strip()})
        engine = None
        try:
            settings = _web_settings()
            # Esta versão não possui ferramentas e não controla o computador.
            settings = replace(settings, ai_system_prompt=(
                "Você é JARVIS, assistente pessoal acessado por um site. Responda em português brasileiro. "
                "Nesta versão web você não tem acesso ao computador do usuário, arquivos, navegador ou ferramentas, "
                "e não pode executar ações. Não diga que executou ações. Seja claro, educado e objetivo em perguntas simples; "
                "detalhe quando o usuário pedir ou quando a complexidade exigir. "
                "Se faltar informação para uma decisão, identifique hipóteses e pergunte."
            ))
            engine = AIEngine(settings, logging.getLogger("jarvis.web"))
            if not engine.available:
                return jsonify(error=_configuration_status()["message"], code="provider_not_configured"), 503
            answer = engine.ask(prompt.strip(), conversation_history=sanitized, raise_errors=True)
            if not answer:
                return jsonify(error="O provedor não respondeu. Verifique configuração e disponibilidade."), 502
            return jsonify(answer=answer)
        except Exception as exc:
            app.logger.warning("Falha ao processar consulta de IA (%s).", type(exc).__name__)
            code, message = _provider_error(exc)
            return jsonify(error=message, code=code), 502
        finally:
            if engine:
                engine.close()

    @app.post("/api/transcribe")
    def transcribe():
        if not session.get("authenticated"):
            return jsonify(error="Sessão encerrada. Entre novamente."), 401
        check_csrf()
        if not audio_limiter.acquire():
            return jsonify(error="Muitos áudios em sequência. Aguarde um minuto."), 429
        audio_file = request.files.get("audio")
        formats = {"audio/webm": "fala.webm", "audio/ogg": "fala.ogg", "audio/mp4": "fala.mp4", "audio/wav": "fala.wav", "audio/x-wav": "fala.wav", "audio/mpeg": "fala.mp3"}
        if audio_file is None or audio_file.mimetype not in formats:
            return jsonify(error="Formato de áudio não suportado. Tente outro navegador.", code="audio_format"), 400
        data = audio_file.stream.read(2 * 1024 * 1024 + 1)
        if not data:
            return jsonify(error="Nenhum áudio foi gravado. Tente novamente.", code="audio_empty"), 400
        if len(data) > 2 * 1024 * 1024:
            return jsonify(error="Áudio muito grande. Grave uma fala mais curta.", code="audio_too_large"), 413
        engine = None
        try:
            settings = _web_settings()
            if settings.ai_provider not in {"groq", "openai"} or not settings.ai_enabled:
                return jsonify(error="Transcrição online indisponível. Configure Groq ou OpenAI no Render, ou use o ditado do navegador.", code="transcription_not_configured"), 503
            engine = AIEngine(settings, logging.getLogger("jarvis.web"))
            result = engine.transcribe_audio(data, filename=formats[audio_file.mimetype], raise_errors=True)
            if not result:
                return jsonify(error="Não foi possível reconhecer a fala. Tente novamente mais perto do microfone.", code="empty_transcription"), 422
            return jsonify(text=result[:4000])
        except Exception as exc:
            app.logger.warning("Falha ao transcrever áudio (%s).", type(exc).__name__)
            code, message = _provider_error(exc)
            return jsonify(error=message, code=code), 502
        finally:
            if engine:
                engine.close()

    return app


# Gunicorn importa este objeto. Falha fechada se faltar configuração de acesso.
app = create_app()
