import os
import base64
import io
import requests
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from openai import OpenAI

app = FastAPI(title="OmniVoice Multilingual AI Assistant API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None
openai_client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

# Indian languages supported natively by Sarvam TTS
INDIAN_TTS_LANGS = {
    "hi-IN", "ta-IN", "te-IN", "kn-IN", "ml-IN",
    "or-IN", "bn-IN", "mr-IN", "gu-IN", "pa-IN", "en-IN"
}

SYSTEM_PROMPT = (
    "You are an intelligent, helpful multilingual AI assistant like ChatGPT and Gemini. "
    "Always respond in the EXACT same language and script the user used. "
    "Keep responses clear, natural, and conversational so they sound great when spoken aloud."
)


def generate_ai_reply(user_text: str, lang_hint: str) -> str:
    if not gemini_client:
        return "GEMINI_API_KEY is not configured on the server."
    prompt = f"{SYSTEM_PROMPT}

Detected Language: {lang_hint}
User: {user_text}"
    response = gemini_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return (response.text or "").strip()


def synthesize_speech(text: str, lang_code: str) -> str:
    # Returns base64-encoded audio (WAV/MP3) in Indian or global languages.
    clean_text = text[:900]

    # 1. Use Sarvam AI Bulbul for Tamil, Hindi, Malayalam, Telugu, Kannada, Odia, etc.
    if lang_code in INDIAN_TTS_LANGS and SARVAM_API_KEY:
        try:
            res = requests.post(
                "https://api.sarvam.ai/text-to-speech",
                headers={
                    "api-subscription-key": SARVAM_API_KEY,
                    "Content-Type": "application/json",
                },
                json={
                    "inputs": [clean_text],
                    "target_language_code": lang_code,
                    "speaker": "meera",
                    "model": "bulbul:v3",
                },
                timeout=30,
            )
            if res.status_code == 200:
                audios = res.json().get("audios", [])
                if audios:
                    return audios[0]
        except Exception:
            pass

    # 2. Global fallback for all other languages in the world (OpenAI TTS)
    if openai_client:
        try:
            speech = openai_client.audio.speech.create(
                model="gpt-4o-mini-tts",
                voice="alloy",
                input=clean_text,
            )
            return base64.b64encode(speech.content).decode("utf-8")
        except Exception:
            pass

    return ""


@app.post("/text-chat")
async def text_chat(
    message: str = Form(...),
    language_code: str = Form("auto"),
    speak_reply: bool = Form(True),
):
    reply_text = generate_ai_reply(message, language_code)
    tts_lang = language_code if language_code != "auto" else "en-IN"
    audio_b64 = synthesize_speech(reply_text, tts_lang) if speak_reply else ""

    return {
        "language": tts_lang,
        "user_text": message,
        "ai_text": reply_text,
        "audio_base64": audio_b64,
    }


@app.post("/voice-chat")
async def voice_chat(
    audio: UploadFile = File(...),
    preferred_language: str = Form("auto"),
):
    audio_bytes = await audio.read()
    user_text = ""
    detected_lang = preferred_language

    # 1. Try Sarvam STT first (handles Tamil, Hindi, Malayalam, Telugu, Kannada, Odia, etc.)
    if SARVAM_API_KEY and (preferred_language == "auto" or preferred_language in INDIAN_TTS_LANGS):
        try:
            stt_res = requests.post(
                "https://api.sarvam.ai/speech-to-text",
                headers={"api-subscription-key": SARVAM_API_KEY},
                files={"file": (audio.filename or "audio.m4a", audio_bytes, "audio/m4a")},
                data={
                    "model": "saaras:v3",
                    "language_code": "unknown" if preferred_language == "auto" else preferred_language,
                },
                timeout=30,
            )
            if stt_res.status_code == 200:
                data = stt_res.json()
                user_text = (data.get("transcript") or "").strip()
                detected_lang = data.get("language_code") or "en-IN"
        except Exception:
            pass

    # 2. Global Fallback via OpenAI Whisper (90+ global languages)
    if not user_text and openai_client:
        try:
            audio_file = io.BytesIO(audio_bytes)
            audio_file.name = audio.filename or "audio.m4a"
            transcript = openai_client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
            )
            user_text = (transcript.text or "").strip()
            detected_lang = "global"
        except Exception:
            pass

    if not user_text:
        return {
            "language": "en-IN",
            "user_text": "(Could not hear clearly)",
            "ai_text": "Sorry, I couldn't catch that. Please try speaking again.",
            "audio_base64": "",
        }

    reply_text = generate_ai_reply(user_text, detected_lang)
    audio_b64 = synthesize_speech(reply_text, detected_lang)

    return {
        "language": detected_lang,
        "user_text": user_text,
        "ai_text": reply_text,
        "audio_base64": audio_b64,
    }
