#!/bin/zsh
# Install (or remove with --uninstall) the daily FlatHunt run on macOS.
# Usage: scripts/install-schedule.sh [HH:MM]   (default 09:00)
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="com.flathunt.daily"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

if [[ "$1" == "--uninstall" ]]; then
  launchctl unload "$PLIST" 2>/dev/null || true
  rm -f "$PLIST"; echo "Removed $LABEL"; exit 0
fi

TIME="${1:-09:00}"; HOUR=$((10#${TIME%%:*})); MIN=$((10#${TIME##*:}))
mkdir -p "$ROOT/data/logs" "$HOME/Library/LaunchAgents"
chmod +x "$ROOT/scripts/run-daily.sh"
cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>$ROOT/scripts/run-daily.sh</string></array>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>$HOUR</integer><key>Minute</key><integer>$MIN</integer></dict>
  <key>StandardErrorPath</key><string>$ROOT/data/logs/launchd.err</string>
</dict>
</plist>
PLIST
plutil -lint "$PLIST" >/dev/null
launchctl unload "$PLIST" 2>/dev/null || true
launchctl load "$PLIST"
printf "Scheduled FlatHunt daily at %02d:%02d. Logs: %s/data/logs/\n" $HOUR $MIN "$ROOT"
