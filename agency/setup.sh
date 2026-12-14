#!/bin/bash
# Podsnips agency: one-time setup for the dedicated M1 Mac. Safe to re-run.
set -e
REPO_DIR="$HOME/agency/farhan4555"
BRANCH="claude/awesome-thompson-kpe2vu"

echo "== 1/6 Homebrew"
if ! command -v brew >/dev/null; then
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> "$HOME/.zprofile"
fi
eval "$(/opt/homebrew/bin/brew shellenv)"

echo "== 2/6 Video and Python tools"
brew install ffmpeg-full python@3.12 git   # ffmpeg-full has libass (burned-in captions)
grep -q "ffmpeg-full" "$HOME/.zprofile" 2>/dev/null || echo 'export PATH="/opt/homebrew/opt/ffmpeg-full/bin:$PATH"' >> "$HOME/.zprofile"
brew install --cask google-chrome || true
python3.12 -m pip install --user --upgrade --break-system-packages faster-whisper yt-dlp numpy "opencv-python-headless>=4.8,<5"

echo "== 3/6 Claude Code"
if ! command -v claude >/dev/null && [ ! -x "$HOME/.local/bin/claude" ]; then
  curl -fsSL https://claude.ai/install.sh | bash
fi
grep -q '.local/bin' "$HOME/.zprofile" 2>/dev/null || echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.zprofile"
# make `python3` mean Homebrew's python3.12 (which has faster-whisper), ahead of Apple's python3
mkdir -p "$HOME/.local/bin"
ln -sf /opt/homebrew/bin/python3.12 "$HOME/.local/bin/python3"

echo "== 4/6 Repo"
mkdir -p "$HOME/agency"
if [ -d "$REPO_DIR/.git" ]; then git -C "$REPO_DIR" pull; else
  git clone -b "$BRANCH" https://github.com/farhan4555/farhan4555.git "$REPO_DIR"; fi
mkdir -p "$REPO_DIR/clips/queue" "$HOME/agency/logs"

echo "== 5/6 Never sleep, restart after power loss, wake daily (needs your Mac password)"
sudo pmset -a sleep 0 disksleep 0 displaysleep 5 autorestart 1 womp 1 powernap 0
sudo pmset repeat wakeorpoweron MTWRFSU 11:45:00

echo "== 6/6 Scheduled runs (12:00 and 18:00 daily, weekly review Sunday 19:00)"
chmod +x "$REPO_DIR/agency/run.sh"
for job in daily-noon daily-evening weekly; do
  sed -e "s|__HOME__|$HOME|g" "$REPO_DIR/agency/launchd/com.podsnips.$job.plist" > "$HOME/Library/LaunchAgents/com.podsnips.$job.plist"
  launchctl unload "$HOME/Library/LaunchAgents/com.podsnips.$job.plist" 2>/dev/null || true
  launchctl load "$HOME/Library/LaunchAgents/com.podsnips.$job.plist"
done

echo
echo "Done. Next: follow agency/SETUP.md from step 4 (sign-ins, Chrome extension, test run)."
