#!/usr/bin/env python3
"""
Agent Desktop Vision — Python Client
Simple client for capturing screenshots from the Agent Desktop Vision service.

Usage:
    python3 client.py              → Capture to /tmp/screenshot.png
    python3 client.py save         → Capture and save to ~/screenshots/
    python3 client.py window NAME    → Capture specific window
    python3 client.py monitor N      → Capture specific monitor
"""

import sys
import os
import requests

API_KEY = os.environ.get("AGENT_VISION_API_KEY", "agent-vision-local")
HOST = os.environ.get("AGENT_VISION_HOST", "127.0.0.1")
PORT = os.environ.get("AGENT_VISION_PORT", "8765")
BASE_URL = f"http://{HOST}:{PORT}"

def capture(save=False, window=None, monitor=None):
    url = f"{BASE_URL}/api/v1/screenshot"
    params = {}
    if save:
        params["save"] = "true"
    if window:
        params["window"] = window
    if monitor is not None:
        params["monitor"] = monitor
    
    resp = requests.get(url, headers={"X-Api-Key": API_KEY}, params=params, timeout=30)
    resp.raise_for_status()
    
    if save:
        data = resp.json()
        print(f"✅ Screenshot saved!")
        print(f"   Path: {data['saved_path']}")
        print(f"   Size: {data['size_bytes']:,} bytes")
        print(f"   Capture time: {data['capture_time_ms']} ms")
        return data["saved_path"]
    else:
        out = "/tmp/screenshot.png"
        with open(out, "wb") as f:
            f.write(resp.content)
        print(f"✅ Screenshot saved to {out} ({len(resp.content):,} bytes)")
        return out

def health():
    resp = requests.get(f"{BASE_URL}/health", timeout=10)
    data = resp.json()
    print(f"Status: {data['status']}")
    print(f"Backend: {data['backend']}")
    print(f"Monitors: {data['monitors_count']}")
    for m in data.get("monitors", []):
        print(f"  Monitor {m['id']}: {m['width']}x{m['height']}")
    return data

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "health":
        health()
    else:
        save = len(sys.argv) > 1 and sys.argv[1] == "save"
        window = None
        monitor = None
        if len(sys.argv) > 2:
            if sys.argv[1] == "window":
                window = sys.argv[2]
            elif sys.argv[1] == "monitor":
                monitor = int(sys.argv[2])
        capture(save=save, window=window, monitor=monitor)
