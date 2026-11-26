import os
import json
import time
import wave
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

from utils import ROOT, OUTPUTS, log_run, sha256_text

MODEL = "gemini-3.8-flash-tts"
VOICE = "Kore"
SAMPLE_RATE = 24000
CHANNELS = 1
SAMPLE_WIDTH = 2

NARRATION_DIR = OUTPUTS / "narration"
NARRATION_DIR.mkdir(parents=True, exist_ok=True)

def make_timestamp(seconds):
    milliseconds = round(seconds * 1000)
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    secs, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{milliseconds:03}"

LAST_REQUEST_AT = 0

def generate_audio(client, text):
    global LAST_REQUEST_AT
    wait = 25 - (time.monotonic() - LAST_REQUEST_AT)
    if wait > 0:
        print(f"Rate-limit protection: waiting {wait:.0f} seconds...")
        time.sleep(wait)
    LAST_REQUEST_AT = time.monotonic()

    response = client.models.generate_content(
        model=MODEL,
        contents=text,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=VOICE
                    )
                )
            )
        )
    )

    for part in response.parts:
        if part.inline_data and part.inline_data.data:
            return part.inline_data.data

    raise RuntimeError("Gemini returned no audio data.")

def write_wav(path, pcm_data):
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(CHANNELS)
        wav.setsampwidth(SAMPLE_WIDTH)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(pcm_data)

def read_wav(path):
    with wave.open(str(path), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (
            CHANNELS, SAMPLE_WIDTH, SAMPLE_RATE
        ):
            raise ValueError(f"Unexpected WAV format: {path}")
        return wav.getnframes(), wav.readframes(wav.getnframes())

def main():
    load_dotenv(ROOT / ".env")

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing from .env")

    client = genai.Client(
        api_key=api_key,
        http_options={"api_version": "v1beta"}
    )

    storyboard = json.loads(
        (ROOT / "storyboard.json").read_text(encoding="utf-8-sig")
    )

    metadata_path = NARRATION_DIR / "cache.json"
    try:
        cache = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        cache = {}

    timeline = []
    subtitle_entries = []
    combined_pcm = bytearray()
    elapsed = 0.0
    cache_hits = 0

    for shot in storyboard["shots"]:
        shot_id = int(shot["id"])
        narration = shot["narration"].strip()
        audio_path = NARRATION_DIR / f"shot_{shot_id:02d}.wav"

        fingerprint = sha256_text(
            f"{MODEL}|{VOICE}|{SAMPLE_RATE}|{narration}"
        )

        cache_entry = cache.get(str(shot_id), {})
        cached = (
            audio_path.exists()
            and (
                not cache_entry
                or cache_entry.get("hash") == fingerprint
            )
        )

        if cached:
            print(f"Scene {shot_id}: using cached narration")
            cache_hits += 1
        else:
            print(f"Scene {shot_id}: generating Amharic narration...")
            last_error = None

            for attempt in range(1, 4):
                try:
                    pcm_data = generate_audio(client, narration)
                    write_wav(audio_path, pcm_data)
                    last_error = None
                    break
                except Exception as exc:
                    last_error = exc
                    print(f"Attempt {attempt}/3 failed: {exc}")
                    if attempt < 3:
                        wait = 30 if "429" in str(exc) else attempt * 3
                        print(f"Waiting {wait} seconds before retry...")
                        time.sleep(wait)

            if last_error:
                raise RuntimeError(
                    f"Could not generate narration for scene {shot_id}"
                ) from last_error

        frame_count, pcm_data = read_wav(audio_path)
        audio_duration = frame_count / SAMPLE_RATE

        # Preserve the storyboard duration, extending a scene if its
        # spoken narration needs more time.
        scene_duration = max(float(shot["duration"]), audio_duration + 0.25)

        start = elapsed
        end = start + audio_duration

        subtitle_entries.append(
            (len(subtitle_entries) + 1, start, end, narration)
        )

        combined_pcm.extend(pcm_data)

        silence_frames = round(
            (scene_duration - audio_duration) * SAMPLE_RATE
        )
        if silence_frames > 0:
            combined_pcm.extend(b"\x00" * silence_frames * SAMPLE_WIDTH)

        timeline.append({
            "shot_id": shot_id,
            "start_seconds": round(start, 3),
            "audio_duration_seconds": round(audio_duration, 3),
            "scene_duration_seconds": round(scene_duration, 3),
            "audio_file": str(audio_path.relative_to(ROOT))
        })

        elapsed += scene_duration

        cache[str(shot_id)] = {
            "hash": fingerprint,
            "audio_file": str(audio_path.relative_to(ROOT))
        }
        metadata_path.write_text(
            json.dumps(cache, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

        print(
            f"Scene {shot_id}: {audio_duration:.2f}s narration, "
            f"{scene_duration:.2f}s scene"
        )

    combined_path = OUTPUTS / "narration.wav"
    write_wav(combined_path, bytes(combined_pcm))

    srt_path = OUTPUTS / "subtitles.srt"
    with srt_path.open("w", encoding="utf-8-sig", newline="\n") as f:
        for number, start, end, text in subtitle_entries:
            f.write(f"{number}\n")
            f.write(
                f"{make_timestamp(start)} --> {make_timestamp(end)}\n"
            )
            f.write(f"{text}\n\n")

    metadata_path.write_text(
        json.dumps(cache, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    timeline_path = OUTPUTS / "narration_timeline.json"
    timeline_path.write_text(
        json.dumps({
            "model": MODEL,
            "voice": VOICE,
            "sample_rate": SAMPLE_RATE,
            "total_duration_seconds": round(elapsed, 3),
            "scenes": timeline
        }, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    log_run(
        "narration",
        "completed",
        {
            "model": MODEL,
            "voice": VOICE,
            "scenes": len(timeline),
            "cache_hits": cache_hits,
            "duration_seconds": round(elapsed, 3)
        }
    )

    print("\nNARRATION COMPLETE")
    print(f"Combined audio: {combined_path}")
    print(f"Subtitles:      {srt_path}")
    print(f"Timeline:       {timeline_path}")
    print(f"Scene count:    {len(timeline)}")
    print(f"Cache hits:     {cache_hits}")
    print(f"Total duration: {elapsed:.2f} seconds")

if __name__ == "__main__":
    main()
