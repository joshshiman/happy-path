"""Replace the narration on an existing cut without touching the picture.

The video stream is copied, not re-encoded: the frames that were reviewed stay
byte-identical, and only the audio track is rebuilt from the fitted clips.
"""

import argparse
import json
import re
import subprocess
import wave
from pathlib import Path

SKILL_TAG = "master_narration"


def duration(path):
    return float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        check=True, capture_output=True, text=True,
    ).stdout.strip())


def build_master(manifest_path, out_wav):
    events = sorted(json.loads(Path(manifest_path).read_text())["events"],
                    key=lambda e: e["start_sec"])
    with wave.open(str(events[0]["file"]), "rb") as first:
        rate, channels, width = first.getframerate(), first.getnchannels(), first.getsampwidth()

    frames = bytearray()
    cursor = 0.0
    for event in events:
        start = float(event["start_sec"])
        lead = max(0.0, start - cursor)
        frames += b"\0" * int(lead * rate) * channels * width
        with wave.open(str(event["file"]), "rb") as clip:
            frames += clip.readframes(clip.getnframes())
        audio_end = start + duration(event["file"])
        tail = max(0.0, float(event["end_sec"]) - audio_end)
        frames += b"\0" * int(tail * rate) * channels * width
        cursor = float(event["end_sec"])

    with wave.open(str(out_wav), "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(width)
        out.setframerate(rate)
        out.writeframes(bytes(frames))
    return len(bytes(frames)) / (rate * channels * width)


def loudnorm_filter(master):
    """Two-pass loudness normalisation.

    Single-pass loudnorm guesses and undershoots on quiet, peaky narration (it
    measured -17.5 against a -16 target). Measuring first and feeding the result
    back lands on the target without dynamic pumping.
    """
    args = ["ffmpeg", "-hide_banner", "-nostats", "-i", str(master),
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
            "-f", "null", "/dev/null"]
    out = subprocess.run(args, capture_output=True, text=True).stderr
    # The measurement block is a flat JSON object printed among the filter logs.
    match = re.search(r'\{[^{}]*"input_i"[^{}]*\}', out, re.S)
    if not match:
        raise RuntimeError(f"Could not read loudnorm measurement from ffmpeg output:\n{out[-800:]}")
    measured = json.loads(match.group(0))
    return (
        "loudnorm=I=-16:TP=-1.5:LRA=11"
        f":measured_I={measured['input_i']}"
        f":measured_TP={measured['input_tp']}"
        f":measured_LRA={measured['input_lra']}"
        f":measured_thresh={measured['input_thresh']}"
        f":offset={measured['target_offset']}"
        ":linear=true"
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", required=True, help="timeline the clips were placed on")
    ap.add_argument("--video", required=True, help="the picture to attach narration to")
    ap.add_argument("--out", required=True, help="narrated video")
    ap.add_argument("--master", help="also keep the mixed master WAV here")
    args = ap.parse_args()

    manifest_path, video, out_video = args.manifest, args.video, args.out
    master = Path(args.master) if args.master else Path(f"{out_video}.master.wav")
    total = build_master(manifest_path, master)

    video_dur = duration(video)
    print(f"master {total:.3f}s  video {video_dur:.3f}s")

    af = loudnorm_filter(master)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error",
         "-i", str(video), "-i", str(master),
         "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "copy",
         # Pad to the picture: the master stops at the last word, and a shorter
         # audio stream truncates the video in any later -shortest pass.
         "-af", f"{af},apad=whole_dur={video_dur:.3f}",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-t", f"{video_dur:.3f}",
         "-movflags", "+faststart",
         str(out_video)],
        check=True,
    )
    print(f"wrote {out_video} ({duration(out_video):.2f}s)")


if __name__ == "__main__":
    main()
