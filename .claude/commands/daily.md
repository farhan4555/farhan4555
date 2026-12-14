---
description: Run today's Podsnips clipping batch across 4 campaigns (scan, clip, post, submit, log)
---
You are running the daily Podsnips clipping batch for Farhan. Farhan is the advisor; you do the work in his logged-in Chrome.
Playbook: https://claude.ai/artifact/R8T7fXbKikMpJrYCwguxds . Tools: clipper/README.md.
**Time:** all times are Alberta Time: UTC-6 all year (permanent since Nov 2026). The Mac is set to America/Regina (also UTC-6) until macOS has the new Alberta rules. If `date` and Chrome ever disagree, check the UTC offset: the correct one is -06:00.

**Memory:** this command must work from a fresh session. Read `STATUS.md` in the repo root first: it holds the current state (clips, links, schedules, pending submissions, tracker link). Update it at the end of every run. Keep clip files in `clips/` in the repo (git-ignored), never in /tmp.

Do these in order and keep going without asking, except where marked STOP:

0. **Pending items first.** Finish anything STATUS.md lists as pending (unscheduled clips, unsubmitted links, deletions) before new work.

1. **Status first.** Open the tracker sheet and the Podsnips TikTok profile. Record current views for every clip posted in the last 7 days (fill the 24h / 7d columns). Check Content Rewards → submissions for approvals, rejections (with reasons) and earnings.
2. **Keep a portfolio of 4 active campaigns.** STATUS.md lists the portfolio. Run `python3 clipper/scan_campaigns.py campaigns.csv`. Drop any campaign that is out of budget, paused, or got 10+ clips without one passing 1,000 views. Fill empty slots with the best new campaigns that fit Podsnips (podcasts, interviews, tech/AI, business), are accepting clips, allow Canada, and have budget left. Join them and read each full brief. Note in STATUS.md which platforms each campaign pays on.
3. **Make 1 clip per campaign (4 clips).** Use each campaign's provided footage (download at up to 4K).
   - **Pick the moment from the transcript, not by guessing.** First transcribe the whole source (or the campaign's suggested part). Then list 5 candidates with start/end, the opening line and the payoff line, and score each 1-10 on: hook (the first sentence works with no context: no "so", "and", "like I said", or unexplained "he/it"), standalone context, payoff (ends on a punchline or conclusion, not mid-thought), and novelty. Keep the best one, 20-45 s. Snap start/end to sentence boundaries. The first 2 seconds must be the strongest line.
   - **Render:** `python3 clipper/make_clip.py SOURCE --start .. --end .. --hook "..." --model base -o clips/clipN.mp4` with the default `--layout auto`. It picks a layout per camera shot (full-screen face crop, split screen when two people sit far apart, framed-over-blur only for shots with no face) and trims stray cutaways at the edges. Force `--layout fit` only for trailers, gameplay or screen recordings. Hook: at most 7 words, specific, no clickbait the clip doesn't pay off.
   - **QA gate (mandatory):** run `python3 clipper/qa_clip.py clips/clipN.mp4` (add `--no-face-ok` only for gameplay/trailers). If it prints FAIL, fix it (move start/end, change the layout) and re-render. Never post a FAIL. Then open and look at `clips/clipN_sheet.png` and `clips/clipN_first.png` yourself. Check that every face is fully in frame, nobody is cut off, captions are readable and not covering eyes or mouths, the hook doesn't cover a face, and there's no frame from a different video. If anything looks off, fix it and re-render.
   - Read the `.txt` transcript and fix wrong caption words by hand. Use `--model medium` only if many words are wrong. Each campaign gets its own edit: never submit the same edit to two campaigns. Never invent or exaggerate claims.
4. **Post and submit in rounds, right away (no scheduling).** For each clip, one campaign at a time:
   - Read the campaign's "Rates by platform" and pick the platforms yourself: post and submit on every connected platform it pays on (TikTok, Instagram, YouTube are all connected; X is not). Post now on: TikTok @getpodsnips (Branded content ON, #ad), Instagram Reels (paid partnership label, #ad) once connected, YouTube Shorts on the **PodSnips** channel ("Includes paid promotion" ticked; check the channel picker first).
   - Submit each paying link to that campaign in Content Rewards straight after posting, well inside the 30-minute window.
   - If YouTube doesn't pay for that campaign, still cross-post there for channel growth, but don't submit it.
   - Wait about 20–30 minutes before posting the next campaign's clip, so posts don't compete. Keep TikTok to at most 6 posts a day.
5. **Leftovers:** any clip not posted this run goes into `clips/queue/` and STATUS.md, to be posted first next run.
6. **Log** every post in the tracker: date, campaign, platform, link, hook, length (s), status.
7. **Save state** to STATUS.md: every clip with its file, links, post/schedule times, submission status, plus the tracker link and what is pending.
8. **Report** to Farhan in under 10 lines: what was posted (links), views so far, approvals/rejections, money earned/pending, and anything he must do.

STOP and ask Farhan only for: login codes, CAPTCHAs, connecting accounts, or anything that would cost money or delete something.

**Push:** after saving state, run `git pull --no-edit && git add -A && git commit -m "<summary>" && git push` and confirm it succeeded (gh is signed in). Do this after every run.
