"""Re-cut the picture to the narration instead of stretching the narration.

The cut was authored around an older, slower voice. That voice filled 93.4s with
64.9s of speech: 28.5s of the picture was air. A voice at natural pace therefore
has nowhere to go unless the picture gives way, and the only time a picture can
give up without losing anything is frames where nothing changes.

Rules, in order of precedence:

1. **Never remove change.** Every frame that differs from the one before it is
   kept. Only runs of near-identical frames are shortened.
2. **Keep the transition into each scene.** The picture starts moving toward the
   next screen in the gap before it. That change is footage, so each scene is
   preceded by its own transition, trimmed only of the stillness after it.
3. **A scene never runs shorter than its line.** If compression took too much,
   the last frame is held for the balance rather than the line being cut or sped.

Segment durations are forced to their planned length (pad then trim), so the
narration cannot drift against the picture over a dozen scenes.
"""

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np

MANIFEST = None       # scene windows, from the cut being re-timed
CLIPS = None          # trimmed cue WAVs
OUT_MANIFEST = None   # the timeline the new picture follows
MOTION_TMP = Path(tempfile.gettempdir()) / "motion-retime.txt"

BEAT = 0.45        # air after a line, before the picture moves on
CAP = 1.20         # longest a run of still frames may last once compressed
STILL = 0.8        # per-frame difference (YAVG) that counts as no change
MIN_RUN = 1.00     # ignore still runs shorter than this
MARGIN = 0.25      # settle time kept after the last frame of a transition
HEAD_MIN = 0.30    # a transition shorter than this is not worth a cut
MAX_JUMP = 2.5     # mean |delta| / 255 between the two frames a cut joins
FPS = 30


def duration(path):
    return float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        check=True, capture_output=True, text=True,
    ).stdout.strip())


def motion_frames(video):
    """Return [(pts_time, yavg_of_frame_difference)] for every frame."""
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-nostats", "-i", str(video),
         "-vf", f"tblend=all_mode=difference,signalstats,metadata=print:file={MOTION_TMP}",
         "-f", "null", "/dev/null"],
        check=True, capture_output=True,
    )
    frames, ts = [], None
    for line in MOTION_TMP.read_text().splitlines():
        m = re.search(r"pts_time:([0-9.]+)", line)
        if m:
            ts = float(m.group(1))
            continue
        m = re.search(r"YAVG=([0-9.]+)", line)
        if m and ts is not None:
            frames.append((ts, float(m.group(1))))
            ts = None
    return frames


def still_runs(frames, start, end):
    """Runs of (start, length) inside [start, end] where the frame stops changing."""
    runs, run_start = [], None
    for t, v in frames:
        if not (start <= t <= end):
            continue
        if v < STILL:
            if run_start is None:
                run_start = t
        else:
            if run_start is not None and t - run_start >= MIN_RUN:
                runs.append((run_start, t - run_start))
            run_start = None
    if run_start is not None and end - run_start >= MIN_RUN:
        runs.append((run_start, end - run_start))
    return runs


def compress(frames, start, end, budget, video=None, limit=MAX_JUMP):
    """Shorten still runs to buy `budget` seconds, longest runs first.

    Returns the slices of [start, end] that survive, in order.
    """
    runs = still_runs(frames, start, end)
    cuts, left = [], budget
    for run_start, run_len in sorted(runs, key=lambda r: -r[1]):
        take = min(left, run_len - CAP)
        if take <= 0.01:
            continue
        take = shrink(video, run_start + CAP, take, limit) if video else take
        if take <= 0.01:
            continue
        cuts.append((run_start + CAP, run_start + CAP + take))
        left -= take
    cuts.sort()

    keeps, pos = [], start
    for cut_start, cut_end in cuts:
        if cut_start > pos:
            keeps.append((pos, cut_start))
        pos = cut_end
    if end > pos:
        keeps.append((pos, end))
    return keeps


def frame(video, t):
    """One greyscale frame, for measuring whether a cut would be visible."""
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video),
         "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True,
    ).stdout
    return np.frombuffer(out, dtype=np.uint8).astype(np.float32)


def jump(video, a, b):
    fa, fb = frame(video, a), frame(video, b)
    if fa.size == 0 or fa.size != fb.size:
        return 0.0
    return float(np.mean(np.abs(fa - fb)))


def shrink(video, start, take, limit):
    """Shorten a skip until joining its two ends is not visible.

    Per-frame difference says nothing about the total: a slow fade is still on
    every frame and drifts a long way over two seconds. Removing that reads as
    a jump, so measure the ends and back off.
    """
    while take > 0.06 and jump(video, start, start + take) > limit:
        take *= 0.6
    return take if take > 0.06 else 0.0


def transition(frames, gap_start, gap_end):
    """The head of a gap, up to where the picture has finished changing."""
    changed = [t for t, v in frames if gap_start <= t <= gap_end and v >= STILL]
    if not changed:
        return None
    stop = min(gap_end, max(changed) + MARGIN)
    if stop - gap_start < HEAD_MIN:
        return None
    return (gap_start, stop)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--video", required=True, help="the cut being re-timed")
    ap.add_argument("--manifest", required=True, help="scene windows of that cut")
    ap.add_argument("--clips", required=True, help="trimmed cue WAVs")
    ap.add_argument("--out", required=True, help="re-timed video")
    ap.add_argument("--out-manifest", required=True,
                    help="new timeline, to feed revoice.py and captions.py")
    ap.add_argument("--max-jump", type=float, default=MAX_JUMP)
    args = ap.parse_args()

    global MANIFEST, CLIPS, OUT_MANIFEST
    MANIFEST, CLIPS = Path(args.manifest), Path(args.clips)
    OUT_MANIFEST = Path(args.out_manifest)

    video = Path(args.video)
    total_in = duration(video)
    events = sorted(json.loads(MANIFEST.read_text())["events"], key=lambda e: e["start_sec"])
    frames = motion_frames(video)

    # How much the picture must give up: everything above the speech plus beats.
    lines = [duration(CLIPS / f"{e['cue_id']}.wav") for e in events]
    want = sum(lines) + BEAT * len(events)
    budget = max(0.0, total_in - want)

    filters, seg_labels = [], []
    new_events, offset = [], 0.0
    print(f"speech {sum(lines):.2f}s over {total_in:.2f}s of picture "
          f"-> reclaiming {budget:.2f}s\n")
    print(f"{'cue':8}{'head':>6}{'body':>7}{'line':>7}{'hold':>6}{'seg':>7}{'air':>6}")

    for index, event in enumerate(events):
        cue_id = event["cue_id"]
        start, end = float(event["start_sec"]), float(event["end_sec"])
        end = min(end, total_in)
        line = lines[index]

        head = None
        if index > 0:
            head = transition(frames, float(events[index - 1]["end_sec"]), start)

        # Body: compress still runs, but never below what the line needs.
        # Two scenes in three have more air than frames they can spare, so the
        # cap is per scene -- a global budget greedily empties the first long
        # stillness it finds and leaves that scene frozen for seconds.
        cap = max(0.0, (end - start) - (line + BEAT))
        body_keeps = compress(frames, start, end, cap, video, args.max_jump)
        kept = sum(b - a for a, b in body_keeps)
        budget -= (end - start) - kept

        hold = max(0.0, (line + BEAT) - kept)
        head_len = (head[1] - head[0]) if head else 0.0
        seg = head_len + kept + hold

        slices = ([head] if head else []) + body_keeps
        labels = []
        for j, (a, b) in enumerate(slices):
            label = f"v{index}_{j}"
            filters.append(f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[{label}]")
            labels.append(f"[{label}]")
        if len(labels) > 1:
            filters.append(f"{''.join(labels)}concat=n={len(labels)}:v=1:a=0[cat{index}]")
            chain = f"[cat{index}]"
        else:
            chain = labels[0]
        # Force the planned length exactly: frame-grid rounding would otherwise
        # let a fractional shortfall accumulate across a dozen scenes.
        filters.append(
            f"{chain}tpad=stop_mode=clone:stop_duration={hold + 8:.1f},fps={FPS},"
            f"trim=start=0:end={seg:.3f},setpts=PTS-STARTPTS[seg{index}]"
        )
        seg_labels.append(f"[seg{index}]")

        new_events.append({
            "cue_id": cue_id,
            "file": str(CLIPS / f"{cue_id}.wav"),
            "start_sec": round(offset + head_len, 3),
            "end_sec": round(offset + head_len + line, 3),
            "hold_sec": round(hold, 3),
        })
        print(f"{cue_id:8}{head_len:6.2f}{kept:7.2f}{line:7.2f}{hold:6.2f}"
              f"{seg:7.2f}{seg - head_len - line:6.2f}")
        offset += seg

    filters.append(f"{''.join(seg_labels)}concat=n={len(seg_labels)}:v=1:a=0[out]")
    OUT_MANIFEST.write_text(json.dumps({"version": 1, "events": new_events}, indent=2) + "\n")

    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video),
         "-filter_complex", ";".join(filters), "-map", "[out]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19",
         "-pix_fmt", "yuv420p", "-r", str(FPS), args.out],
        check=True,
    )
    got = duration(args.out)
    print(f"\npicture {total_in:.2f}s -> {got:.2f}s (planned {offset:.2f}s)")
    print(f"budget left unspent: {budget:.2f}s")
    print(f"manifest: {OUT_MANIFEST}")


if __name__ == "__main__":
    main()
