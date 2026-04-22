#!/usr/bin/env bash
# Agent Desktop Vision — Quick Screenshot Client
# Usage: ./screenshot.sh [save]

API_KEY="${AGENT_VISION_API_KEY:-agent-vision-local}"
HOST="${AGENT_VISION_HOST:-127.0.0.1}"
PORT="${AGENT_VISION_PORT:-8765}"
SAVE_DIR="${AGENT_VISION_SAVE_DIR:-$HOME/screenshots}"

if [ "$1" = "save" ]; then
    echo "Capturing and saving screenshot..."
    curl -s "http://${HOST}:${PORT}/api/v1/screenshot?save=true" \
        -H "X-Api-Key: ${API_KEY}" | python3 -m json.tool
else
    OUT="${1:-/tmp/screenshot_$(date +%Y%m%d_%H%M%S).png}"
    echo "Capturing screenshot to ${OUT}..."
    curl -s "http://${HOST}:${PORT}/api/v1/screenshot" \
        -H "X-Api-Key: ${API_KEY}" -o "$OUT" \
        -w "HTTP %{http_code} | Size: %{size_download} bytes | Time: %{time_total}s\n"
    echo "Saved to: $OUT"
fi
