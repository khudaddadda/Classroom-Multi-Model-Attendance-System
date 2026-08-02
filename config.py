# Database Configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'zakria.123',  # Change this to your MySQL password
    'database': 'kuzk_face_palm',
    'port': 3306
}

# Application Settings
APP_TITLE = "attandance system"
APP_VERSION = "1.0.0"

# Responsive Window Settings
MIN_WINDOW_WIDTH = 900
MIN_WINDOW_HEIGHT = 600
DEFAULT_WINDOW_WIDTH = 1200
DEFAULT_WINDOW_HEIGHT = 680

# Theme Colors (Modern & Professional)
COLORS = {
    'primary': '#2563eb',      # Blue
    'secondary': '#7c3aed',    # Purple
    'success': '#10b981',      # Green
    'danger': '#ef4444',       # Red
    'warning': '#f59e0b',      # Orange
    'info': '#06b6d4',         # Teal
    'dark': '#1e293b',         # Dark Blue
    'light': '#f8fafc',        # Light Gray
    'bg_dark': '#0f172a',      # Dark Background
    'bg_light': '#ffffff'      # Light Background
}

# Paths for file storage
IMAGES_PATH = "images/"
ENCODINGS_PATH = "encodings/"
REPORTS_PATH = "attendance_reports/"

# Face Recognition Settings - High Accuracy (>90%)
FACE_DETECTION_CONFIDENCE = 0.6
FACE_MATCH_THRESHOLD = 0.45
DEEPFACE_MODEL = 'VGG-Face'  # High accuracy model
DEEPFACE_DETECTOR = 'mtcnn'  # Best face detector (used for enrollment / capture)

# Detector used during LIVE attendance marking (camera or video).
# IMPORTANT: this MUST match the detector used at enrollment (DEEPFACE_DETECTOR).
# Face embeddings depend on how the face is cropped and aligned, so recognising
# with a different detector than students were enrolled with makes matches fail
# ("No matching face found") even for the right person. mtcnn aligns faces;
# faster detectors like 'opencv' do not, so they cannot be mixed with mtcnn
# enrollments. If you want a faster detector, change DEEPFACE_DETECTOR too and
# RE-ENROLL all students so their stored embeddings use the same detector.
RECOGNITION_DETECTOR = DEEPFACE_DETECTOR

# Faces are detected on a down-scaled copy of each frame to save time. Detection
# cost grows with the number of pixels, so shrinking the frame to this width
# (keeping aspect ratio) speeds things up. mtcnn still aligns the face, so this
# does not hurt matching. The saved attendance photo still uses the full frame.
# If recognition ever misses faces in high-resolution video, raise this value.
RECOGNITION_MAX_WIDTH = 800

# Recognition Settings for accuracy
RECOGNITION_BUFFER_SIZE = 10  # Number of recent checks to remember
MIN_CONFIRMATIONS = 3         # Matches needed (within the buffer) before marking
NUM_FACE_SAMPLES = 3          # Number of face samples per student
CHECK_INTERVAL = 25           # Check face every N frames

# The super admin can tune the two values above from the System Settings page.
# They are stored in RECOGNITION_SETTINGS_PATH so the choice survives an app
# restart. The defaults above are used when no saved file exists.
RECOGNITION_SETTINGS_PATH = "recognition_settings.json"


def load_recognition_settings():
    """Load saved recognition tuning values and apply them to this module.

    Returns the values currently in effect. A missing or invalid file simply
    falls back to the defaults defined above.
    """
    global RECOGNITION_BUFFER_SIZE, MIN_CONFIRMATIONS
    import json
    import os
    try:
        if os.path.exists(RECOGNITION_SETTINGS_PATH):
            with open(RECOGNITION_SETTINGS_PATH, "r") as f:
                data = json.load(f)
            buffer_size = int(data.get("buffer_size", RECOGNITION_BUFFER_SIZE))
            min_conf = int(data.get("min_confirmations", MIN_CONFIRMATIONS))
            # Safety clamp in case the file was edited by hand.
            buffer_size = max(1, buffer_size)
            min_conf = max(1, min(min_conf, buffer_size))
            RECOGNITION_BUFFER_SIZE = buffer_size
            MIN_CONFIRMATIONS = min_conf
    except Exception as e:
        print(f"[config] Could not load recognition settings: {e}")
    return {
        "buffer_size": RECOGNITION_BUFFER_SIZE,
        "min_confirmations": MIN_CONFIRMATIONS,
    }


def save_recognition_settings(min_confirmations, buffer_size):
    """Validate, save and immediately apply recognition tuning values.

    Raises ValueError when the values are not whole numbers, are below 1, or
    when min_confirmations is greater than buffer_size (which would make
    marking impossible).
    """
    global RECOGNITION_BUFFER_SIZE, MIN_CONFIRMATIONS
    import json
    try:
        min_confirmations = int(min_confirmations)
        buffer_size = int(buffer_size)
    except (TypeError, ValueError):
        raise ValueError("Values must be whole numbers")

    if buffer_size < 1 or min_confirmations < 1:
        raise ValueError("Values must be at least 1")
    if min_confirmations > buffer_size:
        raise ValueError("Min confirmations cannot be greater than buffer size")

    RECOGNITION_BUFFER_SIZE = buffer_size
    MIN_CONFIRMATIONS = min_confirmations

    with open(RECOGNITION_SETTINGS_PATH, "w") as f:
        json.dump(
            {"min_confirmations": min_confirmations, "buffer_size": buffer_size},
            f,
            indent=2,
        )
    return True


# Apply any saved overrides as soon as this module is imported.
load_recognition_settings()

# Database Table Names
TABLE_USERS = 'users'
TABLE_STUDENTS = 'students'
TABLE_ATTENDANCE = 'attendance'
TABLE_FACE_EMBEDDINGS = 'student_face_embeddings'

# UI Settings
FONT_FAMILY = 'Roboto'
FONT_SIZE_NORMAL = 13
FONT_SIZE_HEADING = 20
FONT_SIZE_TITLE = 24
BUTTON_HEIGHT = 40
ENTRY_HEIGHT = 35
# Language Settings
DEFAULT_LANGUAGE = "en"  # en, ps, fa
LANGUAGE_CONFIG_PATH = "language_config.json"
# ---------------------------------------------------------------------------
# Camera configuration
#
# Cameras of ALL types (USB webcams, RTSP / HTTP IP cameras, phone cameras and
# video files) are managed in camera_manager.py and stored in cameras.json.
# CAMERA_INDEX holds the *resolved source* of the currently-active camera and
# may be either an int (USB device index) OR a URL string (IP camera). Because
# cv2.VideoCapture() accepts both, every existing call site keeps working with
# no change. Use open_camera() for the most robust opening of any source.
# ---------------------------------------------------------------------------
try:
    import camera_manager
    CAMERA_INDEX = camera_manager.get_active_source()
except Exception as _cam_err:
    print(f"[config] camera_manager unavailable, using legacy index: {_cam_err}")
    camera_manager = None
    try:
        with open("camera_config.txt", "r") as f:
            CAMERA_INDEX = int(f.read().strip())
    except Exception:
        CAMERA_INDEX = 1


def get_camera_source():
    """Return the live resolved source (int or URL) of the active camera and
    refresh the module-level CAMERA_INDEX so direct readers stay current."""
    global CAMERA_INDEX
    if camera_manager is not None:
        CAMERA_INDEX = camera_manager.get_active_source()
    return CAMERA_INDEX


def open_camera(source=None):
    """Open and return a configured cv2.VideoCapture for the given source, or
    for the active camera when source is None. Network streams automatically
    get the FFMPEG backend and low-latency buffering. This is a drop-in
    replacement for cv2.VideoCapture(config.CAMERA_INDEX)."""
    if camera_manager is not None:
        return camera_manager.open_capture(source)
    # Legacy fallback: behave exactly like the old code path
    import cv2
    return cv2.VideoCapture(CAMERA_INDEX if source is None else source)