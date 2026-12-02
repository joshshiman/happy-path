"""Re-roll individual cues and keep the take that actually says the script.

Text-to-speech sampling occasionally drops or swaps a word ("the" -> "a",
"part" -> "program"). Rather than accept it or regenerate the whole take, this
generates several candidates, transcribes each, and writes back the one that
best matches the cue text.

Scoring is fuzzy: Whisper splits "workstreams" into "work streams" and joins
"all knowing" into "all-knowing", so exact matching would reject good takes.
"""

import argparse
import difflib
import json
import re
import subprocess
from pathlib import Path

import soundfile as sf

SKILL = Path(__file__).resolve().parent.parent


def normalise(text):
    return re.sub(r"[^a-z0-9 ]", "", text.lower()).split()


def transcribe(path):
    import mlx_whisper
    return mlx_whisper.transcribe(
        str(path), path_or_hf_repo="mlx-community/whisper-large-v3-turbo"
    )["text"].strip()


def score(heard, want):
    return difflib.SequenceMatcher(None, normalise(heard), normalise(want)).ratio()


def trim(path, out_path, pad_head=0.04, pad_tail=0.10):
    import numpy as np
    audio, rate = sf.read(str(path))
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    frame = max(1, int(0.01 * rate))
    frames = len(audio) // frame
    env = np.array([float(np.sqrt(np.mean(audio[i*frame:(i+1)*frame]**2))) for i in range(frames)])
    voiced = env > env.max() * 0.02
    first = max(0, int(np.argmax(voiced))*frame - int(pad_head*rate))
    last = min(len(audio), (frames - 1 - int(np.argmax(voiced[::-1])))*frame + int(pad_tail*rate))
    sf.write(str(out_path), audio[first:last], rate, subtype="PCM_16")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cues", nargs="+", help="cue ids, e.g. cue_02 cue_07")
    ap.add_argument("--cues-json", default="output/cues.json")
    ap.add_argument("--out-dir", required=True, help="where the kept takes are written")
    ap.add_argument("--ref-audio", default=str(SKILL / "assets/reference_voice.wav"))
    ap.add_argument("--ref-text",
                    default=str(SKILL / "assets/reference_voice.txt"),
                    help="verbatim transcript of the reference; enables ICL")
    ap.add_argument("--takes", type=int, default=4)
    ap.add_argument("--model-size", default="1.7B")
    args = ap.parse_args()

    global REF_AUDIO, REF_TEXT, TRIM_TMP, OUTPUT
    REF_AUDIO, REF_TEXT = Path(args.ref_audio), Path(args.ref_text)
    OUTPUT = Path(args.cues_json).parent
    TRIM_TMP = OUTPUT / "_retake"

    from mlx_audio.tts.utils import load_model

    cues = {c["id"]: c for c in json.loads((OUTPUT / "cues.json").read_text())}
    ref_text = REF_TEXT.read_text().strip() if REF_TEXT.is_file() else None
    model = load_model(f"mlx-community/Qwen3-TTS-12Hz-{args.model_size}-Base-bf16")
    TRIM_TMP.mkdir(parents=True, exist_ok=True)
    out_dir = Path(args.out_dir)

    for cue_id in args.cues:
        want = str(cues[cue_id].get("tts_text") or cues[cue_id]["text"])
        best = None
        for take in range(1, args.takes + 1):
            res = list(model.generate(text=want, ref_audio=str(REF_AUDIO), ref_text=ref_text,
                                      lang_code="en", max_tokens=4096, verbose=False))
            raw = TRIM_TMP / f"{cue_id}_{take}.wav"
            sf.write(str(raw), __import__("numpy").asarray(res[0].audio).squeeze(), 24000)
            trimmed = TRIM_TMP / f"{cue_id}_{take}_trim.wav"
            trim(raw, trimmed)
            heard = transcribe(trimmed)
            s = score(heard, want)
            dur = sf.info(str(trimmed)).duration
            print(f"{cue_id} take {take}: score {s:.3f}  {dur:.2f}s  {heard[:90]}")
            if best is None or s > best[0]:
                best = (s, trimmed, heard, dur)
        s, path, heard, dur = best
        target = out_dir / f"{cue_id}.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path),
                        "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(target)], check=True)
        print(f"{cue_id}: kept score {s:.3f} ({dur:.2f}s) -> {target}\n  {heard}")


if __name__ == "__main__":
    main()
