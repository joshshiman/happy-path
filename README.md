# happy-path

Ask your coding agent for a product demo video. It writes the narration, drives a real browser through your app, and hands you a narrated 1080p MP4 with a synthetic cursor and a cloned voice.

The agent does the work. You describe the app.

## Use it

Install the skill once (see [Install](#install)), then open your agent in your app's repo and ask for a demo in plain language:

```text
make a 60 second narrated demo of the reporting dashboard
```

```text
record a walkthrough of the signup flow, three or four sentences
```

That's the whole interface. The agent inspects the running app, drafts the narration, finds the selectors, syncs the voice to each screen, and delivers `output/final_demo.mp4`.

**The one thing only you can provide** is a 10–20 second sample of your own voice, saved once as `assets/reference_voice.wav` with its transcript beside it. The agent cannot record that for you. Everything after that is the agent's problem.

## Install

Install the toolchain once, if you don't have it:

```bash
brew install python@3.12 node ffmpeg
```

On macOS, get 3.12 ahead of any other Python on your `PATH` before going further:

```bash
echo 'export PATH="/opt/homebrew/opt/python@3.12/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

Then install the skill, into whichever directory your agent reads skills from:

```bash
# opencode
git clone https://github.com/joshshiman/happy-path.git ~/.config/opencode/skills/happy-path
bash ~/.config/opencode/skills/happy-path/scripts/setup_env.sh

# Claude Code
git clone https://github.com/joshshiman/happy-path.git ~/.claude/skills/happy-path
bash ~/.claude/skills/happy-path/scripts/setup_env.sh
```

Then fetch Chromium for the recorder:

```bash
cd ~/.config/opencode/skills/happy-path && npx playwright install chromium
```

That creates a Python environment, installs the model dependencies, and downloads Chromium. It takes a few minutes and needs about **4 GB of disk** for the TTS model.

**Prerequisites:** Python 3.11+ (3.12 recommended; newer releases may lack PyTorch wheels on some platforms), Node.js 20+, and FFmpeg. On Apple Silicon the pipeline runs on MLX and is fast; elsewhere it uses PyTorch and falls back to CPU, which is slow.

To update an existing install:

```bash
(cd ~/.config/opencode/skills/happy-path && git pull)
```

`setup_env.sh` is idempotent — it skips work when the environments already exist. Pass `--force` to rebuild from scratch:

```bash
bash ~/.config/opencode/skills/happy-path/scripts/setup_env.sh --force
```

Restart your agent after updating so it reloads the skill.

## Voice sample

Record yourself speaking normally for **10–20 seconds** and save it as `assets/reference_voice.wav` in the skill directory, with the exact words you said in `assets/reference_voice.txt`.

```bash
ffmpeg -i ~/Desktop/my_voice.m4a -ac 1 -ar 24000 -c:a pcm_s16le \
  -af "volume=+2.5dB" ~/.config/opencode/skills/happy-path/assets/reference_voice.wav
```

Three things matter more than the audio quality:

- **Start on a sentence.** A clip that begins mid-thought teaches the model an onset with no beginning.
- **10–20 seconds.** Three is the floor, sixty is the hard cap, and longer clips start to cause generation hangs.
- **The transcript must be verbatim.** With it, the model runs in ICL mode — it sees your audio and your words together as a worked example. Without it, it falls back to x-vector only, which the Qwen docs describe as reduced quality. Matching exactly matters; this is not a hint.

Both files are ignored by Git. The voice is yours, and it should not end up in a repo.

`assets/REFERENCE-VOICE.md` has the script to read, the level targets, and what the clone does and does not copy.

## Writing the script

This is the part that decides whether the video is worth watching, and the part
most tools skip. `assets/SCRIPT.md` covers it in full; the short version:

- Open on a person, a place, and one task. Not a product intro, not an architecture slide.
- Show the finished result by the second beat. "Do the Last Thing First."
- Make one claim the viewer can check on screen, and say it once.
- Budget **2.5 words per second** — a 90-second video is about 225 words.
- **The footage has a floor.** A script shorter than the footage does not make a
  shorter video, it makes the same video with silence in it. Write to the floor.
- **Say what it is.** A file that opens alone has to introduce itself: the cost,
  the product named once, the first action it takes. About 30 words.
- 10–14 words per sentence, one idea each, contractions, present tense.
- Never "not just X, but Y", never a triad, never an em dash.

## What the agent does

The pipeline behind a single request. You can read this to know what the agent is up to, or to sanity-check a result.

| Step | What happens |
| --- | --- |
| 1. Draft cues | Reads the running app, picks the scenes worth showing, and writes one narration sentence per scene. |
| 2. Synthesize | Generates each sentence in your cloned voice. Happens *before* recording, so the recorder knows how long each clip runs. |
| 3. Write the workflow | Copies the recorder template and fills in your app's real navigation and selectors, pairing every cue with the scene it should wait for. |
| 4. Record | Drives a real Chromium window, with a visible cursor and click effects, and records when each cue actually started and ended. |
| 5. Trim clips | Cuts the lead-in and tail off each clip so its first word lands on its cue. |
| 6. Re-cut the picture | Rebuilds the timeline around the clips' natural length, removing only frames that do not change. |
| 7. Mix and caption | Normalises loudness, muxes onto the picture, burns captions, writes a sidecar SRT. |
| 8. Verify | Produces a 1920x1080 H.264/AAC MP4 and checks the duration, levels, and transcript. |

The round trip in steps 2 and 4 is what makes the sync work: audio is generated first, then the recording reports back when each line actually played. Step 6 is what makes it sound like a person rather than an announcement — see below.

### Why the picture moves, not the voice

If the narration comes back faster or slower than the take was cut for, there are two ways to reconcile them: stretch the voice, or re-cut the picture.

Stretching the voice is the easy one and it is wrong. The narration is the operator's own read, so slowing it 10–20% is the one distortion a listener always hears, and it is being applied to make room for air.

`retime.py` takes the time out of the picture instead, under three rules: never remove a frame that changes, keep each scene's incoming transition, and never let a scene run shorter than its line. A slow fade passes a per-frame "still" test and still reads as a jump when removed, so every candidate cut is measured across its two joining frames and backed off until it is invisible. On a real 93-second take that recovered 10 seconds with no frozen frames and no narration touched.

## Driving it by hand

Rarely needed. If you want to run a single stage yourself, or you are debugging a bad result:

```bash
SKILL=~/.config/opencode/skills/happy-path
APP=/path/to/your/app

# 1. your narration, one sentence per scene, in the app repo
mkdir -p "$APP/output" && echo '[
  { "id": "cue_01", "text": "Welcome to the reporting dashboard." },
  { "id": "cue_02", "text": "Here is the workflow you can automate." }
]' > "$APP/output/cues.json"

# 2. synthesize. The venv lives in the skill dir; the output goes to the app.
if [[ "$(uname -s)" == "Darwin" && "$(uname -m)" == "arm64" ]]; then
  PY="$SKILL/.venv-mlx/bin/python"
else
  PY="$SKILL/.venv/bin/python"
fi
cd "$APP"
"$PY" "$SKILL/scripts/voice_clone.py" \
  --cues output/cues.json \
  --ref-audio "$SKILL/assets/reference_voice.wav" \
  --model-size 1.7B

# 3. record. Needs DEMO_URL and a customized output/run_demo.js.
DEMO_URL="http://localhost:3000" node output/run_demo.js

# 4. fit the picture to the voice, then mix and caption
"$PY" "$SKILL/scripts/prepare_clips.py"  --clips output/audio --out output/clips
"$PY" "$SKILL/scripts/retime.py"         --video output/recordings/take.mp4 \
      --manifest output/sync_manifest.json --clips output/clips \
      --out output/picture.mp4 --out-manifest output/sync_manifest_retimed.json
"$PY" "$SKILL/scripts/revoice.py"        --manifest output/sync_manifest_retimed.json \
      --video output/picture.mp4 --out output/final_demo.mp4
"$PY" "$SKILL/scripts/captions.py"       --video output/final_demo.mp4 \
      --out output/final_demo_captions.mp4 \
      --manifest output/sync_manifest_retimed.json \
      --cues output/cues.json --srt output/final_demo.srt
```

The recorder must live at `output/run_demo.js` in the app repo and be run from that repo's root — it resolves `output/` relative to itself.

If the take is already exactly as long as the narration (the recorder's own output, no re-cut needed), `scripts/mux.sh` does the last two steps in one call:

```bash
bash "$SKILL/scripts/mux.sh" output/audio output/recordings output/final_demo.mp4
```

## Environment variables

Set these in the target app's environment before asking for a demo. The agent handles them unless you need something unusual.

| Variable | Default | What it does |
| --- | --- | --- |
| `DEMO_URL` | — (required) | The app to record. |
| `DEMO_HEADLESS` | `0` | Set to `1` to hide the browser window. |
| `DEMO_VIEWPORT_WIDTH` | `2000` | Page width. Override for very wide layouts. |
| `DEMO_VIEWPORT_HEIGHT` | `1125` | Page height. |
| `DEMO_ACTIONS` | — | JSON actions (`{selector, cue, waitForBefore, waitForAfter, type, press}`) if you'd rather not let the agent edit the template. `type` types text into the target; `press` presses a key or key combination. |
| `DEMO_OUTPUT_WIDTH` | `1920` | Final video width. |
| `DEMO_OUTPUT_HEIGHT` | `1080` | Final video height. |
| `DEMO_LOUDNORM` | `1` | Set to `0` to disable narration loudness normalization. |
| `SYNC_MANIFEST` | `output/sync_manifest.json` | Override the sync manifest path. |

The page is recorded at 2000x1125 so wide layouts don't clip at the right edge, then scaled to 1920x1080 in the final file. Non-16:9 viewports are letterboxed rather than stretched, and if the narration runs past the end of the recording the last frame is held while it finishes.

## How it fits together

```mermaid
flowchart LR
    Request[Plain-language request] --> Cues[Cues JSON]
    Voice[Reference voice WAV\n10-20 seconds + transcript] --> TTS[Qwen3-TTS 1.7B\nICL voice cloning]
    Cues --> TTS
    TTS --> Audio[Narration WAV files]
    TTS --> Manifest[Timing manifest JSON]
    Manifest --> Playwright[Playwright\nChromium recorder]
    Target[Target web app] --> Playwright
    Playwright --> Sync[Sync manifest\nmeasured cue intervals]
    Playwright --> Recording[Screen recording\nWebM]
    Audio --> Trim[prepare_clips.py\ntrim lead-in]
    Sync --> Trim
    Recording --> Retime[retime.py\ncut picture to voice]
    Trim --> Retime
    Retime --> Revoice[revoice.py\nmix + loudness]
    Revoice --> Captions[captions.py\nburn + SRT]
    Captions --> Video[Final demo\nH.264/AAC MP4]
    Video --> Verify[FFprobe + transcript check]
```

## Troubleshooting

**A demo came out with narration over the wrong screens** — cue order didn't match the visual order. Ask the agent to re-check the pairing, or edit `output/run_demo.js` so each `runCue` waits on the scene it narrates.

**The final video is shorter than you expected** — check which stage truncated it. `revoice.py` pads the audio to the picture, but a hand-rolled mux without that padding will cut the video to the audio length via `-shortest`.

**Captions drift further behind as the video plays** — they were generated against the pre-re-cut manifest. Pass `sync_manifest_retimed.json`, not `sync_manifest.json`.

**Every line starts about half a second late** — ICL cloning copies the onset of the reference clip. `prepare_clips.py` trims it; if it persists, your reference starts with a long silence.

**One sentence says the wrong word** — sampling dropped or swapped it. `scripts/retake.py cue_02` generates several takes, transcribes each, and keeps the one that matches the script.

**`externally-managed-environment`** — something installed into system Python. Use `scripts/setup_env.sh`; it makes its own venv.

**Torch import errors, or `backcompat`** — the Python is too new. Install 3.12, delete the venv, and rerun `scripts/setup_env.sh`.

**Narration takes forever** — running on the CPU PyTorch path. On a Mac, make sure the agent is using `.venv-mlx`, not `.venv`.

**Voice sounds wrong** — almost always the reference, not the model. Check it opens on a sentence, is 10–20 seconds, and that the transcript matches it word for word.

**`No recordings found`** — the recorder didn't finish, or the mux ran from the wrong directory. Check that `output/recordings/*.webm` exists.

**Model download fails** — check free disk space, clear an old `~/.cache/huggingface`, retry. 0.6B is the fallback for a constrained machine, not the default.

## Project layout

| Path | Purpose |
| --- | --- |
| `SKILL.md` | The skill definition the agent reads. The source of truth. |
| `assets/SCRIPT.md` | How to write the script: the arc, the word budget, the tics to avoid. |
| `assets/REFERENCE-VOICE.md` | How to record the reference, and what the clone copies. |
| `.claude/skills/happy-path.md` | Entry point for when you work inside this repo. Points at `SKILL.md`. |
| `scripts/setup_env.sh` | Creates the Python environment and installs Node dependencies |
| `scripts/voice_clone.py` | Generates narration audio and timing manifests with Qwen3-TTS |
| `scripts/prepare_clips.py` | Trims lead-in and tail off each clip |
| `scripts/retime.py` | Re-cuts the picture to the narration's natural length |
| `scripts/revoice.py` | Builds and normalises the master, muxes it onto the picture |
| `scripts/captions.py` | Burns caption plates and writes a sidecar SRT |
| `scripts/retake.py` | Re-rolls cues where sampling dropped a word |
| `scripts/run_demo_template.js` | Recorder template with synthetic cursor, click effects, and cue timing |
| `scripts/mux.sh` | Aligns narration with the recording and muxes the final MP4 |
| `output/` | Everything generated. Ignored by Git. |

## Credits

The demo structure draws on Peter Cohan's *Great Demo!* ("Do the Last Thing First"), Gong's analysis of 67,149 recorded demos, 2Win's Tell-Show-Tell, and Motion's study of 1,750 B2B demo videos. The writing guidance in `assets/SCRIPT.md` cites its sources.
