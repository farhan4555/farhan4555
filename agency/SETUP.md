# Podsnips agency: setting up the M1 Mac

The M1 becomes a dedicated machine that runs the agency by itself:

- **12:00 and 18:00 daily:** `/daily` runs 4 campaigns (scan, clip, post, submit, log).
- **Sunday 19:00:** `/weekly` reviews the numbers and updates the rules.

You check in from your MacBook Pro or phone. Plan for about 1 hour, once.

## The team (who does what)
| Role | Done by | When |
| --- | --- | --- |
| Market analyst | `clipper/scan_campaigns.py` + Claude | every /daily, and the full review in /weekly |
| Creative + reels planner | Claude (picks moments, writes hooks and captions) | every /daily |
| Video editor | `clipper/make_clip.py` (Whisper captions, 9:16, hook bar) | every /daily |
| Marketer / distribution | Claude in Chrome (posts to TikTok, Instagram, YouTube; submits to Content Rewards) | every /daily |
| Data analyst | `/weekly` | Sundays |
| Advisor (Farhan) | you | logins, codes, CAPTCHAs, decisions that cost money |

Memory lives in `STATUS.md` (state, portfolio, rules learned) and the tracker sheet, not in chat history.

## 1. Prepare the M1 (with the monitor connected)
1. Plug it into **power** and the monitor. Keep the lid **open**: a broken screen is fine, turn its brightness to zero. Lid-closed mode also works, but then the monitor must stay connected.
2. Update macOS: System Settings → General → Software Update.
3. Make sure it's on Wi-Fi, or better, ethernet.

## 2. Set it to run without you
1. **Automatic login:** System Settings → Users & Groups → "Automatically log in as" → your user. This lets it come back after a power cut. If FileVault blocks this, you can keep FileVault on, but then after a power cut you'll need to type the password once.
2. **Screen Sharing** (so you can see and control it from your MacBook Pro without the monitor): System Settings → General → Sharing → turn on **Screen Sharing**. From your MacBook Pro: Finder → Network → pick the M1 → Share Screen.
3. **Sleep:** the setup script disables system sleep. Display sleep is fine; only system sleep breaks things.

## 3. Run the setup script
Open Terminal on the M1 and run these two commands. Don't pipe the script into bash: it needs to ask for your Mac password. Your user must be an Admin.
```bash
curl -fsSL https://raw.githubusercontent.com/farhan4555/farhan4555/claude/awesome-thompson-kpe2vu/agency/setup.sh -o ~/setup.sh
```
```bash
bash ~/setup.sh
```
It installs Homebrew, ffmpeg, Python tools, Chrome and Claude Code. It also clones the repo to `~/agency/farhan4555`, turns off sleep, sets restart after power loss, and loads the 3 schedules.

## 4. Sign in to everything (on the M1, once)
1. **Chrome:** open it and create a profile called "Podsnips". Sign in to:
   - Content Rewards
   - TikTok (@getpodsnips)
   - Instagram (Podsnips)
   - YouTube as PodSnips (check the channel picker)
   - Google (for the tracker sheet)
2. **Claude in Chrome:** install the extension in that profile from the Chrome Web Store and sign in with your Claude account. In the extension's permissions, allow contentrewards.com, tiktok.com, instagram.com, studio.youtube.com, youtube.com and docs.google.com.
3. **Claude Code:** in Terminal:
   ```bash
   cd ~/agency/farhan4555 && claude
   ```
   Then:
   - `/login` → sign in with your Claude account (not API billing).
   - `/chrome` → **Turn on by default**.
   - Press shift+tab until the footer shows **auto mode on**.
   - `/model` → **Sonnet** for routine runs.
4. **Remote Control** (so you, and Claude cloud sessions, can reach this Mac for fixes): install the Claude desktop app → Settings → Claude Code → Remote Control → add the folder `~/agency/farhan4555`.

## 5. Test run
```bash
~/agency/farhan4555/agency/run.sh /daily
```
A Terminal window opens and runs the batch. Watch the first run. When it asks to allow a command or site that it will need every day (the clipper scripts, ffmpeg, git pull/commit/push, the 5 sites), choose the "always allow" / "don't ask again" option, so the scheduled runs don't stop to wait for you. Logs go to `~/agency/logs/`.

## 6. Daily life after setup
- It runs itself at 12:00 and 18:00, plus Sundays at 19:00.
- You glance at its report: the last Terminal window, `STATUS.md`, or the tracker sheet.
- If something needs you (a login code, a CAPTCHA), it stops and says so. Fix it through Screen Sharing.
- To run one extra batch by hand: `~/agency/farhan4555/agency/run.sh /daily`

## Troubleshooting
| Problem | Fix |
| --- | --- |
| Run didn't start | `launchctl list \| grep podsnips` should list 3 jobs; re-run setup.sh |
| "Chrome extension not connected" | Open Chrome (Podsnips profile), then in Claude `/chrome` → Reconnect extension |
| Run stuck on a permission question | Answer it with "always allow" via Screen Sharing; it won't ask again |
| Usage limit reached | Wait for the reset, or move a run to a later time; keep `/model` on Sonnet |
| Logged out of a platform | Sign in again in the Podsnips Chrome profile via Screen Sharing |
| Mac was asleep | `pmset -g` should show `sleep 0`; re-run setup.sh |
