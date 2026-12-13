# Podsnips status

Updated by /daily at the end of every run. Read this first in a new session.

Tracker sheet: https://docs.google.com/spreadsheets/d/1J0fUQ5dLEiGsX2QUsCHgwgOtg1xht5V1OA8mjw4G4ZQ/edit ("Podsnips Clipping Tracker — Instinct AI campaign", filled Dec 13)

## Campaign portfolio (4 slots)
| Slot | Campaign | Rate per 1K | Pays on | Notes |
| --- | --- | --- | --- | --- |
| 1 | Instinct AI – Noah Shinn Interview (Clipping Culture) | up to $1.50 | TikTok, Instagram | Joined. Quality first. Tier 3 countries not paid |
| 2 | Alan Frei Clipping (business podcast) | $2.00 | TikTok, YouTube, Instagram | Join. Tag @alanfrei, put https://shop.alanfrei.com in caption only. Tier 1 + Europe incl. CA |
| 3 | TestMu Conference 2026: Session Clips (AI/software talks) | $3.00 | TikTok, Instagram, YouTube, X | Join. $1,000 budget, check rules |
| 4 | Gurudev Podcast Clipping (Clip Farm) | $1.25 | Instagram, YouTube, X (not TikTok) | Join once Instagram is connected; YouTube pays now |
| Backup | Hintora.ai Clipping | $2.00 | TikTok, Instagram | AI tool footage provided |

## Clips
| # | Hook | Campaign | TikTok | YouTube (PodSnips) | Submitted to Content Rewards |
| --- | --- | --- | --- | --- | --- |
| 1 | Her AI caught a phishing attack before dinner | Instinct AI – Noah Shinn | Live: tiktok.com/@getpodsnips/video/7718600158975511814 | Live: youtube.com/shorts/djucXEqucNU | Yes |
| 3 | He says you won't need apps anymore | Instinct AI – Noah Shinn | Live Dec 13 1:00 PM: tiktok.com/@getpodsnips/video/7718605466875612424 | Scheduled Dec 13 1:00 PM Alberta time (confirmed in Studio): youtube.com/shorts/NPqxDHqxwVA | Yes, Dec 13 ~1:02 PM (pending) |
| 2 | Why ads won't work for AI assistants | Instinct AI – Noah Shinn | Not uploaded; post ~3:00 PM Alberta time Dec 13 from clips/clip2.mp4 (re-cut Dec 13, 27.7 s) | Old 0:29 draft exists (title only); post the new clips/clip2.mp4 as a new Short ~3:00 PM Alberta time | No |

## Pending
- Join Alan Frei, TestMu and Gurudev campaigns.
- (done Dec 13) clip 2 re-cut into clips/clip2.mp4; footage in clips/src/instinct_full.mp4 (youtube MfE0eOAo1CI). Old scratchpad clips were gone.
- Post clip 2 on TikTok (Branded content ON) and YouTube Shorts (paid promotion) ~3:00 PM Alberta time Dec 13, then submit the TikTok link within 30 min.
- Private duplicate of clip 1 (youtube.com/shorts/W77cwyCMyfA): Farhan will delete it from his other Mac. Leave it alone.
- Submit clip 2's TikTok link right after it posts (~3:00 PM Alberta time).

## Accounts
Podsnips TikTok (@getpodsnips), Instagram and YouTube (PodSnips channel) are all connected in Content Rewards (confirmed Dec 13). X is not connected.

## Rules learned
- Layout (research Dec 13): full-screen vertical that follows the speaker is the default for podcast clips; split for rapid back-and-forth; blurred frame only for trailers, gameplay, screens, wide shots. Borders/letterboxing alone don't count as original edits on Instagram.
- A/B test running: for the next 6 podcast clips, alternate vertical and blur for the same campaign; compare average % watched and 2-second hold in TikTok Studio analytics. /weekly decides the winner.
- Platform choice per campaign: post and submit on every connected platform the campaign pays on. Cross-post (without submitting) to other connected platforms only for growth.
- Instinct AI campaign pays TikTok + Instagram only, not YouTube.
- Always confirm YouTube Studio channel picker shows PodSnips before uploading.
- Keep the Mac awake; sleep disconnects the Chrome extension.
- Time: Alberta is on permanent UTC-6 since Nov 2026 (confirmed by Farhan Dec 13). Chrome and TikTok Studio times were correct; the Mac's tz data was outdated and is now set to America/Regina (UTC-6). If `date` and Chrome disagree, the right UTC offset is -06:00.
- Homebrew's plain ffmpeg has no libass, so make_clip.py's captions fail. Install `ffmpeg-full` (keg-only) and run with PATH=/opt/homebrew/opt/ffmpeg-full/bin:$PATH. setup.sh should install ffmpeg-full.
- Never leave the YouTube Studio channel picker on another channel: it is on PodSnips now (verified Dec 13).
- Instagram: Farhan decided (Dec 13) to skip Instagram for clips 1-3. From Dec 14, /daily also posts new clips on Reels (paid partnership label, #ad) and submits on campaigns that pay Instagram.
- Git: gh is signed in on this Mac. At the end of every run: git pull --no-edit && git add -A && git commit && git push. Confirm the push worked.
- Content Rewards submit dialog: pasting a brand-new TikTok link can fail with "couldn't read that from the platform". Fix: click the post's thumbnail card in the dialog (it lists the linked account's recent posts), tick the requirements box, Submit. The page then shows "Clip submitted". Check Submissions for exactly one new entry.
