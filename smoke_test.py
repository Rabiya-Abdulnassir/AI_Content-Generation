import os
import wave
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parent
OUTPUTS = ROOT / "outputs"
OUTPUTS.mkdir(exist_ok=True)

load_dotenv(ROOT / ".env")

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY is missing from .env")

# IMPORTANT: Use v1beta for Gemini TTS
client = genai.Client(
    api_key=api_key,
    http_options={"api_version": "v1beta"}
)

text = (
    "Every heritage begins with a story. "
    "Stories passed from one generation to another. "
    "Our heritage. Our identity. Our responsibility."
)

print("Testing Gemini TTS...")

response = client.models.generate_content(
    model="gemini-3.8-flash-tts",
    contents=text,
    config=types.GenerateContentConfig(
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                    voice_name="Kore"
                )
            )
        )
    )
)

audio_data = None

for part in response.parts:
    if part.inline_data and part.inline_data.data:
        audio_data = part.inline_data.data
        break

if not audio_data:
    raise RuntimeError("Gemini returned no audio data.")

# Gemini audio output is PCM; wrap it in a WAV container.
output_file = OUTPUTS / "smoke_test.wav"

with wave.open(str(output_file), "wb") as wav:
    wav.setnchannels(1)
    wav.setsampwidth(2)
    wav.setframerate(24000)
    wav.writeframes(audio_data)

print("\nSUCCESS!")
print(f"Audio generated: {output_file}")
print(f"Audio size: {output_file.stat().st_size:,} bytes")
