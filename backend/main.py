import base64
import os
import time
from collections import defaultdict, deque
from typing import Literal

import edge_tts
import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field

NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "").strip()
NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b").strip()
NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
COACH_VOICE = "de-DE-KatjaNeural"

app = FastAPI(title="Saitenwerk AI Coach API", version="1.2.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["POST", "GET"], allow_headers=["Content-Type"])
_requests = defaultdict(deque)
WINDOW_SECONDS = 60
MAX_REQUESTS_PER_WINDOW = 12
MAX_MESSAGE_CHARS = 6000

class ChatMessage(BaseModel):
    role: Literal["user", "assistant"] = "user"
    content: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)

class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=16)
    exercise_context: str = Field(default="", max_length=3000)

class SpeechRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1800)

def enforce_rate_limit(request: Request) -> None:
    now = time.monotonic()
    client_ip = request.client.host if request.client else "unknown"
    bucket = _requests[client_ip]
    while bucket and now - bucket[0] > WINDOW_SECONDS:
        bucket.popleft()
    if len(bucket) >= MAX_REQUESTS_PER_WINDOW:
        raise HTTPException(status_code=429, detail="Zu viele Anfragen. Bitte kurz warten.")
    bucket.append(now)

@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "saitenwerk-ai-coach",
        "provider": "nvidia" if NVIDIA_API_KEY else ("groq" if GROQ_API_KEY else "unconfigured"),
        "model": NVIDIA_MODEL if NVIDIA_API_KEY else GROQ_MODEL,
        "fallback": "groq" if NVIDIA_API_KEY and GROQ_API_KEY else None,
        "speech": COACH_VOICE,
    }


@app.post("/v1/chat")
async def chat(payload: ChatRequest, request: Request):
    if not NVIDIA_API_KEY and not GROQ_API_KEY:
        raise HTTPException(status_code=503, detail="Kein KI-Anbieter ist im Backend konfiguriert.")
    enforce_rate_limit(request)
    system = (
        "Du bist die Saitenwerk-Gitarrenlehrerin. Antworte auf Deutsch, freundlich, "
        "präzise und didaktisch. Erkläre Gitarrentechnik in kleinen, umsetzbaren Schritten. "
        "Erfinde keine Beobachtungen über Hände oder Spiel, die dir nicht übermittelt wurden. "
        "Wenn Informationen fehlen, frage gezielt nach. Bevorzuge korrekte Haltung, "
        "entspanntes Spielen und musikalisches Verständnis. Halte Antworten normalerweise "
        "kurz und passend für einen Smartphone-Bildschirm. Formuliere natürlich und gut vorlesbar, "
        "meist in zwei bis vier kurzen Sätzen. Vermeide Tabellen, Markdown-Zeichen und lange Listen."
    )
    if payload.exercise_context.strip():
        system += "\\nAktueller Lernkontext der App:\\n" + payload.exercise_context.strip()
    messages = [{"role": "system", "content": system}]
    messages.extend({"role": m.role, "content": m.content} for m in payload.messages)

    providers = []
    if NVIDIA_API_KEY:
        providers.append(("nvidia", NVIDIA_URL, NVIDIA_API_KEY, NVIDIA_MODEL))
    if GROQ_API_KEY:
        providers.append(("groq", GROQ_URL, GROQ_API_KEY, GROQ_MODEL))

    last_error = None
    async with httpx.AsyncClient(timeout=35.0) as client:
        for provider, endpoint, api_key, model in providers:
            try:
                response = await client.post(
                    endpoint,
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                    json={
                        "model": model,
                        "messages": messages,
                        "temperature": 0.65,
                        "max_tokens": 700,
                        "stream": False,
                    },
                )
                if response.status_code >= 400:
                    last_error = f"{provider} returned HTTP {response.status_code}"
                    # Try the free fallback for rate limits, temporary failures or model availability.
                    if response.status_code in (401, 403):
                        break
                    continue
                data = response.json()
                choice = data.get("choices", [{}])[0]
                message = choice.get("message", {})
                answer = message.get("content", "")
                if isinstance(answer, list):
                    answer = "".join(
                        part.get("text", "") for part in answer if isinstance(part, dict)
                    )
                answer = str(answer or "").strip()
                if not answer:
                    last_error = f"{provider} returned an empty answer"
                    continue
                return {"answer": answer, "model": model, "provider": provider}
            except httpx.TimeoutException:
                last_error = f"{provider} timed out"
                continue
            except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
                last_error = f"{provider} request failed"
                continue

    if last_error and "HTTP 401" in last_error or last_error and "HTTP 403" in last_error:
        raise HTTPException(status_code=503, detail="Die NVIDIA-/KI-Anmeldung wurde abgelehnt. Bitte Backend-Schlüssel und Modellzugriff prüfen.")
    raise HTTPException(status_code=503, detail="NVIDIA und der verfügbare Ausweichanbieter konnten gerade keine Antwort liefern. Bitte später erneut versuchen.")


@app.post("/v1/speech")
async def speech(payload: SpeechRequest, request: Request):
    """Generate natural German female neural speech; no device TTS or extra API key."""
    enforce_rate_limit(request)
    try:
        synthesizer = edge_tts.Communicate(
            payload.text.strip(),
            COACH_VOICE,
            rate="-3%",
            pitch="+0Hz",
            volume="+0%",
            boundary="WordBoundary",
        )
        audio = bytearray()
        word_boundaries = []
        async for part in synthesizer.stream():
            if part.get("type") == "audio":
                audio.extend(part.get("data", b""))
            elif part.get("type") == "WordBoundary":
                word_boundaries.append({
                    "offset_ms": max(0, int(part.get("offset", 0) / 10000)),
                    "duration_ms": max(40, int(part.get("duration", 0) / 10000)),
                    "text": part.get("text", ""),
                })
        if not audio:
            raise HTTPException(status_code=502, detail="Die Sprachsynthese hat keine Audiodaten geliefert.")
        return {
            "audio_base64": base64.b64encode(audio).decode("ascii"),
            "word_boundaries": word_boundaries,
            "voice": COACH_VOICE,
        }
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=502, detail="Die natürliche Coach-Stimme ist momentan nicht erreichbar.")
