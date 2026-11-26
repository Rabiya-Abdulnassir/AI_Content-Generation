import json
from dotenv import load_dotenv
from utils import ROOT, OUTPUTS, log_run

load_dotenv(ROOT / ".env")

def main():
    storyboard = json.loads(
        (ROOT / "storyboard.json").read_text(encoding="utf-8")
    )

    narration = "\n".join(
        shot["narration"] for shot in storyboard["shots"]
    )

    (OUTPUTS / "narration.txt").write_text(
        narration, encoding="utf-8"
    )

    print("Narration text prepared.")
    print("TODO: Gemini TTS -> WAV/MP3 + SRT.")

    log_run(
        "narration",
        "prepared",
        {"shots": len(storyboard["shots"])}
    )

if __name__ == "__main__":
    main()
