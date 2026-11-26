import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
WORK = OUT / "assembly"
WORK.mkdir(parents=True, exist_ok=True)

FFMPEG = "ffmpeg"

def run(command):
    print("\nRunning:", " ".join(str(x) for x in command[:5]), "...")
    subprocess.run(command, cwd=ROOT, check=True)

def make_video(width, height, label):
    print(f"\n=== Building {label}: {width}x{height} ===")
    clips = []

    with (ROOT / "storyboard.json").open(encoding="utf-8") as f:
        storyboard = json.load(f)

    for shot in storyboard["shots"]:
        sid = shot["id"]
        duration = shot["duration"]
        image = OUT / "keyframes" / f"shot_{sid:02d}.jpg"
        clip = WORK / f"{label}_shot_{sid:02d}.mp4"

        if not image.exists():
            raise FileNotFoundError(f"Missing image: {image}")

        vf = (
            f"[0:v]split=2[bg][fg];"
            f"[bg]scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},gblur=sigma=22[background];"
            f"[fg]scale={width}:{height}:force_original_aspect_ratio=decrease[foreground];"
            f"[background][foreground]overlay=(W-w)/2:(H-h)/2,"
            f"setsar=1,fps=30,format=yuv420p[v]"
        )

        run([
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-loop", "1", "-framerate", "30", "-i", str(image),
            "-t", str(duration),
            "-filter_complex", vf,
            "-map", "[v]", "-an",
            "-c:v", "libx264", "-preset", "ultrafast",
            "-crf", "23", "-r", "30",
            str(clip)
        ])
        clips.append(clip)

    # Create the final four-second AI disclosure card.
    card = WORK / f"{label}_endcard.mp4"
    font = "C\\:/Windows/Fonts/ebrima.ttf"

    card_filter = (
        f"drawtext=fontfile='{font}':"
        "text='AI-GENERATED VISUALS AND NARRATION':"
        f"fontcolor=white:fontsize={max(24, width // 28)}:"
        "x=(w-text_w)/2:y=h/2-45,"
        f"drawtext=fontfile='{font}':"
        "text='HUMAN-DIRECTED STORY  |  ORIGINAL MUSIC':"
        f"fontcolor=white:fontsize={max(18, width // 42)}:"
        "x=(w-text_w)/2:y=h/2+45"
    )

    run([
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", f"color=c=black:s={width}x{height}:r=30:d=4",
        "-vf", card_filter,
        "-c:v", "libx264", "-preset", "ultrafast",
        "-pix_fmt", "yuv420p", str(card)
    ])
    clips.append(card)

    # Join the eight scenes and disclosure card.
    concat_file = WORK / f"{label}_concat.txt"
    with concat_file.open("w", encoding="utf-8") as f:
        for clip in clips:
            f.write(f"file '{clip.as_posix()}'\n")

    joined = WORK / f"{label}_joined.mp4"
    run([
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-c", "copy", str(joined)
    ])

    # Burn in Amharic subtitles and duck the music under narration.
    final = OUT / f"harar_jugol_{label}.mp4"
    subtitle_filter = (
        "subtitles=filename='outputs/subtitles.srt':"
        "force_style='FontName=Ebrima,FontSize=26,"
        "Outline=2,Shadow=1,Alignment=2,MarginV=70'"
    )

    audio_filter = (
        "[2:a]volume=0.22[music];"
        "[music][1:a]sidechaincompress="
        "threshold=0.02:ratio=8:attack=20:release=500[ducked];"
        "[1:a][ducked]amix=inputs=2:duration=longest:"
        "weights='1 0.7':normalize=0,apad=pad_dur=4[a]"
    )

    run([
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(joined),
        "-i", str(OUT / "narration.wav"),
        "-i", str(OUT / "music.wav"),
        "-filter_complex", audio_filter,
        "-map", "0:v", "-map", "[a]",
        "-vf", subtitle_filter,
        "-c:v", "libx264", "-preset", "medium", "-crf", "21",
        "-c:a", "aac", "-b:a", "192k",
        "-t", "74", "-movflags", "+faststart",
        str(final)
    ])

    print(f"\nCREATED: {final}")

def main():
    required = [
        OUT / "narration.wav",
        OUT / "music.wav",
        OUT / "subtitles.srt",
        ROOT / "storyboard.json"
    ]
    for item in required:
        if not item.exists():
            raise FileNotFoundError(f"Required file missing: {item}")

    make_video(1080, 1920, "vertical")
    make_video(1920, 1080, "horizontal")

    print("\nBOTH VIDEOS CREATED.")
    print("Vertical:   outputs/harar_jugol_vertical.mp4")
    print("Horizontal: outputs/harar_jugol_horizontal.mp4")

if __name__ == "__main__":
    main()
