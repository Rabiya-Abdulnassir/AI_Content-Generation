import json
from dotenv import load_dotenv
from utils import ROOT, OUTPUTS, log_run

load_dotenv(ROOT / ".env")

def main():
    storyboard = json.loads(
        (ROOT / "storyboard.json").read_text(encoding="utf-8")
    )

    print(f"Preparing {len(storyboard['shots'])} keyframes.")

    for shot in storyboard["shots"]:
        print(f"Shot {shot['id']}: {shot['visual']}")

    print("TODO: Cloudflare FLUX -> PNG images.")

    log_run(
        "keyframes",
        "prepared",
        {"shots": len(storyboard["shots"])}
    )

if __name__ == "__main__":
    main()
