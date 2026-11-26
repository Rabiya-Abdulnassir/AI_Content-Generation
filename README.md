# Heritage Short

AI-assisted cinematic short-film generation pipeline.

## Requirements

- Python 3.10+
- FFmpeg
- Gemini API key
- Cloudflare account and API token

## Installation

Create virtual environment:

```powershell
python -m venv .venv
```

Activate:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Configure `.env` with your API credentials.

## Run pipeline

```bash
make film
```

Run individual stages:

```bash
python pipeline/1_narration.py
python pipeline/2_keyframes.py
python pipeline/3_music.py
python pipeline/4_assemble.py
```

Note: API integrations and FFmpeg assembly must be implemented before the pipeline generates a finished film.
# AI_Content-Generation
