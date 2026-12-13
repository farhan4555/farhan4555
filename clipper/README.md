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
pip install faster-whisper yt-dlp numpy "opencv-python-headless<5"
python3 clipper/make_clip.py source.mp4 --start 1:02 --end 1:38 --hook "He said no to $10M" -o clip01.mp4
```

Use campaign-provided footage (the asset pack you get after joining). `--model base` is faster,
`--model medium` more accurate. `--hook-secs 4` shows the hook bar for the first 4 s (0 = whole clip).

Layouts (`--layout`, default `auto`; `reframe.py` does the face work):
| Layout | Use for |
| --- | --- |
| `vertical` | Podcasts/interviews: full-screen 9:16 that follows the active speaker and cuts between speakers (min 1.5 s per shot) |
| `split` | Rapid back-and-forth between two people: one face on top, one below, captions on the seam |
| `blur` | Game trailers, gameplay, screen recordings, wide shots: the whole 16:9 frame over a blurred copy |
| `auto` | `vertical` when faces are found in 30%+ of the clip, otherwise `blur` |

Safe zones used: hook from y=290, captions centred around 60% of the height, extra right margin for the like/comment buttons.
