# Reference voice: what to record and why

The cloning reference is the single biggest lever on how a generated voice
sounds. It is also the part most easily got wrong, because the failure is
silent — a mediocre reference still produces fluent speech, just not *your*
speech.

## Current sample

`assets/reference_voice.wav` (recorded 2026-12-02), with its transcript in
`assets/reference_voice.txt`:

| Property | Value |
|---|---|
| Duration | 12.80 s |
| Format | mono WAV, 24 kHz, 16-bit, trimmed to the first and last word |
| Levels | peak −2.0 dBFS, RMS −23.7 dBFS |
| Content | the primary script below, read in one take |
| Cloning mode | ICL — the `.txt` sidecar switches it on automatically |

## What it replaced, and why that mattered

The previous sample was 10.21 s at 16 kHz with **nothing above 7 kHz**, and it
opened mid-sentence ("recently underwent WizBot's 1.0 failed launch…") — the tail
end of some business-news narration. It was also used in x-vector mode, because
`voice_clone.py` passed `ref_text=None`.

Two of those mattered more than the rest. Starting mid-sentence meant the model
never heard how a thought *begins*; and x-vector mode is the one Qwen describes as
"only the speaker embedding… cloning quality may be reduced"
([Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS)). The old file is kept at
`assets/archive/reference_voice-16k-legacy.wav` for comparison.

## Two modes, and which one we were using

`Qwen3-TTS-Base` clones in one of two ways:

- **x-vector only** — speaker embedding from the audio, no transcript. Cheap,
  and what `voice_clone.py` was doing because it passed `ref_text=None`.
- **ICL (in-context learning)** — reference audio *plus its verbatim transcript*,
  tokenized together and prepended to the target text. The model treats the pair
  as a worked example of how you speak.

ICL is the intended path, and the MLX implementation supports it
(`use_icl = ref_audio is not None and ref_text is not None` in
`mlx_audio/tts/models/qwen3_tts.py`). We simply never gave it a transcript.

Measured on the *legacy* reference, the gap was small — speaker-embedding cosine
0.978 (x-vector) vs 0.982 (ICL), both close to ceiling, so that metric is
saturated and cannot rank two good clones. Community benchmarks report a larger
gap on normal material (roughly 0.75 → 0.89 speaker similarity), which is
plausible but was not reproduced here. Treat ICL as "the intended mode,
documented as better", not as a measured 15-point win.

**Pronunciation is the reason to care.** In ICL the reference transcript is
literally part of the model's context. A reference that says *watsonx Orchestrate*
correctly is a worked example of that word; an x-vector reference is just a
timbre. This is why writing the reference script in your own working language is
the right instinct — but it only pays off in ICL mode, which we have to switch on.

## What the sources agree on

| Property | Target | Why |
|---|---|---|
| Duration | **10–15 s** | 3 s is the floor; 10–20 s is the documented range; 60 s is the hard cap |
| Longer than 15 s | avoid | more prefill tokens, and reported to cause generation hangs / missing EOS |
| Speakers | exactly one | two voices average into a blend of neither |
| Music / noise | none | the most common cause of a bad clone |
| Reverb | dry, small room | room tone gets baked into every output |
| Delivery | the style you want back | the clone copies pace, energy and emotion, not just timbre |
| Format | mono WAV | stereo is downmixed anyway; lossy codecs add artefacts |
| Sample rate | 24 kHz export | the model runs at 24 kHz; capture at 48 kHz and downsample |
| Transcript | verbatim, same words | ICL conditions on it; a paraphrase teaches the wrong thing |
| Start / end | complete sentences | never open mid-clause |

Sources: [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS),
[Sarvam — preparing reference audio](https://docs.sarvam.ai/api/api-guides-tutorials/voice-cloning/how-to/prepare-reference-audio),
[ocdevel — Qwen3-TTS cloning guide](https://ocdevel.com/blog/20260302-qwen-tts-voice-cloning)
(summarising Alibaba Cloud API limits). Vendor and community guidance, not
peer-reviewed — consistent across all three, which is the useful part.

## The script to record

Record in the voice you want in the demo: calm, mid-pace, explaining something
to one person. Not a news read, not upbeat, not a phone greeting. Keep the same
energy from first word to last — a take that starts flat and ends bright gives
the model mixed signals.

Keep it **universal**. The reference should encode your voice plus the vocabulary
you reach for in *any* demo — IBM product names, and the nouns that carry agent
work. Account-specific words (a customer name, a site, a town) do not belong here:
they change per meeting, and putting them in the reference both dates it and
teaches a cadence for one account only. Handle those per-demo with `tts_text`.

**Primary (≈14 s, 37 words).** The one to use if you want the sweet spot.

> You're looking at watsonx Orchestrate. One front door, a set of agents behind
> it, and every answer traced back to the tool that returned it. AskIBM works the
> same way, and watsonx governance keeps the audit trail.

**Extended (≈28 s, 74 words).** More vocabulary, still under the 30 s that most
wrappers trim at.

> You're looking at watsonx Orchestrate. One front door, and behind it a set of
> agents, each owning a single job: a workflow, a retrieval, an approval. Every
> answer comes back traced to the tool that returned it, so nothing is invented.
> AskIBM runs the same way inside IBM. watsonx governance watches the models,
> watsonx data holds the records, and Granite does the reasoning underneath.
> When it's ready, it deploys into a region you choose.

Between them these cover the words that recur across IBM demos — orchestrator and
agent, workflow / retrieval / approval, tool and answer, model and record, deploy
and region — plus the brand tokens (`watsonx`, `Orchestrate`, `AskIBM`, `Granite`)
that a model otherwise has to guess from spelling.

Two rules for editing it:

- Say `watsonx governance`, not "watsonx dot governance". The sidecar transcript
  must match what you actually said, word for word.
- Do not add a term you would stumble over. The reference teaches your habits
  indiscriminately — including a habit of rushing a word you find awkward.

## How to record it

1. Quiet room, soft furnishings, door shut. Avoid a kitchen or a glass-walled
   office — reverb is the defect you cannot hear in the moment and cannot remove
   afterwards.
2. Mic 15–20 cm away, slightly off-axis so plosives miss the capsule. Same
   distance for every take.
3. Record at 48 kHz / 24-bit if the interface allows, mono, peak around −6 dBFS.
4. Read the whole paragraph without stopping. If you fluff a word, start again —
   do not punch in mid-sentence, the edit is audible to the model.
5. Do three takes. Pick by listening on headphones, not by looking at the meter.
6. Trimming: cut the lead-in and tail to the first and last word, keep ~100 ms
   of room either side. Do not fade.

Then normalise and export:

```bash
ffmpeg -i take.m4a -ac 1 -ar 24000 -c:a pcm_s16le -af "volume=+2.5dB" \
  assets/reference_voice.wav
```

Match the peak rather than running loudness normalisation. A 13 s clip is too
short for single-pass `loudnorm` to settle, and it pumps the level while it
searches; a fixed gain to about −2 dBFS leaves the performance untouched.
Measure first, then pick the gain — do not hard-code the number above.

Write the exact words spoken to `assets/reference_voice.txt`. That sidecar is what
switches cloning into ICL mode — `voice_clone.py` looks for it next to the WAV.

## Checking the result

Transcribe the new reference and diff it against the sidecar before trusting it;
if the model and the transcript disagree, ICL teaches the wrong mapping.

```bash
.venv-mlx/bin/python -c "
import mlx_whisper
print(mlx_whisper.transcribe('assets/reference_voice.wav',
      path_or_hf_repo='mlx-community/whisper-large-v3-turbo')['text'])"
```

Whisper mangles proper nouns on the way out — it heard `watsonx` as "WatsonX",
"Watsonix" and "Watsunk's" on the same audio. Compare words and order, not
spelling, and confirm any disputed term by ear in a single-cue render.

## What a new reference does to an existing cut

Changing the reference changes timing, not just timbre, and the video was cut for
the old clip. Measured on the 2026-12-02 sample:

- **ICL output opens with 0.43–0.69 s of silence** copied from the reference's
  onset. Placed at a cue boundary that means every line speaks half a second late.
  `fit_audio.py` trims it to 0.04 s.
- **ICL output runs faster than the reference itself** — 3.0–3.8 words/sec against
  2.9 in the clip — and the cut was authored for about 2.6. Filling the old windows
  needs 0.80–0.91 `atempo`, so the slowdown is applied uniformly rather than
  clamped cue by cue.
- **Sampling occasionally drops a word.** Two cues came back saying "a question"
  instead of "the question", and "Help Yourself program" instead of "…part".
  `retake.py` generates several takes, transcribes each, and keeps the one that
  matches the script — scoring fuzzily, because Whisper splits `workstreams` into
  "work streams".

Regenerate the whole take when the reference changes; do not patch single cues,
or the timbre shifts mid-video.

## Still open

The reference fixes *timbre and habit*. It does not guarantee a specific word is
pronounced correctly — that is a text-side problem, handled by respelling the
TTS input while captions keep the real spelling.

`tts_text` is now wired: `voice_clone.py` synthesizes `tts_text` when a cue has
one and falls back to `text`, so captions never change. The CNRL demo uses it on
cue 1 to say "Watson X Orchestrate" while the caption still reads
`watsonx Orchestrate` — see `demo/voice/pronunciation-test/` for the candidate set
that produced that choice.
