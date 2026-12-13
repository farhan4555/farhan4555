#!/usr/bin/env python3
"""Turn a moment of a long video into a vertical short.

Output: 1080x1920 MP4 with
  - a 9:16 layout (--layout): "vertical" full-screen crop that follows the active speaker,
    "split" two speakers stacked, or "blur" the full 16:9 frame over a blurred copy.
    "auto" (default) uses vertical when faces are found, blur otherwise.
  - a hook title bar at the top
  - word-by-word burned-in captions (current word highlighted), timed by Whisper

Usage:
  python3 make_clip.py SOURCE --start 12:30 --end 13:05 --hook "He turned down $1M" -o out.mp4
  SOURCE may be a local file or a URL yt-dlp can download.
  Optional: --layout auto|vertical|split|blur
            --model small (Whisper model size: tiny/base/small/medium)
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
        run(["yt-dlp", "--js-runtimes", "node", "-f", "bv*[height<=1080]+ba/b", "--merge-output-format", "mp4",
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


def build_ass(words, hook: str, duration: float, path: str, per_line: int = 3, cap_align: int = 2, cap_margin: int = 760, hook_secs: float = 4.0):
    """Captions in groups of `per_line` words; the spoken word is yellow and slightly larger."""
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT},86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,2,{cap_align},80,160,{cap_margin},1
Style: Hook,{FONT},64,&H00000000,&H00000000,&H00FFFFFF,&H00FFFFFF,-1,0,0,0,100,100,0,0,3,18,0,8,80,160,290,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    if hook:
        hook_end = duration if hook_secs <= 0 else min(duration, hook_secs)
        lines.append(f"Dialogue: 1,{ass_time(0)},{ass_time(hook_end)},Hook,,0,0,0,,{esc(hook)}")
    groups = [words[i:i + per_line] for i in range(0, len(words), per_line)]
    for g in groups:
        for j, w in enumerate(g):
            start = w["start"]
            end = g[j + 1]["start"] if j + 1 < len(g) else w["end"]
            parts = []
            for k, x in enumerate(g):
                t = esc(x["word"].strip().upper())
                parts.append("{\\c&H00F2FF&\\fscx110\\fscy110}" + t + "{\\r}" if k == j else t)
            lines.append(f"Dialogue: 0,{ass_time(start)},{ass_time(max(end, start + 0.05))},Cap,,0,0,0,,{' '.join(parts)}")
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
    ap.add_argument("--layout", choices=["auto", "vertical", "split", "blur"], default="auto")
    ap.add_argument("--hook-secs", type=float, default=4.0, help="seconds the hook bar shows (0 = whole clip)")
    ap.add_argument("--model", default="small")
    ap.add_argument("-o", "--out", default="clip.mp4")
    a = ap.parse_args()

    start, end = ts(a.start), ts(a.end)
    with tempfile.TemporaryDirectory() as work:
        cut = fetch(a.source, work, start, end)
        dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                         "-of", "csv=p=0", cut]).stdout.strip())
        words = transcribe(cut, a.model)
        ass = os.path.join(work, "caps.ass")
        enc = ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "160k", "-r", "30", "-movflags", "+faststart", a.out]
        layout, people = a.layout, 0
        if layout != "blur":
            try:
                import reframe
                info = reframe.analyse(cut)
                if layout == "auto":
                    layout = "vertical" if reframe.face_ratio(info) >= 0.3 else "blur"
            except ImportError as e:
                print(f"reframe unavailable ({e}); using blur layout", file=sys.stderr)
                layout = "blur"
        if layout == "split":
            build_ass(words, a.hook, dur, ass, cap_align=5, cap_margin=0, hook_secs=a.hook_secs)  # captions on the seam
        else:
            build_ass(words, a.hook, dur, ass, hook_secs=a.hook_secs)
        if layout in ("vertical", "split"):
            tail = ["-i", cut, "-map", "0:v", "-map", "1:a?", "-vf", f"ass={ass}", "-shortest"] + enc
            layout, people = reframe.render(cut, info, layout, W, H, tail)
        else:
            fc = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:5,eq=brightness=-0.15[bg];"
                  f"[0:v]scale={W}:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2-80,ass={ass}[v]")
            run(["ffmpeg", "-y", "-i", cut, "-filter_complex", fc, "-map", "[v]", "-map", "0:a?"] + enc)
        with open(os.path.splitext(a.out)[0] + ".txt", "w") as f:
            f.write(" ".join(w["word"].strip() for w in words))
    print(f"wrote {a.out} ({dur:.1f}s, {len(words)} words, layout={layout}, people={people})")


if __name__ == "__main__":
    main()
