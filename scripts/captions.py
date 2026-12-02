"""Burn captions onto a narrated demo and write a sidecar SRT.

Captions come from the same timeline the narration was placed on, so they cannot
drift from the voice. Two things make that true in practice:

- **The manifest argument is required.** A re-cut moves every cue; captioning
  against the pre-re-cut manifest is 10s out by the close and looks fine in the
  first thirty seconds.
- **Plates live for the whole video, not to the last cue.** With `-shortest`, a
  plate stream that ends at the last cue truncates the picture.

This ffmpeg has no libass, so each plate is rendered with Pillow and overlaid
for its interval rather than read from SRT.
"""

import argparse
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]

W, H = 1920, 1080
MAX_TEXT_W = 1500
FONT_SIZE = 34
LINE_SPACING = 9
PAD_X, PAD_Y = 28, 15
RADIUS = 14
BOTTOM_MARGIN = 34
BG = (12, 16, 20, 244)
FG = (255, 255, 255, 255)


def pick_font(explicit):
    if explicit:
        return explicit
    for path in FONT_CANDIDATES:
        if Path(path).is_file():
            return path
    raise SystemExit("No usable bold font found; pass --font /path/to/font.ttf")


def wrap(text, draw, font):
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=font) <= MAX_TEXT_W or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--video", required=True, help="narrated video to caption")
    ap.add_argument("--out", required=True, help="captioned video")
    ap.add_argument("--manifest", required=True, help="timeline the cues sit on")
    ap.add_argument("--cues", required=True, help="cues.json: id -> display text")
    ap.add_argument("--srt", help="also write a sidecar .srt here")
    ap.add_argument("--workdir", default="output", help="where plates are cached")
    ap.add_argument("--font", help="TTF/TTC used for the plates")
    args = ap.parse_args()

    font = ImageFont.truetype(pick_font(args.font), FONT_SIZE)
    cap_dir = Path(args.workdir) / "captions"
    cap_dir.mkdir(parents=True, exist_ok=True)

    events = sorted(json.loads(Path(args.manifest).read_text())["events"],
                    key=lambda e: e["start_sec"])
    texts = {c["id"]: c["text"] for c in json.loads(Path(args.cues).read_text())}

    srt_lines, overlays = [], []
    for i, ev in enumerate(events, start=1):
        text = texts[ev["cue_id"]]
        probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        lines = wrap(text, probe, font)

        line_h = font.getbbox("Ag")[3] - font.getbbox("Ag")[1] + LINE_SPACING
        box_w = int(max(probe.textlength(ln, font=font) for ln in lines)) + PAD_X * 2
        box_h = line_h * len(lines) - LINE_SPACING + PAD_Y * 2

        plate = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(plate)
        draw.rounded_rectangle([0, 0, box_w - 1, box_h - 1], radius=RADIUS, fill=BG)
        y = PAD_Y
        for ln in lines:
            lw = probe.textlength(ln, font=font)
            draw.text(((box_w - lw) / 2, y), ln, font=font, fill=FG)
            y += line_h

        path = cap_dir / f"cap_{i:02d}.png"
        plate.save(path)

        start, end = ev["start_sec"], ev["end_sec"]
        overlays.append((path, start, end))
        srt_lines.append(f"{i}\n{srt_time(start)} --> {srt_time(end)}\n{text}\n")

    if args.srt:
        Path(args.srt).write_text("\n".join(srt_lines), encoding="utf-8")

    # Plates must outlive the last cue or -shortest cuts the video short.
    duration = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", args.video],
        check=True, capture_output=True, text=True).stdout.strip())

    cmd = ["ffmpeg", "-y", "-i", args.video]
    for path, _, _ in overlays:
        cmd += ["-loop", "1", "-t", f"{duration:.3f}", "-i", str(path)]

    filters, last = [], "0:v"
    for idx, (_, start, end) in enumerate(overlays, start=1):
        out = f"v{idx}"
        filters.append(
            f"[{last}][{idx}:v]overlay=x=(W-w)/2:y=H-h-{BOTTOM_MARGIN}:"
            f"enable='between(t,{start:.3f},{end:.3f})'[{out}]"
        )
        last = out

    cmd += [
        "-filter_complex", ";".join(filters),
        "-map", f"[{last}]",
        "-map", "0:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19",
        "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-shortest",
        "-movflags", "+faststart",
        args.out,
    ]

    print(f"captions: {len(overlays)}")
    subprocess.run(cmd, check=True, capture_output=True)
    print(f"written: {args.out}")


if __name__ == "__main__":
    main()
