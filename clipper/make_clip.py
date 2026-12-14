#!/usr/bin/env python3
"""Turn a moment of a long video into a vertical short.

Output: 1080x1920 MP4 with
  - a 9:16 frame built shot by shot (reframe.py): full-screen crop on the speaker, split screen
    when two people sit far apart, or the 16:9 frame over blur for shots with no face
  - a bold hook box at the top for the first seconds
  - word-by-word burned-in captions (current word highlighted), placed for each shot's layout
  - audio normalised to -14 LUFS

Usage:
  python3 make_clip.py SOURCE --start 12:30 --end 13:05 --hook "He turned down $1M" -o out.mp4
  SOURCE may be a local file or a URL yt-dlp can download.
  Optional: --layout auto|single|split|fit   (auto picks per shot; the others force one layout)
            --model small (Whisper model size: tiny/base/small/medium)
Always run qa_clip.py on the result before posting.
"""
import argparse
import os
import subprocess
import sys
import tempfile

FONT = "Inter"
W, H = 1080, 1920


def ts(s: str) -> float:
    parts = [float(p) for p in s.split(":")]
    t = 0.0
    for p in parts:
        t = t * 60 + p
    return t


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-3000:])
        raise SystemExit(f"command failed: {cmd[0]}")
    return r


def fetch(source: str, work: str, start: float, end: float) -> str:
    """Return a local file holding just [start, end] of the source."""
    cut = os.path.join(work, "cut.mp4")
    if os.path.exists(source):
        src = source
    else:
        src = os.path.join(work, "src.mp4")
        run(["yt-dlp", "--js-runtimes", "node", "-f", "bv*[height<=2160]+ba/b", "--merge-output-format", "mp4",
             "--download-sections", f"*{start}-{end}", "--force-keyframes-at-cuts",
             "-o", src, source])
        start, end = 0.0, end - start  # downloaded section starts at 0
        src_len = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                             "-of", "csv=p=0", src]).stdout.strip() or 0)
        end = min(end, src_len) if src_len else end
    run(["ffmpeg", "-y", "-ss", str(start), "-to", str(end), "-i", src,
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", cut])
    return cut


def ass_time(t: float) -> str:
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def esc(text: str) -> str:
    return text.replace("\\", "").replace("{", "(").replace("}", ")")


def build_ass(words, hook: str, duration: float, path: str, cap_y=lambda t: 1210, per_line: int = 3, hook_secs: float = 3.0):
    """Captions in groups of `per_line` words; the spoken word is yellow and pops slightly.
    cap_y(t) gives the caption centre for the shot on screen at time t."""
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT},92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,7,3,5,90,150,0,1
Style: Hook,{FONT},74,&H00000000,&H00000000,&H00FFFFFF,&H00FFFFFF,-1,0,0,0,100,100,0,0,3,22,0,8,110,170,250,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    if hook:
        hook_end = duration if hook_secs <= 0 else min(duration, hook_secs)
        lines.append(f"Dialogue: 1,{ass_time(0)},{ass_time(hook_end)},Hook,,0,0,0,,{{\\q0\\fad(0,200)}}{esc(hook)}")
    groups = [words[i:i + per_line] for i in range(0, len(words), per_line)]
    for g in groups:
        for j, w in enumerate(g):
            start = w["start"]
            end = g[j + 1]["start"] if j + 1 < len(g) else w["end"]
            parts = []
            for k, x in enumerate(g):
                t = esc(x["word"].strip().upper())
                parts.append("{\\c&H00F2FF&\\fscx108\\fscy108}" + t + "{\\r}" if k == j else t)
            pos = f"{{\\an5\\pos({(W - 60) // 2},{cap_y(start)})}}"
            lines.append(f"Dialogue: 0,{ass_time(start)},{ass_time(max(end, start + 0.05))},Cap,,0,0,0,,{pos}{' '.join(parts)}")
    with open(path, "w") as f:
        f.write(head + "\n".join(lines) + "\n")


def transcribe(path: str, model: str):
    import numpy as np
    from faster_whisper import WhisperModel
    # decode with ffmpeg (16 kHz mono float) rather than PyAV, which breaks across versions
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, dtype=np.float32)
    m = WhisperModel(model, device="cpu", compute_type="int8")
    segs, _ = m.transcribe(audio, word_timestamps=True, vad_filter=True)
    words = []
    for s in segs:
        for w in s.words or []:
            if w.word.strip():
                words.append({"word": w.word, "start": w.start, "end": w.end})
    return words


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--hook", default="")
    ap.add_argument("--layout", choices=["auto", "single", "split", "fit", "vertical", "blur"], default="auto")
    ap.add_argument("--hook-secs", type=float, default=3.0, help="seconds the hook box shows (0 = whole clip)")
    ap.add_argument("--model", default="small")
    ap.add_argument("-o", "--out", default="clip.mp4")
    a = ap.parse_args()
    force = {"auto": None, "vertical": None, "blur": "fit"}.get(a.layout, a.layout)

    import reframe
    start, end = ts(a.start), ts(a.end)
    with tempfile.TemporaryDirectory() as work:
        cut = fetch(a.source, work, start, end)
        info = reframe.analyse(cut)
        # drop stray cutaways shorter than 1 s at the very start or end (e.g. a frame of another video)
        for n in range(3):
            sh, fps = info["shots"], info["fps"]
            t0 = sh[0][1] / fps if len(sh) > 1 and (sh[0][1] - sh[0][0]) / fps < 1.0 else 0.0
            t1 = sh[-1][0] / fps if len(sh) > 1 and (sh[-1][1] - sh[-1][0]) / fps < 1.0 else info["frames"] / fps
            if t0 == 0 and t1 >= info["frames"] / fps - 0.01:
                break
            trimmed = os.path.join(work, f"cut_t{n}.mp4")
            run(["ffmpeg", "-y", "-ss", f"{t0:.3f}", "-to", f"{t1:.3f}", "-i", cut,
                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "aac", trimmed])
            print(f"trimmed stray shot: kept {t0:.2f}s-{t1:.2f}s", file=sys.stderr)
            cut = trimmed
            info = reframe.analyse(cut)
        dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                         "-of", "csv=p=0", cut]).stdout.strip())
        shots = reframe.plan(info, W, H, force)
        timeline = [{"t0": s["t0"], "t1": s["t1"], "mode": s["mode"]} for s in shots]
        words = transcribe(cut, a.model)
        ass = os.path.join(work, "caps.ass")
        build_ass(words, a.hook, dur, ass, cap_y=lambda t: reframe.caption_y(timeline, t), hook_secs=a.hook_secs)
        enc = ["-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
               "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
               "-r", "30", "-movflags", "+faststart", a.out]
        tail = ["-i", cut, "-map", "0:v", "-map", "1:a?", "-vf", f"ass={ass}", "-shortest"] + enc
        timeline = reframe.render(cut, info, shots, W, H, tail)
        with open(os.path.splitext(a.out)[0] + ".txt", "w") as f:
            f.write(" ".join(w["word"].strip() for w in words))
    modes = ", ".join(f"{s['t0']:.1f}-{s['t1']:.1f}s {s['mode']}" for s in timeline)
    print(f"wrote {a.out} ({dur:.1f}s, {len(words)} words)\nshots: {modes}")


if __name__ == "__main__":
    main()
