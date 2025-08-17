import cv2
import numpy as np
import time
from datetime import datetime
import logging
from config import RTSP_URL

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class RTSPCapture:
    def __init__(self, rtsp_url):
        self.rtsp_url = rtsp_url
        self.cap = None
        self.is_connected = False
        
    def connect(self):
        """Connect to RTSP stream"""
        try:
            self.cap = cv2.VideoCapture(self.rtsp_url)
            
            # Set buffer size to minimize latency
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            if not self.cap.isOpened():
                logger.error(f"Failed to open RTSP stream: {self.rtsp_url}")
                return False
                
            self.is_connected = True
            logger.info("Successfully connected to RTSP stream")
            return True
            
        except Exception as e:
            logger.error(f"Error connecting to RTSP stream: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from RTSP stream"""
        if self.cap:
            self.cap.release()
            self.is_connected = False
            logger.info("Disconnected from RTSP stream")
    
    def reconnect(self):
        """Force reconnection to RTSP stream to get fresh frames"""
        logger.info("Forcing RTSP reconnection to get fresh frames...")
        self.disconnect()
        time.sleep(1)  # Brief pause to ensure clean disconnect
        return self.connect()
    
    def capture_latest_frame(self):
        """Capture the absolute latest frame without any buffer clearing"""
        if not self.is_connected or not self.cap:
            logger.error("Not connected to RTSP stream")
            return None
            
        try:
            logger.debug("Capturing latest frame without buffer clearing...")
            
            # No buffer clearing - get the most current frame available
            ret, frame = self.cap.read()
            if not ret:
                logger.warning("Failed to read latest frame from RTSP stream")
                return None
            
            logger.debug(f"Captured latest frame: {frame.shape[1]}x{frame.shape[0]} at {datetime.now().isoformat()}")
            return frame
            
        except Exception as e:
            logger.error(f"Error capturing latest frame: {e}")
            return None
    
    def capture_screenshot(self, save_path=None):
        """Capture a screenshot and optionally save it"""
        frame = self.capture_frame()
        if frame is None:
            return None
            
        if save_path:
            try:
                timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")[:-3]  # More readable format with milliseconds
                filename = f"{save_path}/{timestamp}_screenshot.jpg"
                cv2.imwrite(filename, frame)
                logger.info(f"Screenshot saved: {filename}")
            except Exception as e:
                logger.error(f"Error saving screenshot: {e}")
        
        return frame
    
    def get_frame_info(self, frame):
        """Get frame dimensions and other information"""
        if frame is None:
            return None
            
        height, width = frame.shape[:2]
        channels = frame.shape[2] if len(frame.shape) > 2 else 1
        
        # Calculate a simple hash of the frame data to detect if it's changing
        frame_hash = hash(frame.tobytes()) % 1000000  # Simple hash for change detection
        
        return {
            'width': width,
            'height': height,
            'channels': channels,
            'timestamp': datetime.now().isoformat(),
            'frame_hash': frame_hash
        }
    
    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()

