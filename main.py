import os
import requests
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Mening Aqlli Shaxsiy AI Serverim")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-flash-latest")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

MY_API_KEYS = {
    "sk-uz-ai-vip-12345": {"user": "Admin", "limit": 1000},
    "sk-uz-ai-free-67890": {"user": "Mehmon", "limit": 50},
}

CHAT_MEMORY = {}

DEFAULT_SYSTEM_PROMPT = (
    "Sen foydalanuvchining shaxsiy, o'ta aqlli va sodiq sun'iy intellekt yordamchisisan. "
    "Suhbat davomida avvalgi xabarlarni eslab qol, mantiqiy, aniq va tushunarli javob ber. "
    "Foydalanuvchi qaysi tilda murojaat qilsa, shu tilda javob qaytar."
)


class ChatRequest(BaseModel):
    prompt: str
    model: str = ""
    system_prompt: str = DEFAULT_SYSTEM_PROMPT
    clear_memory: bool = False


@app.get("/")
def home():
    return {
        "status": "Server ishlayapti",
        "ai": "Google Gemini",
        "features": ["Xotira (Memory)", "Maxsus Xarakter (System Prompt)"],
    }


def check_key(x_api_key):
    if not x_api_key or x_api_key not in MY_API_KEYS:
        raise HTTPException(status_code=401, detail="Noto'g'ri yoki yo'q API kalit!")
    return MY_API_KEYS[x_api_key]


@app.post("/v1/chat")
def generate_ai(request: ChatRequest, x_api_key: str = Header(None)):
    user_data = check_key(x_api_key)
    if user_data["limit"] <= 0:
        raise HTTPException(status_code=429, detail="Limitingiz tugadi!")
    if not GEMINI_KEY:
        raise HTTPException(status_code=500, detail="Serverda GEMINI_API_KEY sozlanmagan!")

    if request.clear_memory or x_api_key not in CHAT_MEMORY:
        CHAT_MEMORY[x_api_key] = []

    memory = CHAT_MEMORY[x_api_key]
    memory.append({"role": "user", "content": request.prompt})

    if len(memory) > 20:
        memory[:] = memory[-20:]
    while memory and memory[0]["role"] != "user":
        memory.pop(0)

    contents = [
        {"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]}
        for m in memory
    ]

    try:
        resp = requests.post(
            GEMINI_URL.format(model=GEMINI_MODEL),
            headers={"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"},
            json={
                "system_instruction": {"parts": [{"text": request.system_prompt}]},
                "contents": contents,
            },
            timeout=60,
        )
        if resp.status_code != 200:
            try:
                err = resp.json().get("error", {}).get("message", resp.text)
            except ValueError:
                err = resp.text
            raise RuntimeError(f"{resp.status_code} {err}")

        data = resp.json()
        parts = data["candidates"][0]["content"]["parts"]
        reply_text = "".join(p.get("text", "") for p in parts).strip()
        if not reply_text:
            raise RuntimeError("Gemini bo'sh javob qaytardi")

        memory.append({"role": "assistant", "content": reply_text})
        user_data["limit"] -= 1

        return {
            "user": user_data["user"],
            "remaining_limit": user_data["limit"],
            "memory_count": len(memory),
            "reply": reply_text,
        }
    except Exception as e:
        if memory and memory[-1]["role"] == "user":
            memory.pop()
        raise HTTPException(status_code=500, detail=f"Gemini xatoligi: {str(e)}")


@app.post("/v1/clear-memory")
def clear_user_memory(x_api_key: str = Header(None)):
    check_key(x_api_key)
    CHAT_MEMORY[x_api_key] = []
    return {"status": "Xotira tozalandi"}
