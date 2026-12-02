---
name: happy-path
description: Use when creating a narrated product demo video along a single happy path — writing the script, recording the browser walkthrough, cloning the operator's voice with Qwen3-TTS, and cutting the picture to the narration.
---

# Skill: happy path product demos

## Purpose

Turn one route through a product into a short narrated video: a script worth
watching, a real browser recording, narration in the operator's own cloned voice,
and a verified MP4.

Three things decide whether the result is good, in this order:

1. **The script.** A bad script renders beautifully and is still a bad video. Read
   `assets/SCRIPT.md` before writing a word — it covers the arc, the words-per-second
   budget, and the constructions that make narration sound generated.
2. **The reference voice.** Cloning copies cadence and energy, not just timbre, so a
   poor reference produces fluent speech that is not the operator. Read
   `assets/REFERENCE-VOICE.md` before recording one.
3. **The cut.** The picture bends to the voice, never the other way round. Slowing
   an operator's own read to fill air is the one distortion a listener always hears.

## Files

```
assets/SCRIPT.md             how to write the script (start here)
assets/REFERENCE-VOICE.md    how to record the reference, and why it matters
assets/reference_voice.wav    operator reference sample (+ .txt transcript sidecar)
scripts/voice_clone.py        Qwen3-TTS synthesis, MLX or PyTorch, ICL or x-vector
scripts/prepare_clips.py      trim lead-in/tail off each synthesized clip
scripts/run_demo_template.js  Playwright recorder template
scripts/retime.py             cut the picture to the narration's natural length
scripts/revoice.py            build + normalise the master, mux onto the picture
scripts/captions.py           burn caption plates, write a sidecar SRT
scripts/retake.py             re-roll cues where sampling dropped a word
scripts/mux.sh                simple FFmpeg mux for recorder output
scripts/setup_env.sh          backend-aware macOS/Linux and Node setup
```

```bash
SKILL_DIR="$HOME/.config/opencode/skills/happy-path"
```

## Protocol

### 1. Write the script

Draft the cues against `assets/SCRIPT.md`. The output is `output/cues.json`, an
array of `{ "id": "cue_01", "text": "..." }`.

Budget **2.5 words per second** of video: a 90-second piece is about 225 words.
Most first drafts are 40% too long. Trim until the checklist at the end of
`SCRIPT.md` passes.

Where the spoken form differs from the on-screen spelling — a brand name, an
acronym, a date — add **`tts_text`** to that cue. The synthesiser speaks
`tts_text`; the captions burn `text`. This is how a cue can read "watsonx
Orchestrate" and still be said "Watson X Orchestrate".

### 2. Prepare the voice

```bash
bash "$SKILL_DIR/scripts/setup_env.sh"
```

**Use 1.7B.** `Qwen3-TTS-12Hz-1.7B-Base-bf16` is the stronger clone and needs about
3.5 GB; 0.6B exists only for speed or A/B comparison. Both run on MLX on Apple
Silicon.

**Always run in ICL mode.** MLX takes one of two paths: with a reference
transcript it shows the model the audio *and its words* together as a worked
example (ICL), which is the intended path and the only one that carries
pronunciation and speaking style across. Without a transcript it falls back to
x-vector only, which Qwen documents as reduced quality. Point `--ref-transcript`
at a text file, or drop a `.txt` sidecar next to the WAV and it is picked up
automatically. The transcript must be **verbatim** — ICL degrades quietly if it
is not.

The reference should be 10–20 s of clean, single-speaker speech that *starts* on a
sentence. See `assets/REFERENCE-VOICE.md` for the script to read, the levels, and
the measured consequences of getting it wrong.

### 3. Synthesize

```bash
if [[ "$(uname -s)" == "Darwin" && "$(uname -m)" == "arm64" ]]; then
  PYTHON="$SKILL_DIR/.venv-mlx/bin/python"; BACKEND_ARGS=(--backend mlx)
else
  PYTHON="$SKILL_DIR/.venv/bin/python"; BACKEND_ARGS=(--backend pytorch)
fi

"$PYTHON" "$SKILL_DIR/scripts/voice_clone.py" \
  --cues ./output/cues.json \
  --ref-audio "$SKILL_DIR/assets/reference_voice.wav" \
  "${BACKEND_ARGS[@]}" --model-size 1.7B
```

Do not silently replace Qwen output with system speech; that would not use the
operator's voice.

### 4. Record the picture

Copy `scripts/run_demo_template.js` to `./output/run_demo.js` and replace
`runProductWorkflow` with the target's navigation, selectors, authentication and
clicks. The template exposes `waitForScene(page, scene)` and
`runCue(page, timings, cueId, {scene})`; use them instead of bare
`page.waitForTimeout`. A cue starts only after its destination heading, region,
selector or URL is visible.

The recorder writes each cue's measured start and end to
`output/sync_manifest.json` and fails immediately if a cue id has no audio entry.
`DEMO_ACTIONS` entries may also carry `type` (text typed after the click) and
`press` (a key or combination pressed after the click).

Keep cue order aligned with visual order, and never begin the next line while the
previous screen is still loading:

```js
await runCue(page, timings, 'cue_01', {scene: {role: 'heading', name: /Good morning/}});
await cursor.click(page.getByRole('tab', {name: 'Adoption'}));
await runCue(page, timings, 'cue_02', {scene: {role: 'tab', name: 'Adoption'}});
```

Complete interactive authentication in an unrecorded context first. The recorder
uses a 2000x1125 viewport and matching frame by default, then scales to
1920x1080; override with `DEMO_VIEWPORT_WIDTH` / `DEMO_VIEWPORT_HEIGHT`.

### 5. Cut the picture to the voice

This is the step that most affects how the result feels, and the one people skip.

```bash
# trim lead-in and tail off each clip (no time-stretching, deliberately)
"$PYTHON" "$SKILL_DIR/scripts/prepare_clips.py" \
  --clips ./output/audio --out ./output/clips

# rebuild the timeline around the clips' natural length
"$PYTHON" "$SKILL_DIR/scripts/retime.py" \
  --video ./output/take.mp4 \
  --manifest ./output/sync_manifest.json \
  --clips ./output/clips \
  --out ./output/picture.mp4 \
  --out-manifest ./output/sync_manifest_retimed.json

# build the master and mux it onto the new picture
"$PYTHON" "$SKILL_DIR/scripts/revoice.py" \
  --manifest ./output/sync_manifest_retimed.json \
  --video ./output/picture.mp4 \
  --out ./output/final.mp4

# burn captions from the same timeline
"$PYTHON" "$SKILL_DIR/scripts/captions.py" \
  --video ./output/final.mp4 --out ./output/final_captions.mp4 \
  --manifest ./output/sync_manifest_retimed.json \
  --cues ./output/cues.json --srt ./output/final.srt
```

`retime.py` removes only runs of frames that do not change, keeps each scene's
incoming transition, and holds the last frame rather than letting a scene run
shorter than its line. Every candidate cut is measured across its two joining
frames, so a slow fade — still on every frame, but drifting — is not sped up into
a jump. If the clips are faster than the take was cut for, this shortens the
video; it never slows the narration.

`revoice.py` two-pass normalises loudness (single-pass `loudnorm` undershoots on
quiet, peaky narration) and pads the audio to the picture, because a shorter
audio stream truncates the video in any later `-shortest` pass.

If a cue came back saying the wrong word, re-roll just that one:

```bash
"$PYTHON" "$SKILL_DIR/scripts/retake.py" cue_02 cue_07 --out-dir ./output/audio
```

It generates several takes, transcribes each, and keeps the one that matches the
script, scoring fuzzily because Whisper splits "workstreams" into "work streams".
Then re-run stops 5 from `prepare_clips.py` down — a new take changes the timing.

For a recording where the take is already cut to the narration's length (the
recorder's own output), `scripts/mux.sh` is enough:

```bash
bash "$SKILL_DIR/scripts/mux.sh" ./output/audio ./output/recordings ./output/final_demo.mp4
```

### 6. Verify

Do not verify by ear alone.

```bash
# container and streams
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height \
  -of default=noprint_wrappers=1 ./output/final.mp4

# loudness: aim for -16 LUFS, true peak under -1.5 dBFS
ffmpeg -hide_banner -nostats -i ./output/final.mp4 \
  -af ebur128=framelog=quiet -f null /dev/null 2>&1 | grep "I:"
```

Then transcribe the finished audio and diff it word for word against
`cues.json`. Whisper will hallucinate over trailing silence — check that the
region is silent before chasing it, and ignore anything past the last cue.

## Requirements

- Python 3.11+ with `venv`. Prefer 3.11/3.12 on the PyTorch path.
- FFmpeg and Node.js/npm on `PATH`.
- ~4 GB free for the 1.7B weights plus its isolated environment.
- A clean 10–20 s reference recording with a verbatim transcript.
- A target URL and, where not public, test credentials.

## Troubleshooting

- `externally-managed-environment`: use `setup_env.sh`; never install into the
  system Python.
- MLX and PyTorch both required: keep `.venv-mlx` and `.venv` separate.
- `ref_text is required`: the PyTorch backend always needs `--ref-transcript`;
  on MLX, add a `.txt` sidecar to get ICL instead of x-vector.
- Clone sounds fluent but unlike the operator: the reference is the cause. Check
  it opens on a sentence, is 10–20 s, and that the transcript is verbatim.
- Narration starts late on every cue: ICL copies the reference's onset.
  `prepare_clips.py` trims it; if it is still late, the reference begins with a
  long silence.
- Words dropped or swapped in one cue: `retake.py`.
- Video shorter than the narration: `revoice.py` pads to the picture; a custom
  mux must too, or `-shortest` will truncate.
- Captions drift by the end: they were generated against the pre-re-cut
  manifest. Use `sync_manifest_retimed.json`.
- Model download or memory failure: confirm disk space and retry; 0.6B is the
  fallback for a constrained machine, not the default.
- TTS import errors after a long gap: dependencies are unpinned upstream, so
  `mlx_audio` APIs move. Re-run `setup_env.sh --force`.

## Execution notes

- Audio durations are generated before recording and read from
  `output/timing_manifest.json`.
- `runCue` waits for visible content before starting narration, and records the
  actual interval in `output/sync_manifest.json`.
- Navigation gaps are preserved as silence between clips, so the next line never
  starts over a loading screen.
- The Playwright template scrolls smoothly and draws a click ripple; it does not
  transform or zoom the page body, which keeps long pages and nested scroll
  containers stable.
- `mux.sh` uses the pointer file when present, otherwise the newest WebM, and
  trims pre-roll before the first cue.
- After changing this skill, restart opencode so the updated skill is loaded.
