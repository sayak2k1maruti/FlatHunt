#!/bin/zsh -l
# Daily FlatHunt run, started by launchd (see scripts/install-schedule.sh).
# Needs the Mac awake, Chrome open and the Claude in Chrome extension connected.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1
mkdir -p data/logs
LOG="data/logs/$(date +%F).log"
echo "=== $(date) ===" >> "$LOG"
claude -p "/flathunt run" --chrome \
  --allowedTools "Read" "Write" "Edit" "Glob" "Grep" "Agent" "WebSearch" "ToolSearch" "Skill" \
                 "Bash(python3 scripts/store.py:*)" "Bash(mkdir:*)" "Bash(ls:*)" \
                 "ArtifactData" "PushNotification" "mcp__claude-in-chrome__*" \
  >> "$LOG" 2>&1
echo "=== exit $? ===" >> "$LOG"
