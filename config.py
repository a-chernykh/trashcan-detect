# Configuration file for Trashcan Detection Project

# Import credentials from separate file
try:
    from credentials import *
    # Construct RTSP URL from credentials
    RTSP_URL = f"rtsp://{RTSP_USERNAME}:{RTSP_PASSWORD}@{RTSP_HOST}:{RTSP_PORT}/{RTSP_PATH}"
except ImportError:
    # Fallback values if credentials.py is not available
    print("Warning: credentials.py not found. Using default values.")
    RTSP_URL = "rtsp://username:password@192.168.1.129:554/h264Preview_01_main"
    MQTT_BROKER = "192.168.1.161"
    MQTT_PORT = 1883
    MQTT_USERNAME = "username"
    MQTT_PASSWORD = "password"

# MQTT Configuration
MQTT_TOPIC = "home/driveway/trashcan"

# Object Detection Configuration
CONFIDENCE_THRESHOLD = 0.5
TRASHCAN_CLASS_NAMES = ["trash can", "garbage can", "waste bin", "bin"]

# Detection Thresholds
MIN_AREA_PERCENTAGE = 0.2    # Minimum object size as percentage of frame (10%)
MAX_AREA_PERCENTAGE = 0.98   # Maximum object size as percentage of frame (95%)
OPTIMAL_AREA_MIN = 0.8       # Optimal minimum area for high confidence (20%)
OPTIMAL_AREA_MAX = 0.95       # Optimal maximum area for high confidence (80%)
MIN_ASPECT_RATIO = 0.6       # Minimum aspect ratio for trashcans
MAX_ASPECT_RATIO = 2.0       # Maximum aspect ratio for trashcans

# Detection Method Configuration
USE_BLOB_DETECTION = False  # Set to True to use blob detection instead of contour detection
# Blob detection is better for objects without complete contours
# Contour detection is better for objects with clear edges

# Dark Region Detection Parameters
DARK_THRESHOLD = 60        # Threshold for dark region detection (0-255, lower = more sensitive)
MIN_NOISE_AREA = 1000      # Minimum contour area in pixels to filter out noise

# Frame Analysis Configuration
# Define the region of interest (bottom part of the frame)
# These values are percentages of frame width and height
ROI_LEFT = 0.15      # 20% from left edge
ROI_RIGHT = 0.8     # 80% from left edge (20% from right edge)
ROI_BOTTOM = 1.0    # 100% from top edge (bottom of frame)
ROI_TOP = 0.55       # 60% from top edge (bottom 40% of frame)

# Screenshot interval in seconds
SCREENSHOT_INTERVAL = 30

# Screenshot Configuration
SCREENSHOT_QUALITY = 95  # JPEG quality (1-100)
SCREENSHOT_DIR = "screenshots"
SAVE_ORIGINAL_FRAME = False  # Save original frame without annotations
SAVE_ANNOTATED_FRAME = True  # Save frame with bounding boxes and annotations

# Model configuration
MODEL_PATH = "yolov8n.pt"  # Default YOLOv8 nano model

# SIMPLE DETECTION LOGIC: If white ratio is above threshold, trashcans are present
# You can adjust this threshold based on your observations
WHITE_RATIO_THRESHOLD = 0.65  # 65% white pixels indicates trashcans