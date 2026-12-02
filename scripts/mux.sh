#!/usr/bin/env bash
set -euo pipefail

AUDIO_DIR="${1:-./output/audio}"
RECORDINGS_DIR="${2:-./output/recordings}"
FINAL_OUTPUT="${3:-./output/final_demo.mp4}"
CONCAT_FILE="$AUDIO_DIR/audio_list.txt"
MASTER_AUDIO="$AUDIO_DIR/master_narration.wav"
POINTER_FILE="$RECORDINGS_DIR/latest_recording.txt"
SYNC_MANIFEST="${SYNC_MANIFEST:-$AUDIO_DIR/../sync_manifest.json}"
SYNC_AUDIO_LIST="$AUDIO_DIR/sync_audio_list.txt"
TRIM_START=0

mkdir -p "$(dirname "$MASTER_AUDIO")" "$(dirname "$FINAL_OUTPUT")"
rm -f "$SYNC_AUDIO_LIST" "$AUDIO_DIR/sync_trim_start.txt"

if [[ ! -f "$CONCAT_FILE" ]]; then
  printf 'Error: Missing %s\n' "$CONCAT_FILE" >&2
  exit 1
fi

if [[ -f "$SYNC_MANIFEST" ]]; then
  python3 - "$SYNC_MANIFEST" "$AUDIO_DIR" "$SYNC_AUDIO_LIST" <<'PY'
import json
import sys
import wave
from pathlib import Path

manifest_path, audio_dir, list_path = [Path(value).resolve() for value in sys.argv[1:]]
data = json.loads(manifest_path.read_text(encoding='utf-8'))
events = sorted(data.get('events', []), key=lambda event: event['start_sec'])
if not events:
    sys.exit(0)

first_file = Path(events[0]['file'])
with wave.open(str(first_file), 'rb') as source:
    channels = source.getnchannels()
    width = source.getsampwidth()
    rate = source.getframerate()

cursor = float(events[0]['start_sec'])
files = []
for index, event in enumerate(events):
    start = float(event['start_sec'])
    gap = max(0.0, start - cursor)
    if gap > 0.02:
        silence = audio_dir / f'sync_silence_{index:03d}.wav'
        with wave.open(str(silence), 'wb') as target:
            target.setnchannels(channels)
            target.setsampwidth(width)
            target.setframerate(rate)
            target.writeframes(b'\0' * int(gap * rate) * channels * width)
        files.append(silence)
    files.append(Path(event['file']))
    # The browser scene can run longer than its narration (for example while
    # a simulated enterprise response streams). Preserve that interval as
    # silence instead of concatenating the next narration clip early. Without
    # this, a 12-minute visual take can be compressed to the 6-minute sum of
    # the voice files and the narration drifts away from the screen.
    audio_end = start + float(event['file_duration_sec']) if 'file_duration_sec' in event else None
    if audio_end is None:
        with wave.open(str(event['file']), 'rb') as source:
            audio_end = start + (source.getnframes() / source.getframerate())
    visual_end = float(event.get('end_sec', audio_end))
    silence_after = max(0.0, visual_end - audio_end)
    if silence_after > 0.02:
        silence = audio_dir / f'sync_silence_after_{index:03d}.wav'
        with wave.open(str(silence), 'wb') as target:
            target.setnchannels(channels)
            target.setsampwidth(width)
            target.setframerate(rate)
            target.writeframes(b'\0' * int(silence_after * rate) * channels * width)
        files.append(silence)
    cursor = max(visual_end, audio_end)

with list_path.open('w', encoding='utf-8') as handle:
    for file_path in files:
        escaped = str(file_path).replace("'", "'\\''")
        handle.write(f"file '{escaped}'\n")
(audio_dir / 'sync_trim_start.txt').write_text(str(events[0]['start_sec']), encoding='utf-8')
PY
  if [[ -f "$AUDIO_DIR/sync_trim_start.txt" ]]; then
    IFS= read -r TRIM_START < "$AUDIO_DIR/sync_trim_start.txt" || true
  fi
fi

if [[ -s "$SYNC_AUDIO_LIST" ]]; then
  CONCAT_FILE="$SYNC_AUDIO_LIST"
fi

printf '==> Step 1: Concatenating audio tracks\n'
ffmpeg -f concat -safe 0 -i "$CONCAT_FILE" -c copy "$MASTER_AUDIO" -y

printf '==> Step 2: Locating screen recording\n'
LATEST_VIDEO=""
if [[ -f "$POINTER_FILE" ]]; then
  IFS= read -r RECORDING_PATH < "$POINTER_FILE" || true
  if [[ -n "${RECORDING_PATH:-}" ]]; then
    if [[ "$RECORDING_PATH" != /* ]]; then
      RECORDING_PATH="$RECORDINGS_DIR/$RECORDING_PATH"
    fi
    if [[ -f "$RECORDING_PATH" ]]; then
      LATEST_VIDEO="$RECORDING_PATH"
    fi
  fi
fi
if [[ -z "$LATEST_VIDEO" ]]; then
  LATEST_VIDEO=$(ls -t "$RECORDINGS_DIR"/*.webm 2>/dev/null | head -n 1 || true)
fi
if [[ -z "$LATEST_VIDEO" || ! -f "$LATEST_VIDEO" ]]; then
  printf 'Error: No recordings found in %s\n' "$RECORDINGS_DIR" >&2
  exit 1
fi
printf 'Using video source: %s\n' "$LATEST_VIDEO"

printf '==> Step 3: Muxing audio and video\n'
OUTPUT_WIDTH="${DEMO_OUTPUT_WIDTH:-1920}"
OUTPUT_HEIGHT="${DEMO_OUTPUT_HEIGHT:-1080}"
AUDIO_DURATION=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$MASTER_AUDIO")
VIDEO_DURATION=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$LATEST_VIDEO")
VIDEO_INPUT_ARGS=(-i "$LATEST_VIDEO")
if [[ "$TRIM_START" != "0" && "$TRIM_START" != "0.0" ]]; then
  VIDEO_INPUT_ARGS=(-ss "$TRIM_START" -i "$LATEST_VIDEO")
  printf 'Trimming %.3fs before the first narration cue\n' "$TRIM_START"
fi

AVAILABLE_DURATION=$(awk -v video="$VIDEO_DURATION" -v trim="$TRIM_START" 'BEGIN { printf "%.3f", video - trim }')
VIDEO_FILTER="scale=${OUTPUT_WIDTH}:${OUTPUT_HEIGHT}:force_original_aspect_ratio=decrease:flags=lanczos,pad=${OUTPUT_WIDTH}:${OUTPUT_HEIGHT}:(ow-iw)/2:(oh-ih)/2:black"
if awk -v audio="$AUDIO_DURATION" -v available="$AVAILABLE_DURATION" 'BEGIN { exit !(audio > available + 0.05) }'; then
  HOLD_DURATION=$(awk -v audio="$AUDIO_DURATION" -v available="$AVAILABLE_DURATION" 'BEGIN { printf "%.3f", audio - available }')
  printf 'Narration runs %.3fs past the end of the recording; holding the final frame\n' "$HOLD_DURATION"
  VIDEO_FILTER="tpad=stop_mode=clone:stop_duration=${HOLD_DURATION},${VIDEO_FILTER}"
fi

FFMPEG_AUDIO_ARGS=()
if [[ "${DEMO_LOUDNORM:-1}" != "0" ]]; then
  FFMPEG_AUDIO_ARGS+=(-af "loudnorm=I=-16:TP=-1.5:LRA=11")
fi

ffmpeg "${VIDEO_INPUT_ARGS[@]}" -i "$MASTER_AUDIO" \
  -c:v libx264 -preset medium -crf 20 \
  -vf "$VIDEO_FILTER" \
  -c:a aac -b:a 192k \
  ${FFMPEG_AUDIO_ARGS[@]+"${FFMPEG_AUDIO_ARGS[@]}"} \
  -pix_fmt yuv420p \
  -t "$AUDIO_DURATION" \
  "$FINAL_OUTPUT" -y

if [[ ! -s "$FINAL_OUTPUT" ]]; then
  printf 'Error: Final output was not created or is empty: %s\n' "$FINAL_OUTPUT" >&2
  exit 1
fi
printf '==> Pipeline complete: %s\n' "$FINAL_OUTPUT"
