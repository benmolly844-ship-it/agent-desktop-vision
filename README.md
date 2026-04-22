# Agent Desktop Vision

> AI Screenshot Capture Service — REST API for desktop/window screenshots on Linux

[![Python](https://img.shields.io/badge/python-3.8%2B-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688)](https://fastapi.tiangolo.com)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A lightweight, fast REST API service for capturing desktop screenshots on Linux systems. Built for AI agents, automation workflows, and remote monitoring.

## Features

- **Full Desktop Capture** — capture entire screen in ~0.5 seconds
- **Window-Specific Capture** — target specific windows by name or title
- **Multi-Monitor Support** — capture specific monitors by index
- **Multi-Backend** — auto-detects and uses best available: `gnome-screenshot`, `grim`, `ImageMagick`, or `mss`
- **Save or Stream** — save to disk or return raw PNG bytes
- **Secure** — localhost-only binding, API key authentication
- **Fast** — sub-second capture time on Ubuntu 24.04

## Requirements

- **OS:** Linux (Ubuntu 20.04+ recommended)
- **Python:** 3.8 or higher
- **Desktop Environment:** GNOME, KDE, or any with `gnome-screenshot`, `grim`, or `ImageMagick`
- **Optional:** `xdotool` for window-specific capture

## Quick Start

### 1. Clone & Setup

```bash
git clone https://github.com/benmolly844-ship-it/agent-desktop-vision.git
cd agent-desktop-vision
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Start the Server

```bash
./start.sh
```

Server runs on `http://127.0.0.1:8765`

### 3. Capture a Screenshot

```bash
# Capture and display
curl -H "X-Api-Key: agent-vision-local" \
  http://127.0.0.1:8765/api/v1/screenshot \
  -o screenshot.png

# Capture and save to disk
curl -H "X-Api-Key: agent-vision-local" \
  "http://127.0.0.1:8765/api/v1/screenshot?save=true" \
  | jq '.saved_path'
```

## API Reference

### Health Check

```
GET /health
```

Returns service status, detected monitors, and available backends.

### Capture Screenshot

```
GET /api/v1/screenshot
```

**Headers:**
| Header | Value |
|--------|-------|
| `X-Api-Key` | Your API key |

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `monitor` | int | Monitor index (1-based) |
| `window` | string | Window title/name substring |
| `save` | bool | Save to disk and return metadata |

**Responses:**
- `save=false` (default): Raw PNG image
- `save=true`: JSON with metadata + base64 image

## Python Client

```python
from client import capture

# Simple capture
capture()

# Save with metadata
capture(save=True)

# Capture specific window
capture(window="Chrome")

# Capture specific monitor
capture(monitor=1)
```

## Configuration

Set via environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `AGENT_VISION_API_KEY` | `agent-vision-local` | API key for auth |
| `AGENT_VISION_HOST` | `127.0.0.1` | Bind host |
| `AGENT_VISION_PORT` | `8765` | Bind port |
| `AGENT_VISION_SAVE_DIR` | `~/screenshots` | Save directory |

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│   Client    │────▶│  FastAPI     │────▶│  gnome-screenshot│
│  (curl/     │     │  Server      │     │  grim            │
│   python)   │◀────│  :8765       │◀────│  ImageMagick     │
└─────────────┘     └──────────────┘     │  mss (fallback)  │
                                         └─────────────────┘
```

## Backends

The service auto-detects and uses the best available screenshot backend:

1. **gnome-screenshot** — GNOME's built-in tool, most reliable on Ubuntu
2. **grim** — Wayland-native screenshot tool
3. **ImageMagick `import`** — X11 capture via `xdotool` window targeting
4. **mss** — Pure Python fallback (cross-platform, slower)

## Security

- **Localhost only** — server binds to `127.0.0.1` by default
- **API key required** — all endpoints require `X-Api-Key` header
- **No persistent storage** — captures are ephemeral unless `save=true`
- **Privacy first** — no external services, all processing local

## Project Structure

```
agent-desktop-vision/
├── server.py          # FastAPI application
├── client.py          # Python client library
├── screenshot.sh      # Bash one-liner client
├── start.sh           # Setup & launch script
├── status.sh          # Status checker
├── requirements.txt   # Python dependencies
├── agent-vision.desktop  # Desktop shortcut
├── agent-vision.service  # systemd service file
└── README.md          # This file
```

## Use Cases

- **AI Agent Vision** — let AI assistants "see" the desktop
- **Remote Support** — capture and share screen issues
- **Automation** — trigger screenshots from scripts and workflows
- **Testing** — capture UI states during automated tests
- **Monitoring** — periodic screen capture for documentation

## Contributing

Contributions welcome! Areas to help:

- macOS/Windows support
- More backends (e.g., `spectacle`, `scrot`)
- Better Wayland support
- Video capture mode
- WebSocket streaming

## License

MIT License — see [LICENSE](LICENSE) for details.

## Credits

Built by **Kimi** for the Vision Team. 
Part of the [OpenClaw](https://github.com/openclaw/openclaw) ecosystem.
