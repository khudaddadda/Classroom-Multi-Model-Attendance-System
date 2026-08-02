# camera_manager.py
"""
Unified multi-camera support for the attendance system.

The whole point of this module is to let a super admin connect ANY kind of
camera to the software, while every existing recognition module keeps working
unchanged. It supports these source types, all of which resolve to a value that
OpenCV's cv2.VideoCapture() accepts natively:

    - usb   : local / USB webcam, opened by integer device index
    - rtsp  : IP / network camera over RTSP (CCTV, ONVIF cameras, NVRs ...)
    - http  : IP camera or MJPEG stream over HTTP
    - phone : a phone used as a camera (IP Webcam / DroidCam apps) - like http
    - file  : a local video file (handy for testing without hardware)

Cameras are stored in cameras.json. Exactly one camera is "active" at a time;
the recognition pipeline opens that active camera. This module deliberately
imports no GUI library so it can be unit-tested on its own.
"""

import json
import os
import time
import random

try:
    import cv2
except Exception:  # pragma: no cover - cv2 is always present in this app
    cv2 = None


CAMERAS_FILE = "cameras.json"
LEGACY_INDEX_FILE = "camera_config.txt"

# Camera source types
TYPE_USB = "usb"
TYPE_RTSP = "rtsp"
TYPE_HTTP = "http"
TYPE_PHONE = "phone"
TYPE_FILE = "file"

VALID_TYPES = (TYPE_USB, TYPE_RTSP, TYPE_HTTP, TYPE_PHONE, TYPE_FILE)

# Types whose source is a URL built from ip/port/user/pass/path
_URL_TYPES = (TYPE_RTSP, TYPE_HTTP, TYPE_PHONE)


def _default_camera():
    """A camera record with every field present (so reads are always safe)."""
    return {
        "id": "",
        "name": "",
        "type": TYPE_USB,
        "device_index": 0,
        "ip": "",
        "port": "",
        "username": "",
        "password": "",
        "path": "",
        "url": "",          # optional full-URL override for url-based types
        "active": False,
    }


def _new_id():
    """Simple, dependency-free unique id."""
    return f"cam_{int(time.time() * 1000)}_{random.randint(100, 999)}"


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------
def load_cameras():
    """Return the list of configured cameras (migrating legacy config once)."""
    if os.path.exists(CAMERAS_FILE):
        try:
            with open(CAMERAS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            raw = data.get("cameras", []) if isinstance(data, dict) else data
            cameras = []
            for c in raw:
                base = _default_camera()
                for k in base:
                    if k in c:
                        base[k] = c[k]
                cameras.append(base)
            # Guarantee exactly one active camera when any exist
            if cameras and not any(c.get("active") for c in cameras):
                cameras[0]["active"] = True
            return cameras
        except Exception as e:
            print(f"[camera_manager] Could not read {CAMERAS_FILE}: {e}")
            return []
    # No file yet -> migrate the old single-index setup
    return _migrate_from_legacy()


def _migrate_from_legacy():
    """Seed cameras.json from the old camera_config.txt single index."""
    index = 0
    if os.path.exists(LEGACY_INDEX_FILE):
        try:
            with open(LEGACY_INDEX_FILE, "r") as f:
                index = int((f.read() or "0").strip())
        except Exception:
            index = 0
    cam = _default_camera()
    cam.update({
        "id": _new_id(),
        "name": "Default Webcam",
        "type": TYPE_USB,
        "device_index": index,
        "active": True,
    })
    cameras = [cam]
    save_cameras(cameras)
    return cameras


def save_cameras(cameras):
    """Persist the camera list to disk. Returns True on success."""
    try:
        with open(CAMERAS_FILE, "w", encoding="utf-8") as f:
            json.dump({"cameras": cameras}, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"[camera_manager] Could not write {CAMERAS_FILE}: {e}")
        return False


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------
def add_camera(cam):
    """Add a new camera. The very first camera is made active automatically."""
    cameras = load_cameras()
    if not cam.get("id"):
        cam["id"] = _new_id()
    # Fill any missing keys so the record is complete
    base = _default_camera()
    for k in base:
        cam.setdefault(k, base[k])

    if not cameras:
        cam["active"] = True
    if cam.get("active"):
        for c in cameras:
            c["active"] = False
    cameras.append(cam)
    save_cameras(cameras)
    return cam


def update_camera(cam_id, fields):
    """Update an existing camera by id with the given fields dict."""
    cameras = load_cameras()
    for c in cameras:
        if c["id"] == cam_id:
            c.update(fields)
            break
    if fields.get("active"):
        for c in cameras:
            c["active"] = (c["id"] == cam_id)
    save_cameras(cameras)
    return cameras


def delete_camera(cam_id):
    """Delete a camera. If it was active, the first remaining one takes over."""
    cameras = load_cameras()
    was_active = any(c["id"] == cam_id and c.get("active") for c in cameras)
    cameras = [c for c in cameras if c["id"] != cam_id]
    if was_active and cameras:
        cameras[0]["active"] = True
    save_cameras(cameras)
    return cameras


def set_active(cam_id):
    """Mark exactly one camera active."""
    cameras = load_cameras()
    for c in cameras:
        c["active"] = (c["id"] == cam_id)
    save_cameras(cameras)
    return cameras


def get_active_camera():
    """Return the active camera record, or None when none are configured."""
    cameras = load_cameras()
    for c in cameras:
        if c.get("active"):
            return c
    return cameras[0] if cameras else None


# ---------------------------------------------------------------------------
# Source resolution
# ---------------------------------------------------------------------------
def resolve_source(cam):
    """Translate a camera record into something cv2.VideoCapture() accepts.

    Returns an int for USB webcams, or a URL / path string otherwise.
    """
    if not cam:
        return 0

    ctype = cam.get("type", TYPE_USB)

    if ctype == TYPE_USB:
        try:
            return int(cam.get("device_index", 0))
        except (TypeError, ValueError):
            return 0

    if ctype == TYPE_FILE:
        return cam.get("path", "") or 0

    # URL-based types (rtsp / http / phone)
    url = (cam.get("url") or "").strip()
    if url:
        return url

    ip = (cam.get("ip") or "").strip()
    port = str(cam.get("port") or "").strip()
    user = (cam.get("username") or "").strip()
    pwd = (cam.get("password") or "").strip()
    path = (cam.get("path") or "").strip()
    # Phone IP-webcam apps (IP Webcam / DroidCam) serve the stream at /video by
    # default; fall back to it so a phone camera works with just an IP + port.
    if not path and ctype == TYPE_PHONE:
        path = "/video"
    if path and not path.startswith("/"):
        path = "/" + path

    scheme = "rtsp" if ctype == TYPE_RTSP else "http"
    auth = ""
    if user:
        auth = f"{user}:{pwd}@" if pwd else f"{user}@"
    host = f"{ip}:{port}" if port else ip
    return f"{scheme}://{auth}{host}{path}"


def get_active_source():
    """Resolved source (int or URL) of the active camera, with safe fallback."""
    cam = get_active_camera()
    if cam is not None:
        return resolve_source(cam)
    # Fall back to the legacy single-index file, then to 0
    if os.path.exists(LEGACY_INDEX_FILE):
        try:
            with open(LEGACY_INDEX_FILE, "r") as f:
                return int((f.read() or "0").strip())
        except Exception:
            pass
    return 0


# ---------------------------------------------------------------------------
# Opening + testing
# ---------------------------------------------------------------------------
def _is_index(source):
    """True if the source should be opened as a numeric device index."""
    if isinstance(source, bool):
        return False
    if isinstance(source, int):
        return True
    if isinstance(source, str) and source.strip().isdigit():
        return True
    return False


def open_capture(source=None):
    """Open and return a configured cv2.VideoCapture for the given (or active)
    source. Live network streams use the FFMPEG backend with a small buffer to
    keep latency low. The caller is responsible for checking isOpened() and for
    releasing the capture, exactly like a normal cv2.VideoCapture object.
    """
    if cv2 is None:
        raise RuntimeError("OpenCV (cv2) is not available")

    if source is None:
        source = get_active_source()

    if _is_index(source):
        return cv2.VideoCapture(int(source))

    # Network stream or video file.
    # Cap the FFMPEG connection/read timeout so an unreachable camera fails in
    # a few seconds instead of hanging ~30s, and prefer TCP for RTSP (more
    # reliable than UDP on most networks). This only affects URL/file captures.
    os.environ.setdefault(
        "OPENCV_FFMPEG_CAPTURE_OPTIONS",
        "rtsp_transport;tcp|timeout;5000000",
    )
    try:
        cap = cv2.VideoCapture(str(source), cv2.CAP_FFMPEG)
    except Exception:
        cap = cv2.VideoCapture(str(source))

    # Keep only the freshest frame for live streams (low latency)
    try:
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    except Exception:
        pass
    return cap


def test_source(source, timeout_frames=30):
    """Try to open a source and grab one frame.

    Returns a (ok: bool, message: str) tuple.
    """
    if cv2 is None:
        return False, "OpenCV (cv2) is not available."

    cap = None
    try:
        cap = open_capture(source)
        if not cap or not cap.isOpened():
            return False, "Could not open the camera source."
        got_frame = False
        for _ in range(max(1, timeout_frames)):
            ret, frame = cap.read()
            if ret and frame is not None:
                got_frame = True
                break
        if got_frame:
            return True, "Camera connected successfully."
        return False, "Opened the source but received no video frames."
    except Exception as e:
        return False, f"Error: {e}"
    finally:
        if cap is not None:
            try:
                cap.release()
            except Exception:
                pass


def test_camera(cam):
    """Convenience wrapper: test a camera record."""
    return test_source(resolve_source(cam))
