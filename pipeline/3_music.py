import math
import wave
import struct
from pathlib import Path
from utils import ROOT, OUTPUTS, log_run

SAMPLE_RATE = 24000
DURATION = 70
VOLUME = 0.16

# Original gentle pentatonic-inspired documentary motif.
scale = [146.83, 174.61, 196.00, 220.00, 261.63, 293.66, 349.23]
melody = [
    0, 2, 4, 2, 1, 2, 4, 6,
    4, 2, 0, 2, 4, 5, 4, 2,
    1, 2, 4, 2, 0, 2, 4, 6,
    5, 4, 2, 1, 0, 2, 4, 2
]

def main():
    output = OUTPUTS / "music.wav"
    total_samples = SAMPLE_RATE * DURATION

    print("Creating original 70-second instrumental score...")
    print("Style: gentle documentary, pentatonic-inspired melody")

    with wave.open(str(output), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)

        buffer = bytearray()

        for i in range(total_samples):
            t = i / SAMPLE_RATE

            # Gentle sustained harmonic bed.
            chord_position = int(t // 14) % 4
            roots = [146.83, 130.81, 174.61, 146.83]
            root = roots[chord_position]

            pad = (
                0.45 * math.sin(2 * math.pi * root * t)
                + 0.20 * math.sin(2 * math.pi * root * 1.5 * t)
                + 0.15 * math.sin(2 * math.pi * root * 2 * t)
            )

            # Soft repeating melody.
            beat = 2.0
            note_index = int(t // beat) % len(melody)
            note_start = (t // beat) * beat
            note_time = t - note_start
            frequency = scale[melody[note_index]]

            pluck_envelope = math.exp(-2.8 * note_time)
            pluck = (
                math.sin(2 * math.pi * frequency * t)
                + 0.25 * math.sin(2 * math.pi * frequency * 2 * t)
            ) * pluck_envelope

            # Fade the music gently at the beginning and end.
            fade_in = min(1.0, t / 3.0)
            fade_out = min(1.0, (DURATION - t) / 4.0)
            envelope = max(0.0, min(fade_in, fade_out))

            sample = (pad * 0.55 + pluck * 0.30) * VOLUME * envelope
            sample = max(-1.0, min(1.0, sample))

            buffer.extend(struct.pack("<h", int(sample * 32767)))

            if len(buffer) >= 48000:
                wav.writeframesraw(buffer)
                buffer.clear()

        if buffer:
            wav.writeframesraw(buffer)

    print(f"\nMUSIC COMPLETE: {output}")
    print(f"Duration: {DURATION} seconds")
    print(f"Sample rate: {SAMPLE_RATE} Hz")

    log_run("music", "completed", {
        "duration_seconds": DURATION,
        "style": "original pentatonic-inspired documentary score"
    })

if __name__ == "__main__":
    main()
