import os
import sys
import json
import base64
import hashlib
import requests
from pathlib import Path
from dotenv import load_dotenv
from utils import ROOT, OUTPUTS, log_run

load_dotenv(ROOT / ".env")

MODEL = "@cf/black-forest-labs/flux-1-schnell"
ACCOUNT_ID = os.getenv("CF_ACCOUNT_ID")
API_TOKEN = os.getenv("CF_API_TOKEN")

IMAGE_DIR = OUTPUTS / "keyframes"
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

CACHE_FILE = IMAGE_DIR / "cache.json"
CACHE = json.loads(CACHE_FILE.read_text(encoding="utf-8")) if CACHE_FILE.exists() else {}

def main():
    if not ACCOUNT_ID or not API_TOKEN:
        raise RuntimeError("Cloudflare credentials missing from .env")

    storyboard = json.loads(
        (ROOT / "storyboard.json").read_text(encoding="utf-8")
    )

    shots = storyboard["shots"]

    # Optional argument: generate only one shot, e.g. python 2_keyframes.py 1
    if len(sys.argv) > 1:
        shot_id = int(sys.argv[1])
        shots = [s for s in shots if s["id"] == shot_id]
        if not shots:
            raise ValueError(f"Shot {shot_id} not found")

    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{ACCOUNT_ID}/ai/run/{MODEL}"
    )

    headers = {
        "Authorization": f"Bearer {API_TOKEN}",
        "Content-Type": "application/json"
    }

    for shot in shots:
        shot_id = shot["id"]
        output_file = IMAGE_DIR / f"shot_{shot_id:02d}.jpg"

        prompt = (
            shot["visual"]
            + " Cinematic documentary photography, historically respectful, "
              "authentic Harar Jugol in eastern Ethiopia, realistic details, "
              "warm natural light, rich but natural colors, professional film still, "
              "wide horizontal 16:9 composition, no text, no watermark."
        )

        prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()

        if output_file.exists() and CACHE.get(str(shot_id)) == prompt_hash:
            print(f"Shot {shot_id}: using cached image")
            continue

        print(f"\nGenerating Shot {shot_id}...")
        print(f"Prompt: {shot['visual'][:120]}...")

        response = requests.post(
            url,
            headers=headers,
            json={"prompt": prompt, "steps": 4},
            timeout=240
        )

        if not response.ok:
            raise RuntimeError(
                f"Cloudflare HTTP {response.status_code}: {response.text[:1500]}"
            )

        data = response.json()

        if not data.get("success"):
            raise RuntimeError(
                f"Cloudflare API error: {json.dumps(data.get('errors', []))}"
            )

        image_data = data.get("result", {}).get("image")
        if not image_data:
            raise RuntimeError("Cloudflare returned no image data")

        image_bytes = base64.b64decode(image_data, validate=True)

        if not image_bytes:
            raise RuntimeError("Generated image is empty")

        output_file.write_bytes(image_bytes)
        CACHE[str(shot_id)] = prompt_hash

        CACHE_FILE.write_text(
            json.dumps(CACHE, indent=2),
            encoding="utf-8"
        )

        print(f"Shot {shot_id}: saved {output_file}")
        print(f"Image size: {len(image_bytes):,} bytes")

    log_run(
        "keyframes",
        "completed",
        {"generated_or_checked": len(shots), "model": MODEL}
    )

    print("\nKEYFRAME STEP FINISHED")

if __name__ == "__main__":
    main()
