---
description: Run today's Podsnips clipping batch (scan, clip, post, submit, log)
---
You are running the daily Podsnips clipping batch for Farhan. Farhan is the advisor; you do the work in his logged-in Chrome.
Playbook: https://claude.ai/artifact/R8T7fXbKikMpJrYCwguxds . Tools: clipper/README.md.

**Memory:** this command must work from a fresh session. Read `STATUS.md` in the repo root first: it holds the current state (clips, links, schedules, pending submissions, tracker link). Update it at the end of every run. Keep clip files in `clips/` in the repo (git-ignored), never in /tmp.

Do these in order and keep going without asking, except where marked STOP:

0. **Pending items first.** Finish anything STATUS.md lists as pending (unscheduled clips, unsubmitted links, deletions) before new work.

1. **Status first.** Open the tracker sheet and the Podsnips TikTok profile. Record current views for every clip posted in the last 7 days (fill the 24h / 7d columns). Check Content Rewards → submissions for approvals, rejections (with reasons) and earnings.
2. **Pick today's campaign.** Run `python3 clipper/scan_campaigns.py campaigns.csv`. Prefer campaigns that fit Podsnips (podcasts, interviews, tech/AI, business), pay on TikTok, have budget left, are accepting clips, and allow Canada. Re-use a joined campaign if it still has budget; otherwise join the best new one. Read the full brief and rules.
3. **Make 2 clips.** Download the campaign's provided footage. Find the 2 strongest 20–45 s moments (hook in the first 2 s, clear payoff). Run `make_clip.py --model medium` with an accurate hook. Read the transcript and fix any wrong caption words. Never invent or exaggerate claims.
4. **Post clip A now.** TikTok @getpodsnips: caption + 3–5 hashtags + #ad, Content disclosure → Branded content ON. Then within 30 minutes submit the link to the campaign in Content Rewards. Cross-post to YouTube Shorts on the **PodSnips** channel (never the personal FARHAN SHEIKH channel), with "Includes paid promotion" ticked.
5. **Clip B:** if the campaign allows, post it at least 2 hours later only if this session is still running; otherwise save it to `clips/queue/` and post it first thing in the next /daily run.
6. **Log** every post in the tracker: date, campaign, platform, link, hook, length (s), status.
7. **Save state** to STATUS.md: every clip with its file, links, post/schedule times, submission status, plus the tracker link and what is pending.
8. **Report** to Farhan in under 10 lines: what was posted (links), views so far, approvals/rejections, money earned/pending, and anything he must do.

STOP and ask Farhan only for: login codes, CAPTCHAs, connecting accounts, or anything that would cost money or delete something.
