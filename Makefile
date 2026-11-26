.PHONY: film narration keyframes music assemble clean

film: narration keyframes music assemble

narration:
    python pipeline/1_narration.py

keyframes:
    python pipeline/2_keyframes.py

music:
    python pipeline/3_music.py

assemble:
    python pipeline/4_assemble.py

clean:
    rm -f outputs/*.tmp
