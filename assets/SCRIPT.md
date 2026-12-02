# Writing a happy path demo

How to write the narration for a short product demo before any of it gets
recorded. The pipeline downstream will happily render a bad script; it just
renders it well. This is the part that decides whether the video is worth
watching.

## What "happy path" means

One route through the product, no branches, chosen because a first-time viewer
takes exactly that route to first value. The term comes from platform
engineering — Spotify's "opinionated and supported" path, Red Hat's "optional,
transparent, extensible" one — and is used interchangeably with "happy path".
The operational consequence is the important bit: **what you leave out is the
argument**. A demo that shows one clean route makes the product look learnable.
A demo that shows everything makes it look like work.

## The arc

Six beats, in this order. Roughly 1.5–2.5 s per beat-second is spent before the
screen matters.

| # | Beat | Job | Screen |
|---|---|---|---|
| 0 | **Situation** | a person, a place, one task | the thing they are staring at |
| 1 | **The ask** | the request in the user's own words | the request as typed/said |
| 2 | **The answer** | the finished artefact, early | the result, already rendered |
| 3 | **Proof** | one claim the viewer can verify | point at the exact field |
| 4 | **Second act** | the harder version of the same job | the parallel/scale case |
| 5 | **Close** | outcome, then one action | the settled end state |

**The answer arrives at beat 2, not beat 5.** Peter Cohan's rule is "Do the Last
Thing First": show the photograph of the finished dish before the recipe.
Customers look at the end result and decide in seconds whether it is
interesting. Gong's analysis of 67,149 recorded demos found the winning
structure is "upside down" — payoff before setup — and that the opening act
never contains a corporate overview, a product intro, or architecture slides.

**Beat 0 is not optional and not an org chart.** Open on a human with a name, a
place, and one task. Linear invents a rideshare company; Stripe casts "Cursor
sending an invoice to Vercel". The system's shape — how many agents, which
orchestrator — arrives only once the viewer wants to know.

### The film still has to introduce itself

"No product intro" is advice about *slides*, and it gets over-applied. Gong's
finding rules out a corporate overview and an architecture diagram; it does not
rule out saying what the thing is. A video that opens mid-scene assumes someone
is talking over it. A file that gets opened alone has to answer "what am I
watching, and why" inside the first fifteen seconds, or the viewer supplies their
own answer and leaves.

The shape that works is three moves, in this order, in about 25–35 words:

1. **The cost.** What the job takes today, in the viewer's terms — "answering a
   workforce question takes a week of email."
2. **The product, named once.** "Let me show you watsonx Orchestrate." Not a
   category, not a value proposition. The name, because they will hear it again.
3. **The first action it takes.** The concrete end-to-end step that separates the
   product from a chatbot: "An agent checks the training portal, books the course
   and opens the case."

Then the demo starts. What this is *not* is "in this video we'll explore three
ways…" — an agenda is a slide with a voice. The viewer learns the shape from
watching the actions named in move 3, not from a list of them.

**Do not confuse scale with structure.** Counting the parts ("five agents behind
one front door") is architecture, and it means nothing before the viewer knows
what the five do. If a number has to appear, make it a count of outcomes ("two
examples"), not a roster of components.

**Check claims against the frames, not against the schema.** A line can be true
of the product and false on the screen it plays over. "The two missing ones each
name an owner" when the answer shows one shared `Owner:` line is worse than a
vaguer sentence, because a viewer who looks will catch it. Load a frame from each
cue and read the caption against it before you render audio. Weaker English that
is visibly true beats stronger English that is not.

**Beat 3 must be checkable on screen.** Intercom's Fin demo says "hover over the
source… Finn will highlight the exact passage it pulled from, so you can validate
it." That is the whole difference between a claim and a proof. State the claim
once, right where the viewer can see it, and never restate it.

**The boring part is handled by naming the absence it removes.** Linear: "there's
an indicator positively telling me the update's actually missing — I don't have
to go hunting through my email." Not a walkthrough of the indicator; the absence
of the hunt.

## Words per second

Speaking rates, measured:

| Context | wpm | words/sec |
|---|---|---|
| Median presentation (32,809 samples) | 111 | 1.85 |
| Presentations scoring 8+/10 | 138 | 2.30 |
| Conversational / audiobook | 150–160 | 2.5–2.7 |
| Recommended for most talking | 120–160 | 2.0–2.7 |

Plan at **2.5 words per second** and check against the real render. A 90-second
video is about **225 words of narration**, total. That is short. Most first
drafts are 40% too long, and the trimming is where the writing happens.

Twelve cues at ~62 s of speech is ~225 words — the CNRL demo, at 3.6 words per
second in that voice. That is the right order of magnitude for a 60–90 s piece,
and it shows why the 2.5 wps budget is a planning figure rather than a limit:
measure the voice, then measure each cue.

Motion's analysis of 1,750 B2B demo videos: **60–90 seconds** was the sweet spot,
27% of them reached top-quartile engagement against 11% of sub-30-second videos.

### The footage has a floor, and the script has to fill it

Screen recordings do not compress on demand. A cursor moves, an agent animation
runs, a caret blinks — so the re-cut can only reclaim *still* frames, and in a
busy UI there are few. On a real 93-second take, 12 seconds were recoverable. The
picture had a floor at about 80 seconds whatever the narration said.

The consequence is the opposite of the usual advice. **Cutting words from a
script that already matches its footage does not make a shorter video — it makes
the same video with silence in it.** A rewrite that halved the word count left 37
seconds of nobody talking, including 7.8 seconds staring at a finished case,
because the scenes were built around 7–8 second lines.

So: write to the measured floor, not to a round number. If you have no
measurement yet, two ways to get one.

- **Before recording**, treat every scene as needing at least as long as its line
  plus a beat, and assume the footage will not shrink. Sum the scene lengths you
  plan; that is your video.
- **After recording**, run the re-cut and read the `air` column. If any cue's line
  is more than about a second shorter than its scene, the script is too thin —
  add a sentence rather than accepting the gap.

A line longer than its scene is the other failure: the picture freezes on its
last frame while the narration finishes. Neither direction is subtle to a viewer.

### A line can fit the time and not the frame

Thirty-three words in an 11-second scene is *within* budget and still too much,
because captions wrap. At three lines the plate covers the bottom third of the
screen — which, on a screenshot of cards or a table, is where the content the
line is describing sits. It happened: a 33-word introduction covered the
descriptions on the bottom row of agent cards, including the one belonging to the
transfer agent it named. The card titles stayed visible above the plate, which is
why the frame is still usable and the caption is still too tall.

There is no formula for this. Look at the frame, estimate the wrap at the caption
width (about 60–70 characters per line at 1080p), and check what the third line
lands on. If it lands on the subject, the line is too long whatever the clock
says, and the fix is a shorter sentence or a different scene — not a smaller
font.

## Sentence rules

1. **10–14 words per sentence.** Average 15–20 is the ceiling for plain language
   generally; for audio, go shorter. Hard cap around 35.
2. **One idea per sentence.** Noun, verb, object, stop. If it needs a semicolon,
   it is two sentences.
3. **Contractions everywhere** except deliberate emphasis ("that *is* the point").
4. **Pick a voice and keep it: "you" or "I".** Second person is the listener —
   "you ask for the next step". First person is the presenter — "I ask once, and
   an agent checks the training portal". Both work; mixing them inside one film
   does not. See "Who is talking" below.
5. **Vary length hard.** Two short sentences, then one longer one. Flat length is
   what sounds generated even when every word is fine.
6. **No em dashes, semicolons, parentheses, or slashes.** A listener hears a
   stumble, not an aside.
7. **Numbers as spoken.** "about a hundred", "under two seconds", "version four
   point one". Never "1,750" or "4h".
8. **Expand an acronym the first time, then keep the name identical.** If it is
   not sayable out loud, it is not sayable in the narration.
9. **Front-load the claim.** It lands in the first six words or not at all.
10. **Keep it unreadable without the picture.** If the words stand alone as an
    explanation, the video is redundant — that is the signature of a demo that is
    really a slide.
11. **One breath per cue.** If you cannot say it in one breath, it is two cues.
12. **End on a full stop, not a summary.** Resolve and stop.

### Who is talking

Two voices work.

- **Second person** ("you") — the default in this guide. It addresses the viewer,
  which is right for a video that is being watched rather than presented.
- **First person** ("I") — the presenter narrating their own walk through the
  product. It is how someone actually demos, and it makes the narration sound
  spoken rather than written. Use it when the video will be played with a person
  in the room, and when the presenter is the one doing the asking on screen.

First person has one trap. **If "I" narrates, a named third party cannot appear
one sentence later** — "I ask once" followed by "So Jordan asks it in the chat"
splits the voice in two. Either the on-screen person is "I", or they are "the
engineer" with no name at all. The name is rarely worth it: it is on screen
already, and a name costs the viewer a character to track.

Third person throughout — "Jordan asks it in the chat" — is the one voice that
does not work. It is written prose wearing a voiceover, and it is the clearest
tell that a script was drafted rather than spoken. Read the line aloud: nobody
says a third party's name about something they are doing on screen.

## The tics that read as synthetic

Each of these is documented either as an LLM stylistic marker (Reinhart et al.,
PNAS 2025; Wikipedia's *Signs of AI Writing*) or as prose rhythm that dies when
spoken. Check the draft against this list mechanically.

- **"not just X, but Y"**, "isn't just about", "more than just" — the single
  most-flagged construction. Delete on sight.
- **Triads**: three adjectives, three clauses, three benefits. Two is a
  comparison, four is a list, three is a drumbeat.
- **Em-dash asides.**
- **Present-participle tails**: "…, enabling teams to…", "…, helping drive…".
- **Nominalisations**: activation, orchestration of, optimisation.
- **"It's worth noting", "Importantly", "Ultimately", "At the end of the day".**
- **Hedge stacks**: "can help to potentially reduce".
- **"Seamless, robust, powerful, cutting-edge, next-generation".**
- **Elegant variation** — naming the same thing three ways in three sentences.
- **Metadiscourse**: "in this video we'll explore", "let's dive in", "as you can
  see here".
- **Sentence-initial "And"/"But"** as a rhythm tic — fine once, mechanical at
  three.
- **Rhetorical-question openers**: "Ready to transform…?"

## Handling latency and waiting

Never narrate a spinner and never apologise for one. An apology converts a
product problem into a credibility problem. Either the pipeline trims the wait
(the recorder's `runCue` waits for the scene, and the re-cut removes stillness),
or the wait is covered by the previous beat finishing.

## Worked example

Three lines from a real draft, and what is wrong with each.

> "This is askCNRL, running in a watsonx Orchestrate tenant. Five specialist
> agents behind one front door: onboarding, and four that each own a part of a
> transfer."

An org chart before a reason to care, and a triad. Nothing here survives without
the video, which sounds good but means the viewer is watching a diagram being
read.

> "I'm a contractor. I start at Horizon next week and I need to know what
> training I need before I'm allowed on site."

> "Back comes what is already valid, with expiry dates, what is still missing,
> and who owns it. Every line is read from the record, not generated."

The strongest claim in the script, asserted and never checked. The viewer is
asked to believe it.

> "Two of these are still valid, and the dates come straight off the
> certificates. The two I'm missing each point at a named owner."

Same information, but now the evidence is on screen next to the words, and the
sentence tells you where to look.

> "That is the shape of it across Canadian Natural. Not one all-knowing chat,
> but a front door that knows which team to ask and which record to write back
> to."

A closing slide read aloud, built on the blacklisted "not X, but Y" construction.

> "Four owners, one case, nothing sitting in an inbox. If you want this run
> against your own site requirements, we can put that in front of you next week."

Outcome, then one action. Motion found 54% of demo videos end with no next step
at all.

## Checklist before recording

Fail any of these and the script is not ready:

- [ ] Beat 0 names a person, a place, and one task — and the film says what the
      product is within the first fifteen seconds.
- [ ] One voice throughout: "you" or "I", never mixed, and no named third party
      if the narrator is "I".
- [ ] The answer appears by beat 2, not at the end.
- [ ] Every claim has a visible thing next to it, and is stated once.
- [ ] Word count is within 2.5 × target seconds, ±10%.
- [ ] No sentence over 14 words without a reason.
- [ ] Zero hits against the tics list.
- [ ] The narration is unreadable without the picture.
- [ ] Every claim is visibly true *on the frame it plays over* — not just true of
      the system.
- [ ] No cue's line runs longer than the scene it sits in.
- [ ] The last line resolves; add an action only if the video is doing the asking.
- [ ] Read aloud in one breath per cue, no stumbles.

## Where the script meets the pipeline

`cues.json` holds the display text. Add **`tts_text`** whenever the spoken form
differs from the spelling on screen — brand pronunciation, acronyms, dates. The
captions burn `text`; the synthesiser speaks `tts_text`. Keeping them separate is
what lets a cue read "watsonx Orchestrate" on screen while the voice says
"Watson X Orchestrate" without either one being wrong.

**A respelling fixes the token, not the sentence around it.** The same
`Watson X` that comes out clean after "Let me show you" was transcribed as
"what's an X Orchestrate" after "This is", because the model elides the vowel
boundary the other way. So the pronunciation of a brand name is a property of the
line, not of the dictionary: test the exact cue, through Whisper, before you
commit the sentence. If it fails, rewrite the lead-in — "Let me show you X" works
where "This is X" does not — rather than adding more phonetics.

Then, in order:

```bash
voice_clone.py --cues output/cues.json --ref-audio assets/reference_voice.wav \
  --out-dir output/audio --model-size 1.7B
prepare_clips.py --clips output/audio --out output/clips
retime.py --video take.mp4 --manifest output/sync_manifest.json \
  --clips output/clips --out output/picture.mp4 \
  --out-manifest output/sync_manifest_retimed.json
revoice.py --manifest output/sync_manifest_retimed.json \
  --video output/picture.mp4 --out output/final.mp4
captions.py --video output/final.mp4 --out output/final_captions.mp4 \
  --manifest output/sync_manifest_retimed.json --cues output/cues.json \
  --srt output/final.srt
```

Expect to re-roll a cue or two: sampling occasionally drops a word, and
`retake.py` generates several takes and keeps the one that matches the script.

## Sources

- Cohan, P. *Great Demo!* — Do the Last Thing First; the demo ends on the
  Illustration.
- Gong, *7 Validated Habits for Stunningly Successful Demos* — 67,149 demos;
  upside-down structure; ≤2 min opening act.
- 2Win! Global, *Tell-Show-Tell* — context, capability, impact; the "So What?"
  test.
- Motion, *Product Demo Video Best Practices* — 1,750 videos; 60–90 s; brand in
  the first ten words in only 3%; 54% with no CTA.
- Spotify Engineering and Red Hat, golden paths.
- VirtualSpeech (2026), 32,809 presentations — median 111 wpm.
- Wistia, 13M videos — completion by length. PLOS One (2023) — sentence length.
- Reinhart et al., PNAS (2025); Wikipedia, *Signs of AI Writing* — LLM markers.
