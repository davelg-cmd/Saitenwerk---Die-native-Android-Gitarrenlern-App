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

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
COACH_VOICE = "de-DE-KatjaNeural"

app = FastAPI(title="Saitenwerk AI Coach API", version="1.1.0")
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
    return {"status": "ok", "service": "saitenwerk-ai-coach", "model": GROQ_MODEL, "speech": "de-DE-KatjaNeural"}

@app.post("/v1/chat")
async def chat(payload: ChatRequest, request: Request):
    if not GROQ_API_KEY:
        raise HTTPException(status_code=503, detail="KI-Dienst ist noch nicht konfiguriert.")
    enforce_rate_limit(request)
    system = (
        "Du bist die Saitenwerk-Gitarrenlehrerin. Antworte auf Deutsch, freundlich, "
        "präzise und didaktisch. Erkläre Gitarrentechnik in kleinen, umsetzbaren Schritten. "
        "Erfinde keine Beobachtungen über Hände oder Spiel, die dir nicht übermittelt wurden. "
        "Wenn Informationen fehlen, frage gezielt nach. Bevorzuge korrekte Haltung, "
        "entspanntes Spielen und musikalisches Verständnis. Halte Antworten normalerweise "
        "kurz und passend für einen Smartphone-Bildschirm."
    )
    if payload.exercise_context.strip():
        system += "\nAktueller Lernkontext der App:\n" + payload.exercise_context.strip()
    messages = [{"role": "system", "content": system}]
    messages.extend({"role": m.role, "content": m.content} for m in payload.messages)
    try:
        async with httpx.AsyncClient(timeout=35.0) as client:
            response = await client.post(
                GROQ_URL,
                headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
                json={"model": GROQ_MODEL, "messages": messages, "temperature": 0.65, "max_completion_tokens": 700},
            )
        if response.status_code == 429:
            raise HTTPException(status_code=429, detail="Das kostenlose KI-Kontingent ist momentan ausgeschöpft.")
        if response.status_code >= 400:
            raise HTTPException(status_code=502, detail="Der KI-Anbieter hat die Anfrage abgelehnt.")
        answer = response.json().get("choices", [{}])[0].get("message", {}).get("content", "")
        if not answer:
            raise HTTPException(status_code=502, detail="Die KI hat keine Antwort geliefert.")
        return {"answer": answer, "model": GROQ_MODEL}
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Die KI-Antwort hat zu lange gedauert.")
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Der KI-Dienst ist vorübergehend nicht erreichbar.")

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
