# VTO Studio Configuration File
# Edit these settings to customize your Virtual Try-On system

# === CAMERA SETTINGS ===
CAMERA_INDEX = 0                    # Camera device index (0, 1, 2, etc.)
CAMERA_WIDTH = 1280                 # Camera resolution width
CAMERA_HEIGHT = 720                 # Camera resolution height
CAMERA_FPS = 30                     # Camera frame rate

# === 3D MODEL SETTINGS ===
MODEL_PATH = 'data/t_shirt.glb'    # Path to 3D garment model
USE_FALLBACK_MESH = True            # Create simple mesh if model not found

# === RENDERING SETTINGS ===
RENDER_WIDTH = 800                  # 3D render resolution (higher = better quality, slower)
RENDER_HEIGHT = 800
BACKGROUND_COLOR = [0.0, 1.0, 0.0]  # Green screen RGB (0-1)
SHOW_RENDER_WINDOW = False          # Show Open3D window (debug only)

# === DEFAULT GARMENT APPEARANCE ===
DEFAULT_COLOR = [0.2, 0.4, 0.7]     # RGB values (0-1) - Deep blue
DEFAULT_METALLIC = 0.1              # 0 = matte, 1 = metallic
DEFAULT_ROUGHNESS = 0.8             # 0 = smooth/shiny, 1 = rough/dull

# === DEFAULT LIGHTING ===
AMBIENT_LIGHT = 0.4                 # Base lighting (0-1)
DIFFUSE_LIGHT = 0.8                 # Surface lighting (0-1)
SPECULAR_LIGHT = 0.3                # Highlights (0-1)

# === POSITION & SCALE DEFAULTS ===
VERTICAL_OFFSET = 0                 # Pixels up/down
HORIZONTAL_OFFSET = 0               # Pixels left/right
SCALE_FACTOR = 1.4                  # Garment size multiplier
SCALE_MULTIPLIER = 2.8              # How scale relates to shoulder width

# === ROTATION SETTINGS ===
DEFAULT_YAW = 0                     # Manual rotation offset (degrees)
ROTATION_RANGE = 140                # Max auto-rotation angle (degrees)
SMOOTH_FACTOR = 0.2                 # 0.05 = responsive, 0.5 = very smooth

# === TRACKING PARAMETERS ===
MIN_SHOULDER_WIDTH = 30             # Minimum pixels for valid detection
SHOULDER_DETECTION_CONFIDENCE = 0.5 # YOLO confidence threshold

# === OVERLAY SETTINGS ===
GARMENT_VERTICAL_ANCHOR = 0.25      # Where to place relative to shoulders (0-1)
EDGE_BLUR_KERNEL = (5, 5)           # Gaussian blur for soft edges
JPEG_QUALITY = 90                   # Stream quality (1-100)

# === UI SETTINGS ===
MIRROR_MODE = True                  # Mirror video by default
SHOW_SKELETON = False               # Show pose keypoints by default
SHOW_BOUNDS = False                 # Show bounding boxes

# === WEB SERVER SETTINGS ===
HOST = '0.0.0.0'                    # Server host (0.0.0.0 = all interfaces)
PORT = 5000                         # Server port
DEBUG_MODE = False                  # Flask debug mode (use only for development)
THREADED = True                     # Handle multiple requests

# === PERFORMANCE SETTINGS ===
ENABLE_GPU = True                   # Use GPU acceleration if available
MAX_FPS = 30                        # Limit processing frame rate

# === PRESET COLORS ===
# Format: [R, G, B] where each value is 0-1
PRESET_COLORS = [
    [0.2, 0.4, 0.7],   # Deep Blue
    [0.9, 0.3, 0.3],   # Red
    [0.3, 0.7, 0.4],   # Green
    [0.8, 0.6, 1.0],   # Lavender
    [1.0, 0.7, 0.2],   # Orange
    [0.2, 0.2, 0.2],   # Dark Gray
    [0.9, 0.9, 0.9],   # Light Gray
    [1.0, 0.5, 0.7],   # Pink
    [0.4, 0.8, 0.8],   # Cyan
    [0.6, 0.4, 0.2],   # Brown
]

# === ADVANCED LIGHTING (Optional) ===
# Enable advanced lighting features
USE_ADVANCED_LIGHTING = False
LIGHT_DIRECTION = [0, -1, -1]       # Light source direction [x, y, z]
VIEW_DIRECTION = [0, 0, -1]         # Camera view direction [x, y, z]

# === EXPERIMENTAL FEATURES ===
ENABLE_SHADOWS = False              # Cast shadows (experimental)
ENABLE_REFLECTIONS = False          # Environment reflections (experimental)
ENABLE_TEXTURE_MAPPING = False      # UV texture mapping (experimental)

# === LOGGING ===
LOG_LEVEL = 'INFO'                  # DEBUG, INFO, WARNING, ERROR
LOG_FPS = False                     # Log FPS to console
LOG_TRACKING = False                # Log tracking data

# === NOTES ===
# - RGB values should be between 0 and 1
# - Angles are in degrees
# - Pixel values depend on camera resolution
# - Higher render resolution = better quality but slower performance
# - Smoothing factor: lower = more responsive, higher = smoother
