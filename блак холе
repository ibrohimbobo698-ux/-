import os
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from anthropic import Anthropic

app = FastAPI(title="Mening Aqlli Shaxsiy AI Serverim")

# Brauzerdagi chat sahifasi serverga ulanishi uchun (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Anthropic Claude API kaliti (Render.com Environment Variables dan olinadi)
CLAUDE_KEY = os.environ.get("ANTHROPIC_API_KEY", "BU_YERGA_CLAUDE_KALITINGIZNI_YOZING")
client = Anthropic(api_key=CLAUDE_KEY)

# Sizning shaxsiy API kalitlaringiz bazasi
MY_API_KEYS = {
    "sk-uz-ai-vip-12345": {"user": "Admin", "limit": 1000},
    "sk-uz-ai-free-67890": {"user": "Mehmon", "limit": 50},
}

# Har bir API kalit (foydalanuvchi) uchun suhbat tarixi (Xotira)
CHAT_MEMORY = {}

# AI ning shaxsiy xarakteri va qoidalari (System Prompt)
DEFAULT_SYSTEM_PROMPT = (
    "Sen foydalanuvchining shaxsiy, o'ta aqlli va sodiq sun'iy intellekt yordamchisisan. "
    "Suhbat davomida avvalgi xabarlarni eslab qol, mantiqiy, aniq va tushunarli javob ber. "
    "Foydalanuvchi qaysi tilda murojaat qilsa, shu tilda javob qaytar."
)

class ChatRequest(BaseModel):
    prompt: str
    model: str = "claude-sonnet-5-5"
    system_prompt: str = DEFAULT_SYSTEM_PROMPT
    clear_memory: bool = False

@app.get("/")
def home():
    return {
        "status": "Server ishlayapti",
        "ai": "Anthropic Claude",
        "features": ["Xotira (Memory)", "Maxsus Xarakter (System Prompt)"]
    }

@app.post("/v1/chat")
async def generate_ai(request: ChatRequest, x_api_key: str = Header(None)):
    # 1. Shaxsiy API kalitni tekshirish
    if not x_api_key or x_api_key not in MY_API_KEYS:
        raise HTTPException(status_code=401, detail="Noto'g'ri yoki yo'q API kalit!")

    user_data = MY_API_KEYS[x_api_key]
    if user_data["limit"] <= 0:
        raise HTTPException(status_code=429, detail="Limitingiz tugadi!")

    # 2. Xotirani boshqarish
    if request.clear_memory or x_api_key not in CHAT_MEMORY:
        CHAT_MEMORY[x_api_key] = []

    # Foydalanuvchining yangi xabarini xotiraga qo'shish
    CHAT_MEMORY[x_api_key].append({"role": "user", "content": request.prompt})

    # Xotira juda kattalashib ketmasligi uchun oxirgi 20 ta xabarni saqlash
    if len(CHAT_MEMORY[x_api_key]) > 20:
        CHAT_MEMORY[x_api_key] = CHAT_MEMORY[x_api_key][-20:]

    # 3. Claude'ga xotira va xarakter bilan so'rov yuborish
    try:
        message = client.messages.create(
            model=request.model,
            max_tokens=2048,
            system=request.system_prompt,
            messages=CHAT_MEMORY[x_api_key]
        )

        reply_text = message.content[0].text

        # AI javobini ham xotiraga saqlash
        CHAT_MEMORY[x_api_key].append({"role": "assistant", "content": reply_text})

        MY_API_KEYS[x_api_key]["limit"] -= 1

        return {
            "user": user_data["user"],
            "remaining_limit": MY_API_KEYS[x_api_key]["limit"],
            "memory_count": len(CHAT_MEMORY[x_api_key]),
            "reply": reply_text
        }
    except Exception as e:
        # Xatolik yuz bersa, oxirgi yuborilgan xabarni xotiradan o'chirish
        CHAT_MEMORY[x_api_key].pop()
        raise HTTPException(status_code=500, detail=f"Claude xatoligi: {str(e)}")

@app.post("/v1/clear-memory")
async def clear_user_memory(x_api_key: str = Header(None)):
    if not x_api_key or x_api_key not in MY_API_KEYS:
        raise HTTPException(status_code=401, detail="Noto'g'ri yoki yo'q API kalit!")
    CHAT_MEMORY[x_api_key] = []
    return {"status": "Xotira tozalandi"}
