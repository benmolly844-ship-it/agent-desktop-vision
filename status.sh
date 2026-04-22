#!/bin/bash
echo "=== Agent Desktop Vision Status ==="
echo ""
# Check if server is running
if curl -s http://127.0.0.1:8765/health > /dev/null 2>&1; then
    echo "✅ Server is RUNNING on http://127.0.0.1:8765"
    curl -s http://127.0.0.1:8765/health | python3 -m json.tool 2>/dev/null | grep -E "(status|backend|monitors_count)"
else
    echo "❌ Server is NOT RUNNING"
    echo "   Start with: ./start.sh"
fi
echo ""
echo "API Key: ${AGENT_VISION_API_KEY:-agent-vision-local}"
echo "Save Dir: ${AGENT_VISION_SAVE_DIR:-$HOME/screenshots}"
