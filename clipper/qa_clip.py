#!/usr/bin/env python3
"""Check a finished clip before it is posted. Exit code 0 = PASS, 1 = FAIL.

Usage: python3 qa_clip.py clips/clip4.mp4 [--no-face-ok]

Checks
  - format: 1080x1920, 15-90 s
  - a face is visible at the very start (t=0.1 s) and in >= 90% of samples (every 0.25 s),
    with no gap longer than 1 s (skip with --no-face-ok for trailers/gameplay)
  - no black frames or near-silent audio over 0.7 s
  - loudness about -14 LUFS
Writes <clip>_sheet.png (one frame per second) and <clip>_first.png. The agent must LOOK at both
before posting: face framed, nobody cut off, captions readable, nothing covering a face.
"""
import argparse
import json
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "models", "face_detection_yunet_2023mar.onnx")


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip")
    ap.add_argument("--no-face-ok", action="store_true")
    a = ap.parse_args()
    import cv2

    fails, notes = [], []
    meta = json.loads(sh(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,codec_type:format=duration",
                          "-of", "json", a.clip]).stdout)
    v = next(s for s in meta["streams"] if s["codec_type"] == "video")
    dur = float(meta["format"]["duration"])
    if (v["width"], v["height"]) != (1080, 1920):
        fails.append(f"size {v['width']}x{v['height']} (want 1080x1920)")
    if not 15 <= dur <= 90:
        fails.append(f"duration {dur:.1f}s (want 15-90)")
    if not any(s["codec_type"] == "audio" for s in meta["streams"]):
        fails.append("no audio")

    cap = cv2.VideoCapture(a.clip)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    det = cv2.FaceDetectorYN.create(MODEL, "", (540, 960), 0.6)
    every = max(1, int(round(fps * 0.25)))
    hits, i = [], 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if i % every == 0 or i == 3:
            _, faces = det.detect(cv2.resize(frame, (540, 960)))
            good = False
            for f in (faces if faces is not None else []):
                x, y, w, h = f[:4]
                # face must be reasonably big and not cut off by the frame edge
                if w > 540 * 0.08 and x > 2 and x + w < 538 and y > 2:
                    good = True
            hits.append((i / fps, good))
        i += 1
    cap.release()
    if not a.no_face_ok and hits:
        first = next((g for t, g in hits if t >= 0.09), hits[0][1])
        share = sum(g for _, g in hits) / len(hits)
        gap, worst, gap_at = 0.0, 0.0, 0.0
        for t, g in hits:
            gap = 0.0 if g else gap + every / fps
            if gap > worst:
                worst, gap_at = gap, t
        notes.append(f"face in {share:.0%} of samples, longest gap {worst:.1f}s")
        if not first:
            fails.append("no clear face in the first frame")
        if share < 0.9:
            fails.append(f"face visible only {share:.0%} of the time (want >= 90%)")
        if worst > 1.0:
            fails.append(f"no face for {worst:.1f}s ending at {gap_at:.1f}s")

    r = sh(["ffmpeg", "-hide_banner", "-i", a.clip, "-vf", "blackdetect=d=0.3:pix_th=0.08",
            "-af", "silencedetect=n=-45dB:d=0.7,ebur128", "-f", "null", "-"]).stderr
    if "black_start" in r:
        fails.append("black frames found")
    sil = re.findall(r"silence_duration: ([\d.]+)", r)
    if sil:
        fails.append(f"silence of {max(map(float, sil)):.1f}s")
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    if m:
        lufs = float(m[-1])
        notes.append(f"loudness {lufs:.1f} LUFS")
        if not -16.5 <= lufs <= -11.5:
            fails.append(f"loudness {lufs:.1f} LUFS (want about -14)")

    base = os.path.splitext(a.clip)[0]
    rows = int(np.ceil(dur / 6))
    sh(["ffmpeg", "-v", "error", "-y", "-i", a.clip, "-vf", f"fps=1,scale=180:-1,tile=6x{rows}",
        "-frames:v", "1", base + "_sheet.png"])
    sh(["ffmpeg", "-v", "error", "-y", "-ss", "0.1", "-i", a.clip, "-frames:v", "1", "-vf", "scale=540:-1",
        base + "_first.png"])
    print(f"{a.clip}: {dur:.1f}s; " + "; ".join(notes))
    print(f"look at: {base}_sheet.png and {base}_first.png")
    if fails:
        print("FAIL: " + " | ".join(fails))
        sys.exit(1)
    print("PASS")


if __name__ == "__main__":
    main()
