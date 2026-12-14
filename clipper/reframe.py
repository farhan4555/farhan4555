"""Shot-aware reframing of 16:9 footage into 9:16 for make_clip.py (v2).

How it works
  1. Find hard cuts (camera changes) from frame differences.
  2. Detect faces every STEP seconds with YuNet (models/face_detection_yunet_2023mar.onnx).
     It finds the small faces in wide shots that the old Haar detector missed.
  3. Pick a layout per shot, so one clip can mix them the way pro clips do:
       single : one person (or two sitting close together): full-screen 9:16 crop on the face,
                zoomed in when the face is small, face centre at ~38% height.
       split  : two people too far apart for one crop: left person on top, right person below.
       fit    : no face in the shot (b-roll, screen, logo): the 16:9 frame over a blurred copy,
                only for that shot.
  4. Render every frame and pipe it into ffmpeg.

render() returns the per-shot timeline so captions sit in the right place for each shot.
Needs opencv-python-headless >= 4.8 (FaceDetectorYN).
"""
import os
import subprocess

import numpy as np

STEP = 0.2            # seconds between face-detection samples
DET_W = 1280          # detection width (source frames are downscaled to this)
SCORE = 0.6           # YuNet confidence threshold
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "face_detection_yunet_2023mar.onnx")
FACE_Y = 0.38         # where the face centre sits in a single crop (fraction of height)
PANEL_FACE_Y = (0.60, 0.45)   # top / bottom split panel (top sits lower so the hook box clears the face)
CAP_Y = {"single": 1210, "split": 960, "fit": 1330}   # caption centre y on a 1920-high frame


def _cv2():
    import cv2
    if not hasattr(cv2, "FaceDetectorYN"):
        raise ImportError("OpenCV too old: pip install 'opencv-python-headless>=4.8,<5'")
    return cv2


def analyse(path):
    """One pass over the video: cut detection on every frame, faces every STEP seconds."""
    cv2 = _cv2()
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    sw, sh = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    scale = min(1.0, DET_W / sw)
    dw, dh = int(sw * scale), int(sh * scale)
    det = cv2.FaceDetectorYN.create(MODEL, "", (dw, dh), SCORE, 0.3, 50)
    every = max(1, int(round(fps * STEP)))
    diffs, slow, hist, samples, prev, i = [], [], [], [], None, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        tiny = cv2.cvtColor(cv2.resize(frame, (64, 36), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.int16)
        diffs.append(0.0 if prev is None else float(np.abs(tiny - prev).mean()))
        hist.append(tiny)
        slow.append(float(np.abs(tiny - hist[-9]).mean()) if len(hist) > 8 else 0.0)   # catches dissolves
        if len(hist) > 9:
            hist.pop(0)
        prev = tiny
        if i % every == 0:
            small = cv2.resize(frame, (dw, dh), interpolation=cv2.INTER_AREA) if scale < 1 else frame
            _, faces = det.detect(small)
            fl = []
            for f in (faces if faces is not None else []):
                x, y, w, h = (float(v) / scale for v in f[:4])
                if w * h < (sh * 0.025) ** 2:   # ignore specks
                    continue
                fl.append({"cx": x + w / 2, "cy": y + h / 2, "w": w, "h": h, "score": float(f[14])})
            samples.append({"i": i, "t": i / fps, "faces": fl})
        i += 1
    cap.release()
    d = np.array(diffs)
    thr = max(18.0, float(np.median(d)) * 6) if len(d) else 18.0
    cuts = [k for k in range(1, len(d)) if d[k] > thr]
    sl = np.array(slow)
    for k in range(1, len(sl) - 1):     # gradual transition: peak of the 8-frame difference
        if sl[k] > 25 and sl[k] >= sl[k - 1] and sl[k] >= sl[k + 1] and all(abs(k - c) > 12 for c in cuts):
            cuts.append(min(k + 2, len(sl) - 1))   # boundary just after the transition ends
    cuts.sort()
    bounds = [0]
    for c in cuts:                      # ignore cuts closer than 3 frames (flashes, dissolves)
        if c - bounds[-1] >= 3:
            bounds.append(c)
    bounds.append(i)
    shots = [(bounds[k], bounds[k + 1]) for k in range(len(bounds) - 1) if bounds[k + 1] > bounds[k]]
    return {"w": sw, "h": sh, "fps": fps, "frames": i, "samples": samples, "shots": shots}


def face_ratio(info):
    s = info["samples"]
    return sum(1 for x in s if x["faces"]) / max(1, len(s))


def _people(samples, sw):
    """Group a shot's faces into people by x position; keep those seen in >=35% of samples."""
    people = []
    for s in samples:
        for f in s["faces"]:
            for p in people:
                if abs(p["xs"][-1] - f["cx"]) < 0.12 * sw:
                    p["pts"].append((s["i"], f)); p["xs"].append(f["cx"]); break
            else:
                people.append({"pts": [(s["i"], f)], "xs": [f["cx"]]})
    n = max(1, len(samples))
    keep = [p for p in people if len(p["pts"]) >= max(1, 0.35 * n)]
    for p in keep:
        arr = np.array([[f["cx"], f["cy"], f["w"], f["h"]] for _, f in p["pts"]])
        p["cx"], p["cy"], p["fw"], p["fh"] = (float(v) for v in np.median(arr, 0))
        p["seen"] = len(p["pts"]) / n
    keep.sort(key=lambda p: -p["seen"] * p["fw"])
    return keep


def _crop_for(p, sw, sh, out_w, out_h, face_y, zoom=5.0, min_h=0.42):
    """Crop box (x, y, w, h) around one person for an out_w:out_h frame.
    Small faces are zoomed so the crop is about `zoom` face-heights tall."""
    aspect = out_w / out_h
    ch = sh if p["fh"] * zoom > sh else max(min_h * sh, p["fh"] * zoom)
    cw = ch * aspect
    if cw > sw:
        cw, ch = sw, sw / aspect
    cw, ch = int(cw) // 2 * 2, int(ch) // 2 * 2
    x0 = min(max(p["cx"] - cw / 2, 0), sw - cw)
    y0 = min(max(p["cy"] - ch * face_y, 0), sh - ch)
    return int(x0), int(y0), cw, ch


def _track(p, frames, sw, cw):
    """Per-frame crop x for one person: None (static crop) if they barely move, else a smoothed follow."""
    idx = np.array([i for i, _ in p["pts"]], float)
    xs = np.array([f["cx"] for _, f in p["pts"]], float)
    if len(xs) < 3 or xs.std() < 0.03 * sw:
        return None
    f0, f1 = frames
    allx = np.interp(np.arange(f0, f1), idx, xs)
    k = 12   # ~0.4 s each side at 30 fps
    allx = np.convolve(np.pad(allx, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
    return np.clip(allx - cw / 2, 0, sw - cw).astype(int)


def plan(info, out_w=1080, out_h=1920, force=None):
    """Decide a layout and crop boxes for every shot."""
    sw, sh = info["w"], info["h"]
    out = []
    for f0, f1 in info["shots"]:
        ss = [s for s in info["samples"] if f0 <= s["i"] < f1]
        if not ss and info["samples"]:  # very short shot: use the nearest sample
            ss = [min(info["samples"], key=lambda s: abs(s["i"] - f0))]
        people = _people(ss, sw)
        shot = {"f0": f0, "f1": f1, "t0": f0 / info["fps"], "t1": f1 / info["fps"], "people": len(people)}
        if not people or force == "fit":
            shot["mode"] = "fit"
        elif len(people) == 1 or force == "single":
            shot.update(mode="single", box=_crop_for(people[0], sw, sh, out_w, out_h, FACE_Y))
            shot["track"] = _track(people[0], (f0, f1), sw, shot["box"][2])
        else:
            a, b = sorted(people[:2], key=lambda p: p["cx"])
            full_cw = sh * out_w / out_h
            span = (b["cx"] + b["fw"] * 0.8) - (a["cx"] - a["fw"] * 0.8)
            if span < full_cw * 0.9 and force != "split":
                mid = dict(a, cx=(a["cx"] + b["cx"]) / 2, fh=max(a["fh"], b["fh"], 0.17 * sh))
                shot.update(mode="single", box=_crop_for(mid, sw, sh, out_w, out_h, FACE_Y), track=None)
            else:
                shot["mode"] = "split"
                shot["boxes"] = [_crop_for(p, sw, sh, out_w, out_h // 2, fy, zoom=3.4, min_h=0.25)
                                 for p, fy in zip((a, b), PANEL_FACE_Y)]
        out.append(shot)
    return out


def _fit(cv2, frame, out_w, out_h):
    sh, sw = frame.shape[:2]
    bg = cv2.resize(frame, (int(out_h * sw / sh), out_h))
    x = (bg.shape[1] - out_w) // 2
    bg = cv2.GaussianBlur(cv2.resize(bg[:, x:x + out_w], (out_w // 8, out_h // 8)), (0, 0), 3)
    bg = (cv2.resize(bg, (out_w, out_h)) * 0.6).astype(np.uint8)
    fh = int(out_w * sh / sw) // 2 * 2
    fg = cv2.resize(frame, (out_w, fh), interpolation=cv2.INTER_AREA)
    y = int(out_h * 0.45 - fh / 2)
    bg[y:y + fh] = fg
    return bg


def render(src, info, shots, out_w, out_h, ffmpeg_tail):
    """Decode src, compose each frame per its shot's layout, pipe raw frames into ffmpeg."""
    cv2 = _cv2()
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{out_w}x{out_h}",
           "-r", f"{info['fps']:.3f}", "-i", "-"] + ffmpeg_tail
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cap = cv2.VideoCapture(src)
    k, i = 0, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        while k < len(shots) - 1 and i >= shots[k]["f1"]:
            k += 1
        s = shots[k]
        if s["mode"] == "single":
            x, y, w, h = s["box"]
            if s.get("track") is not None:
                x = int(s["track"][min(len(s["track"]) - 1, max(0, i - s["f0"]))])
            img = cv2.resize(frame[y:y + h, x:x + w], (out_w, out_h), interpolation=cv2.INTER_CUBIC)
        elif s["mode"] == "split":
            ph = out_h // 2
            img = np.vstack([cv2.resize(frame[y:y + h, x:x + w], (out_w, ph), interpolation=cv2.INTER_CUBIC)
                             for x, y, w, h in s["boxes"]])
            img[ph - 3:ph + 3] = 0  # thin seam
        else:
            img = _fit(cv2, frame, out_w, out_h)
        proc.stdin.write(img.tobytes())
        i += 1
    cap.release()
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg failed while rendering reframed video")
    return [{"t0": s["t0"], "t1": s["t1"], "mode": s["mode"], "people": s["people"]} for s in shots]


def caption_y(timeline, t):
    for s in timeline:
        if s["t0"] <= t < s["t1"]:
            return CAP_Y[s["mode"]]
    return CAP_Y[timeline[-1]["mode"]] if timeline else CAP_Y["single"]
