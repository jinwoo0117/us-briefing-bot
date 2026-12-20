#!/bin/bash
# 맥에서 한 번만 실행: 서학개미 자료를 맥이 켜질 때·깰 때(그리고 1시간마다 확인) 받아 올리도록 설정
# 실행: bash scripts/seohak_mac_setup.sh      지우기: bash scripts/seohak_mac_setup.sh remove
set -e
REPO="$(cd "$(dirname "$0")/.." && pwd)"
PY="$(command -v python3)"
LABEL="com.usbriefing.seohak"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
if [ "$1" = "remove" ]; then
  launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true; rm -f "$PLIST"; echo "지웠어요"; exit 0
fi
"$PY" -c "import requests, yaml" 2>/dev/null || "$PY" -m pip install --user -q requests pyyaml
mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>$PY</string><string>-m</string><string>briefing.seohak_sync</string></array>
  <key>WorkingDirectory</key><string>$REPO</string>
  <key>RunAtLoad</key><true/>
  <key>StartInterval</key><integer>3600</integer>
  <key>StandardOutPath</key><string>$HOME/Library/Logs/seohak_sync.log</string>
  <key>StandardErrorPath</key><string>$HOME/Library/Logs/seohak_sync.log</string>
  <key>EnvironmentVariables</key><dict><key>PATH</key><string>/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin</string></dict>
</dict></plist>
PL
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "설정 완료. 기록: ~/Library/Logs/seohak_sync.log"
