import os
import time
from collections import defaultdict, deque
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

app = FastAPI(title="Saitenwerk AI Coach API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "GET"],
    allow_headers=["Content-Type"],
)

# Lightweight per-IP protection for the free public app endpoint.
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

@app.get("/health")
def health():
    return {"status": "ok", "service": "saitenwerk-ai-coach", "model": GROQ_MODEL}

@app.post("/v1/chat")
async def chat(payload: ChatRequest, request: Request):
    if not GROQ_API_KEY:
        raise HTTPException(status_code=503, detail="KI-Dienst ist noch nicht konfiguriert.")
    now = time.monotonic()
    client_ip = request.client.host if request.client else "unknown"
    bucket = _requests[client_ip]
    while bucket and now - bucket[0] > WINDOW_SECONDS:
        bucket.popleft()
    if len(bucket) >= MAX_REQUESTS_PER_WINDOW:
        raise HTTPException(status_code=429, detail="Zu viele Anfragen. Bitte kurz warten.")
    bucket.append(now)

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
                json={
                    "model": GROQ_MODEL,
                    "messages": messages,
                    "temperature": 0.65,
                    "max_completion_tokens": 700,
                },
            )
        if response.status_code == 429:
            raise HTTPException(status_code=429, detail="Das kostenlose KI-Kontingent ist momentan ausgeschöpft.")
        if response.status_code >= 400:
            raise HTTPException(status_code=502, detail="Der KI-Anbieter hat die Anfrage abgelehnt.")
        data = response.json()
        answer = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        if not answer:
            raise HTTPException(status_code=502, detail="Die KI hat keine Antwort geliefert.")
        return {"answer": answer, "model": GROQ_MODEL}
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Die KI-Antwort hat zu lange gedauert.")
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Der KI-Dienst ist vorübergehend nicht erreichbar.")
