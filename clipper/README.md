# Clipper

Tools for the Content Rewards clipping side hustle.

## scan_campaigns.py: the market analyst
Reads every public campaign on contentrewards.com (sitemap + each campaign's `.md` page, no login),
scores them (rate, budget left, payout threshold, freshness, niche fit) and writes `campaigns.csv`.

```bash
python3 clipper/scan_campaigns.py campaigns.csv
```

## make_clip.py: the video editor (v2)
Cuts a moment from a long video into a 1080x1920 short: a layout chosen per camera shot, a bold hook box,
word-by-word captions timed by Whisper, and audio at -14 LUFS. Also writes the transcript next to the clip.

```bash
pip install faster-whisper yt-dlp numpy "opencv-python-headless>=4.8,<5"
python3 clipper/make_clip.py source.mp4 --start 1:02 --end 1:38 --hook "He said no to $10M" -o clips/clip01.mp4
python3 clipper/qa_clip.py clips/clip01.mp4      # must print PASS; then look at clip01_sheet.png
```

How `reframe.py` frames each shot:
- It finds hard cuts and dissolves, then detects faces every 0.2 s with YuNet (`models/face_detection_yunet_2023mar.onnx`, MIT licence). YuNet finds the small faces in wide shots.
- **One person** (or two sitting close): full-screen crop on the face, zoomed in when the face is small.
- **Two people far apart** (wide two-shot): split screen, left person on top, right person below.
- **No face** (b-roll, logo, screen): the 16:9 frame over a blurred copy, for that shot only.
- A stray shot under 1 s at the start or end (such as a frame of another video) is trimmed off.
- Captions move to suit each shot: chest height on full-screen shots, the seam on split, below the frame on fit.

`--layout single|split|fit` forces one layout for the whole clip (use `fit` for trailers, gameplay, screen recordings).

`qa_clip.py` fails a clip that:
- has no face at the start,
- shows a face less than 90% of the time, or goes more than 1 s with no face,
- has black frames, silence over 0.7 s, or the wrong loudness,
- is the wrong size or length.

It also writes a 1-frame-per-second contact sheet and a first-frame image for a visual check.
