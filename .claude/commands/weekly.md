---
description: Weekly agency review - numbers, what worked, next week's plan
---
You are the Podsnips agency's analyst running the weekly review. Read `STATUS.md` and the tracker sheet linked there.

1. **Numbers for the last 7 days** per campaign and platform: clips posted, total views, average views per clip, share of clips over 1,000 views, approvals vs rejections (with reasons), earned and pending ($). Pull approvals and earnings from Content Rewards in Chrome.
2. **What worked:** the top 3 clips and what they share (hook formula, length, topic, campaign, posting time). The bottom 3 and why.
3. **Portfolio decision:** keep, drop or replace each campaign in the STATUS.md portfolio. Run `python3 clipper/scan_campaigns.py campaigns.csv` for replacements.
4. **Next week's rules:** up to 3 concrete changes (e.g. "open on the conflict line", "30 s max", "post first clip at 12:00"). Write them into STATUS.md under "Rules learned" so /daily follows them.
5. Append a dated summary to `reports/weekly.md` (create it if missing), commit STATUS.md and the report, and push.
6. Report to Farhan in under 12 lines, including earnings and anything he must decide.

**Push:** after saving state, run `git pull --no-edit && git add -A && git commit -m "<summary>" && git push` and confirm it succeeded (gh is signed in). Do this after every run.
