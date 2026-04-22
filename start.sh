#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

# Create virtual env if missing
if [[ ! -d .venv ]]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

# Activate and install deps
source .venv/bin/activate
pip install -q -r requirements.txt

# API key from env or generate
export AGENT_VISION_API_KEY="${AGENT_VISION_API_KEY:-agent-vision-local}"
export AGENT_VISION_PORT="${AGENT_VISION_PORT:-8765}"
export AGENT_VISION_HOST="${AGENT_VISION_HOST:-127.0.0.1}"

# Ensure save dir exists
mkdir -p ~/screenshots

echo "Starting Agent Desktop Vision..."
echo "  Host: $AGENT_VISION_HOST:$AGENT_VISION_PORT"
echo "  API Key: ${AGENT_VISION_API_KEY:0:4}...${AGENT_VISION_API_KEY: -4}"

exec python3 server.py
