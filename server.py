#!/usr/bin/env python3
"""
Agent Desktop Vision — Screenshot Capture Service
FastAPI-based REST API for desktop/window screenshots.

Tries multiple backends in order of preference:
1. gnome-screenshot (GNOME)
2. grim (Wayland wlroots)
3. ImageMagick import (X11)
4. mss (Python, last resort)

Endpoints:
  GET /api/v1/screenshot              → full desktop capture
  GET /api/v1/screenshot?window=X       → capture specific window (limited support)
  GET /api/v1/screenshot?monitor=N      → capture specific monitor
  GET /api/v1/screenshot?save=true      → persist PNG to disk, return path
  GET /health                           → service health + system info

Security:
  - localhost only (uvicorn binds 127.0.0.1)
  - API key via X-Api-Key header
  - no persistent storage unless save=true
"""

import os
import io
import base64
import subprocess
import time
import shutil
from datetime import datetime, timezone

def now_iso():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
from typing import Optional

from fastapi import FastAPI, HTTPException, Header, Query
from fastapi.responses import Response, JSONResponse
from PIL import Image

# ─── Configuration ──────────────────────────────────────────────────────────
API_KEY = os.environ.get("AGENT_VISION_API_KEY", "agent-vision-local")
BIND_HOST = os.environ.get("AGENT_VISION_HOST", "127.0.0.1")
BIND_PORT = int(os.environ.get("AGENT_VISION_PORT", "8765"))
SAVE_DIR = os.environ.get("AGENT_VISION_SAVE_DIR", os.path.expanduser("~/screenshots"))
DISPLAY = os.environ.get("DISPLAY", ":0")
XAUTHORITY = os.environ.get("XAUTHORITY", "/run/user/1000/.mutter-Xwaylandauth.SS1VN3")

app = FastAPI(title="Agent Desktop Vision", version="1.0.0")

# ─── Helpers ────────────────────────────────────────────────────────────────

def get_env():
    """Build environment with DISPLAY and XAUTHORITY set."""
    env = {**os.environ, "DISPLAY": DISPLAY}
    if os.path.exists(XAUTHORITY):
        env["XAUTHORITY"] = XAUTHORITY
    return env

def find_backend() -> str:
    """Find the best available screenshot backend."""
    if shutil.which("gnome-screenshot"):
        return "gnome-screenshot"
    if shutil.which("grim") and os.environ.get("WAYLAND_DISPLAY"):
        return "grim"
    if shutil.which("import"):
        return "imagemagick"
    return "mss"

def capture_with_gnome_screenshot(window: Optional[str] = None) -> bytes:
    """Capture using gnome-screenshot."""
    env = get_env()
    tmp = "/tmp/gnome_shot.png"
    cmd = ["gnome-screenshot", "-f", tmp]
    if window:
        # Can't easily target a specific window name; fallback to full screen
        pass
    result = subprocess.run(cmd, capture_output=True, timeout=10, env=env)
    if result.returncode != 0:
        raise RuntimeError(f"gnome-screenshot failed: {result.stderr.decode('utf-8', 'replace')}")
    with open(tmp, "rb") as f:
        return f.read()

def capture_with_grim(monitor: Optional[int] = None) -> bytes:
    """Capture using grim (Wayland)."""
    env = {**get_env(), "XDG_RUNTIME_DIR": os.environ.get("XDG_RUNTIME_DIR", "/run/user/1000")}
    tmp = "/tmp/grim_shot.png"
    cmd = ["grim", tmp]
    result = subprocess.run(cmd, capture_output=True, timeout=10, env=env)
    if result.returncode != 0:
        raise RuntimeError(f"grim failed: {result.stderr.decode('utf-8', 'replace')}")
    with open(tmp, "rb") as f:
        return f.read()

def capture_with_imagemagick(window: Optional[str] = None) -> bytes:
    """Capture using ImageMagick import."""
    env = get_env()
    if window:
        # Try to get window id via xdotool
        try:
            result = subprocess.run(
                ["xdotool", "search", "--name", window],
                capture_output=True, text=True, timeout=5, env=env
            )
            if result.returncode == 0 and result.stdout.strip():
                win_id = result.stdout.strip().split("\n")[0]
                cmd = ["import", "-window", win_id, "png:-"]
                result = subprocess.run(cmd, capture_output=True, timeout=10, env=env)
                if result.returncode == 0:
                    return result.stdout
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

    # Full screen
    cmd = ["import", "-window", "root", "png:-"]
    result = subprocess.run(cmd, capture_output=True, timeout=10, env=env)
    if result.returncode != 0:
        raise RuntimeError(f"import failed: {result.stderr.decode('utf-8', 'replace')}")
    return result.stdout

def capture_with_mss(monitor: Optional[int] = None) -> bytes:
    """Capture using mss (fallback)."""
    import mss
    with mss.mss() as sct:
        if monitor is not None and 1 <= monitor < len(sct.monitors):
            img = sct.grab(sct.monitors[monitor])
        else:
            img = sct.grab(sct.monitors[1])
        pil_img = Image.frombytes("RGB", img.size, img.bgra, "raw", "BGRX")
        buf = io.BytesIO()
        pil_img.save(buf, format="PNG")
        return buf.getvalue()

def capture_screen(monitor: Optional[int] = None, window: Optional[str] = None) -> bytes:
    """Capture screen and return PNG bytes."""
    backend = find_backend()
    errors = []

    for be in ["gnome-screenshot", "grim", "imagemagick", "mss"]:
        if be == "gnome-screenshot" and shutil.which("gnome-screenshot"):
            try:
                return capture_with_gnome_screenshot(window)
            except Exception as e:
                errors.append(f"gnome-screenshot: {e}")
                continue
        elif be == "grim" and shutil.which("grim"):
            try:
                return capture_with_grim(monitor)
            except Exception as e:
                errors.append(f"grim: {e}")
                continue
        elif be == "imagemagick" and shutil.which("import"):
            try:
                return capture_with_imagemagick(window)
            except Exception as e:
                errors.append(f"imagemagick: {e}")
                continue
        elif be == "mss":
            try:
                return capture_with_mss(monitor)
            except Exception as e:
                errors.append(f"mss: {e}")
                continue

    raise RuntimeError(f"All backends failed: {'; '.join(errors)}")

# ─── Endpoints ──────────────────────────────────────────────────────────────

def require_auth(x_api_key: Optional[str] = Header(default=None)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")

@app.get("/health")
def health():
    monitors = []
    try:
        import mss
        with mss.mss() as sct:
            for i, mon in enumerate(sct.monitors[1:], 1):
                monitors.append({
                    "id": i,
                    "width": mon["width"],
                    "height": mon["height"],
                    "left": mon["left"],
                    "top": mon["top"]
                })
    except Exception:
        pass

    backend = find_backend()
    return JSONResponse({
        "status": "healthy",
        "version": "1.0.0",
        "time": now_iso(),
        "monitors": monitors,
        "monitors_count": len(monitors),
        "display": DISPLAY,
        "backend": backend,
        "backends_available": {
            "gnome-screenshot": shutil.which("gnome-screenshot") is not None,
            "grim": shutil.which("grim") is not None,
            "imagemagick": shutil.which("import") is not None,
            "mss": True  # always available as last resort
        }
    })

@app.get("/api/v1/screenshot")
def screenshot(
    monitor: Optional[int] = Query(default=None, description="Monitor index (1-based)"),
    window: Optional[str] = Query(default=None, description="Window name/title substring"),
    save: bool = Query(default=False, description="Save PNG to disk"),
    x_api_key: str = Header(..., alias="X-Api-Key")
):
    require_auth(x_api_key)

    start = time.time()
    png_bytes = capture_screen(monitor=monitor, window=window)
    elapsed = round((time.time() - start) * 1000, 2)

    response_payload = {
        "success": True,
        "capture_time_ms": elapsed,
        "size_bytes": len(png_bytes),
        "monitor": monitor,
        "window": window,
        "saved": False,
        "timestamp": now_iso(),
    }

    if save:
        os.makedirs(SAVE_DIR, exist_ok=True)
        fname = now_iso().replace("-","").replace(":","").replace("T","_")[:15] + "_screenshot.png"
        fpath = os.path.join(SAVE_DIR, fname)
        with open(fpath, "wb") as f:
            f.write(png_bytes)
        response_payload["saved"] = True
        response_payload["saved_path"] = fpath

    # Return base64-encoded JSON if save=true, otherwise raw PNG
    if save:
        response_payload["image_base64"] = base64.b64encode(png_bytes).decode("utf-8")
        return JSONResponse(response_payload)
    else:
        headers = {"X-Capture-Time-Ms": str(elapsed)}
        return Response(content=png_bytes, media_type="image/png", headers=headers)

# ─── Main ───────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    print(f"🖥️  Agent Desktop Vision starting on http://{BIND_HOST}:{BIND_PORT}")
    print(f"   API Key: {API_KEY[:4]}...{API_KEY[-4:]}")
    print(f"   Save dir: {SAVE_DIR}")
    print(f"   Display: {DISPLAY}")
    print(f"   Backend: {find_backend()}")
    uvicorn.run(app, host=BIND_HOST, port=BIND_PORT, log_level="info")
