# Clipper

Tools for the Content Rewards clipping side hustle.

## scan_campaigns.py: the market analyst
Reads every public campaign on contentrewards.com (sitemap + each campaign's `.md` page, no login),
scores them (rate, budget left, payout threshold, freshness, niche fit) and writes `campaigns.csv`.

```bash
python3 clipper/scan_campaigns.py campaigns.csv
```

## make_clip.py: the video editor
Cuts a moment from a long video into a 1080x1920 short: blurred background, hook title bar,
word-by-word captions timed by Whisper. Also writes the transcript next to the clip.

```bash
pip install faster-whisper yt-dlp numpy
python3 clipper/make_clip.py source.mp4 --start 1:02 --end 1:38 --hook "He said no to $10M" -o clip01.mp4
```

Use campaign-provided footage (the asset pack you get after joining). `--crop face` fills the frame
instead of letterboxing; `--model base` is faster, `--model medium` more accurate.
