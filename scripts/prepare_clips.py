"""Trim dead air off each synthesized clip so its first word lands on its cue.

Two things arrive with a clip that should not be played:

- **Lead-in.** ICL cloning copies the onset of the reference, including the
  breath before its first word: 0.4-0.7s measured on a 13s reference. Placed at
  a cue boundary that means every line speaks half a second after its scene has
  already changed.
- **Tail.** Generation runs to the end of the token budget or to EOS, leaving
  silence that then overlaps the next cue's lead-in.

Trim the clip rather than moving the cue: shifting the cue forward means talking
over the previous scene, and shifting it back means the picture arrives late.

No time-stretching happens here on purpose. If the clips do not fit the picture,
the picture is the thing to re-cut (see retime.py) -- slowing the operator's own
voice to fill air is the one distortion a listener can always hear.
"""

import argparse
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

SAMPLE_RATE = 24000
FRAME = 0.01          # envelope resolution, seconds
THRESHOLD = 0.02      # fraction of peak that counts as speech


def trim(audio, rate, pad_head, pad_tail):
    """Return the slice of `audio` between the first and last voiced frame."""
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    frame = max(1, int(FRAME * rate))
    frames = len(audio) // frame
    if frames == 0:
        return audio
    env = np.array([
        float(np.sqrt(np.mean(audio[i * frame:(i + 1) * frame] ** 2)))
        for i in range(frames)
    ])
    if env.max() <= 0:
        return audio
    voiced = env > env.max() * THRESHOLD
    if not voiced.any():
        return audio
    first = int(np.argmax(voiced)) * frame - int(pad_head * rate)
    last = (frames - 1 - int(np.argmax(voiced[::-1]))) * frame + int(pad_tail * rate)
    return audio[max(0, first):min(len(audio), last)]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--clips", required=True, help="directory of raw cue WAVs")
    ap.add_argument("--out", required=True, help="directory for trimmed clips")
    ap.add_argument("--pad-head", type=float, default=0.04,
                    help="seconds of air kept before the first word (default 0.04)")
    ap.add_argument("--pad-tail", type=float, default=0.10,
                    help="seconds of air kept after the last word (default 0.10)")
    args = ap.parse_args()

    src, out = Path(args.clips), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    clips = sorted(src.glob("*.wav"))
    if not clips:
        raise SystemExit(f"No .wav clips in {src}")

    print(f"{'cue':10}{'raw':>7}{'trimmed':>9}{'cut':>7}")
    for path in clips:
        audio, rate = sf.read(str(path))
        trimmed = trim(audio, rate, args.pad_head, args.pad_tail)
        target = out / path.name
        # Resample through ffmpeg so the sample rate is uniform regardless of
        # what the backend emitted; a mixed-rate clip set breaks the master mix.
        tmp = out / f".{path.stem}.tmp.wav"
        sf.write(str(tmp), trimmed, rate, subtype="PCM_16")
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp),
             "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(target)],
            check=True,
        )
        tmp.unlink()
        raw = len(audio) / rate
        got = len(trimmed) / rate
        print(f"{path.stem:10}{raw:7.2f}{got:9.2f}{raw - got:7.2f}")

    print(f"\nwrote {len(clips)} clips to {out}")


if __name__ == "__main__":
    main()
