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
| 3 | He says you won't need apps anymore | Instinct AI – Noah Shinn | Live Dec 13 1:00 PM: tiktok.com/@getpodsnips/video/7718605466875612424 | Live Dec 13 1:00 PM (public): youtube.com/shorts/NPqxDHqxwVA | Yes, Dec 13 ~1:02 PM (pending) |
| 2 | Why ads won't work for AI assistants | Instinct AI – Noah Shinn | Live Dec 13 2:59 PM (Branded content ON, #ad): tiktok.com/@getpodsnips/video/7718896082800954625 | Live Dec 13 ~3:00 PM (paid promotion): youtube.com/shorts/SAeID4rWWaI. Old 0:29 draft "Why ads won't work..." still sits in Studio, unused | Yes, Dec 13 ~3:01 PM (pending) |

## Pending
- Join Alan Frei, TestMu and Gurudev campaigns.
- (done Dec 13) clip 2 re-cut into clips/clip2.mp4; footage in clips/src/instinct_full.mp4 (youtube MfE0eOAo1CI). Old scratchpad clips were gone.
- Private duplicate of clip 1 (youtube.com/shorts/W77cwyCMyfA): Farhan will delete it from his other Mac. Leave it alone.
- Check Content Rewards for approvals/rejections of the 3 pending submissions (clips 1-3) and fill the 24h/7d view columns in the tracker.
- Stale 0:29 draft of clip 2 in YouTube Studio (PodSnips): delete it if not wanted (not deleted, nobody asked).

## Accounts
Podsnips TikTok (@getpodsnips), Instagram and YouTube (PodSnips channel) are all connected in Content Rewards (confirmed Dec 13). X is not connected.

## Rules learned
- Editor v2 (Dec 14, after Farhan called clips 1-3 bad): clips 1 and 3 used the blur layout (small video floating in blur, looked cheap) and clip 2 opened on a wide shot with the crop on the empty table (the old face detector couldn't see small faces). Clip 1 also opened on a 0.5 s frame of another video. make_clip.py now uses the YuNet face detector, finds camera cuts and dissolves, picks a layout per shot (full-screen face / split screen / fit-over-blur only for faceless shots) and trims stray edge shots. Blur for whole podcast clips is retired, and the vertical-vs-blur A/B test is cancelled.
- Every clip must pass `clipper/qa_clip.py` and a look at its contact sheet before posting.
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
- TikTok upload: browser upload tool caps files at 10 MB; make clips/clipN_upload.mp4 (about 2.5 Mb/s) if the clip is bigger. TikTok may show a "Turn on automatic content checks?" prompt (cancel it) and a product-tour tooltip (Got it). Branded content is under Show more > Disclose post content > Branded content. New posts can sit "Only me / Content under review" for a few minutes before going public; submit only once it shows Everyone.
- YouTube upload via Studio > Create > Upload; set Not made for kids, Show more > Yes paid promotion, Public.
