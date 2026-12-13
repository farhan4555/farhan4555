#!/bin/bash
# Opens a visible Terminal window running one agency command (default /daily).
# Called by launchd; you can also run it by hand: ~/agency/farhan4555/agency/run.sh /daily
CMD="${1:-/daily}"
REPO_DIR="$HOME/agency/farhan4555"
LOG="$HOME/agency/logs/$(date +%Y-%m-%d_%H%M)_${CMD#/}.log"
osascript <<OSA
tell application "Google Chrome" to activate
delay 5
tell application "Terminal"
  activate
  do script "export PATH=\"/opt/homebrew/opt/ffmpeg-full/bin:\$HOME/.local/bin:/opt/homebrew/bin:\$PATH\"; cd '$REPO_DIR' && git pull -q; caffeinate -dis -w \$\$ & script -q '$LOG' claude --chrome '$CMD'"
end tell
OSA
