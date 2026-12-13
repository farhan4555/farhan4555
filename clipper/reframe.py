"""Face-aware reframing of 16:9 footage into 9:16 for make_clip.py.

Layouts
  vertical : full-screen 9:16 crop that follows the active speaker. In a two-person
             conversation it cuts (no slow pans) to whoever is talking, judged by
             mouth-area movement, holding each shot for at least MIN_SHOT seconds.
  split    : two speakers stacked, left speaker on top, right speaker below,
             each in a 1080x960 panel. Captions sit on the seam.
  blur     : the full 16:9 frame over a blurred copy (handled in make_clip.py).

Requires opencv-python-headless < 5 (OpenCV 5 removed the Haar face detector).
"""
import subprocess

import numpy as np

STEP = 0.2          # seconds between analysed frames
MIN_SHOT = 1.5      # minimum seconds before cutting to the other speaker
DEADZONE = 0.05     # fraction of source width the face may drift before the crop follows
EASE = 0.12         # how fast the crop catches up per frame once outside the deadzone


def _cv2():
    import cv2
    if not hasattr(cv2, "CascadeClassifier"):
        raise ImportError("OpenCV 5 has no Haar detector; pip install 'opencv-python-headless<5'")
    return cv2


def analyse(path):
    """Detect faces every STEP seconds. Returns dict with source size, fps and samples."""
    cv2 = _cv2()
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    sw, sh = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    every = max(1, int(round(fps * STEP)))
    scale = 640.0 / sw
    samples, i = [], 0
    while True:
        ok = cap.grab()
        if not ok:
            break
        if i % every == 0:
            ok, frame = cap.retrieve()
            if not ok:
                break
            small = cv2.cvtColor(cv2.resize(frame, (640, int(sh * scale))), cv2.COLOR_BGR2GRAY)
            min_face = max(24, int(small.shape[0] * 0.08))
            faces = casc.detectMultiScale(small, 1.1, 5, minSize=(min_face, min_face))
            samples.append({"t": i / fps, "gray": small,
                            "faces": [((x + w / 2) / scale, (y + h / 2) / scale, w / scale) for x, y, w, h in faces]})
        i += 1
    cap.release()
    return {"w": sw, "h": sh, "fps": fps, "frames": i, "scale": scale, "samples": samples}


def _clusters(info):
    """Group face positions into 1 or 2 people by x position."""
    pts = [f for s in info["samples"] for f in s["faces"]]
    if not pts:
        return []
    xs = np.array(sorted(p[0] for p in pts))
    best, split = 0.0, None
    for k in range(1, len(xs)):
        a, b = xs[:k], xs[k:]
        between = len(a) * len(b) * (a.mean() - b.mean()) ** 2
        if between > best:
            best, split = between, k
    people = []
    if split and min(split, len(xs) - split) >= 0.2 * len(xs) and xs[split:].mean() - xs[:split].mean() > 0.2 * info["w"]:
        cut = (xs[split - 1] + xs[split]) / 2
        groups = [[p for p in pts if p[0] < cut], [p for p in pts if p[0] >= cut]]
    else:
        groups = [pts]
    for g in groups:
        arr = np.array(g)
        people.append({"cx": float(np.median(arr[:, 0])), "cy": float(np.median(arr[:, 1])),
                       "fw": float(np.median(arr[:, 2]))})
    return people


def face_ratio(info):
    s = info["samples"]
    return sum(1 for x in s if x["faces"]) / max(1, len(s))


def _speaker_timeline(info, people):
    """Index of the active person for each sample, from mouth-area motion."""
    n = len(info["samples"])
    if len(people) < 2:
        return [0] * n
    sc = info["scale"]
    energy = np.zeros((n, len(people)))
    for i in range(1, n):
        a, b = info["samples"][i - 1]["gray"], info["samples"][i]["gray"]
        for k, p in enumerate(people):
            fw = p["fw"] * sc
            x0, x1 = int(p["cx"] * sc - fw * 0.35), int(p["cx"] * sc + fw * 0.35)
            y0, y1 = int(p["cy"] * sc + fw * 0.1), int(p["cy"] * sc + fw * 0.6)
            x0, y0 = max(0, x0), max(0, y0)
            ra, rb = a[y0:y1, x0:x1], b[y0:y1, x0:x1]
            if ra.size and ra.shape == rb.shape:
                energy[i, k] = np.abs(ra.astype(np.int16) - rb.astype(np.int16)).mean()
    win = max(1, int(1.0 / STEP))
    kernel = np.ones(win) / win
    smooth = np.stack([np.convolve(energy[:, k], kernel, mode="same") for k in range(len(people))], 1)
    active, cur, since = [], int(np.argmax(smooth[min(n - 1, win)])) if n else 0, 0.0
    for i in range(n):
        other = 1 - cur
        if since >= MIN_SHOT and smooth[i, other] > smooth[i, cur] * 1.25 + 0.2:
            cur, since = other, 0.0
        active.append(cur)
        since += STEP
    return active


def _track_x(info, person, crop_w):
    """Per-sample crop centre for one person, following drift with a deadzone."""
    sw = info["w"]
    xs = []
    last = person["cx"]
    for s in info["samples"]:
        near = [f for f in s["faces"] if abs(f[0] - person["cx"]) < 0.25 * sw]
        if near:
            last = min(near, key=lambda f: abs(f[0] - last))[0]
        xs.append(last)
    lo, hi = crop_w / 2, sw - crop_w / 2
    return [min(max(x, lo), hi) for x in xs]


def render(src, info, layout, out_w, out_h, ffmpeg_tail):
    """Decode src, reframe every frame, and pipe raw frames into an ffmpeg command.

    ffmpeg_tail: arguments after the raw-video input, e.g. ["-i", src, "-map", "0:v", ...].
    """
    cv2 = _cv2()
    people = _clusters(info)
    sw, sh, fps = info["w"], info["h"], info["fps"]
    if layout == "split" and len(people) < 2:
        layout = "vertical"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{out_w}x{out_h}",
           "-r", f"{fps:.3f}", "-i", "-"] + ffmpeg_tail
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cap = cv2.VideoCapture(src)
    n_samples = max(1, len(info["samples"]))

    if layout == "vertical":
        crop_w = int(sh * out_w / out_h) // 2 * 2
        tracks = [_track_x(info, p, crop_w) for p in people] or [[sw / 2] * n_samples]
        active = _speaker_timeline(info, people) if people else [0] * n_samples
        cam, prev_who = None, None
        i = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            si = min(n_samples - 1, int(i / fps / STEP))
            who = active[si] if active else 0
            target = tracks[who][si]
            if cam is None or who != prev_who:
                cam = target  # hard cut to the new speaker
            elif abs(target - cam) > DEADZONE * sw:
                cam += (target - cam) * EASE
            prev_who = who
            x0 = int(min(max(cam - crop_w / 2, 0), sw - crop_w))
            crop = frame[:, x0:x0 + crop_w]
            proc.stdin.write(cv2.resize(crop, (out_w, out_h), interpolation=cv2.INTER_CUBIC).tobytes())
            i += 1
    else:  # split
        top, bottom = sorted(people[:2], key=lambda p: p["cx"])
        panel_h = out_h // 2
        boxes = []
        for p in (top, bottom):
            ch = int(min(sh, max(p["fw"] * 3.2, sh * 0.5)))
            cw = int(ch * out_w / panel_h)
            if cw > sw:
                cw, ch = sw, int(sw * panel_h / out_w)
            x0 = int(min(max(p["cx"] - cw / 2, 0), sw - cw))
            y0 = int(min(max(p["cy"] - ch * 0.42, 0), sh - ch))
            boxes.append((x0, y0, cw, ch))
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            panels = [cv2.resize(frame[y:y + h, x:x + w], (out_w, panel_h), interpolation=cv2.INTER_CUBIC)
                      for x, y, w, h in boxes]
            img = np.vstack(panels)
            if img.shape[0] != out_h:
                img = cv2.resize(img, (out_w, out_h))
            proc.stdin.write(img.tobytes())
    cap.release()
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg failed while rendering reframed video")
    return layout, len(people)
