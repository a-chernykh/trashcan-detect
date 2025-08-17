import cv2
import numpy as np
from ultralytics import YOLO
import logging
from config import (
    CONFIDENCE_THRESHOLD, 
    TRASHCAN_CLASS_NAMES, 
    ROI_LEFT, 
    ROI_RIGHT, 
    ROI_TOP, 
    ROI_BOTTOM,
    MODEL_PATH
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TrashcanDetector:
    def __init__(self, model_path=MODEL_PATH):
        self.model_path = model_path
        self.model = None
        self.load_model()
        
    def load_model(self):
        """Load the YOLO model"""
        try:
            self.model = YOLO(self.model_path)
            logger.info(f"YOLO model loaded successfully from {self.model_path}")
        except Exception as e:
            logger.error(f"Error loading YOLO model: {e}")
            # Try to download the default model if loading fails
            try:
                logger.info("Attempting to download default YOLOv8 model...")
                self.model = YOLO('yolov8n.pt')
                logger.info("Default YOLOv8 model downloaded and loaded successfully")
            except Exception as download_error:
                logger.error(f"Failed to download default model: {download_error}")
                raise
    
    def is_in_roi(self, bbox, frame_width, frame_height):
        """Check if a bounding box is within the region of interest"""
        x1, y1, x2, y2 = bbox
        
        # Convert ROI percentages to pixel coordinates
        roi_left_px = int(ROI_LEFT * frame_width)
        roi_right_px = int(ROI_RIGHT * frame_width)
        roi_top_px = int(ROI_TOP * frame_height)
        roi_bottom_px = int(ROI_BOTTOM * frame_height)
        
        # Check if bounding box center is within ROI
        bbox_center_x = (x1 + x2) / 2
        bbox_center_y = (y1 + y2) / 2
        
        in_roi = (
            roi_left_px <= bbox_center_x <= roi_right_px and
            roi_top_px <= bbox_center_y <= roi_bottom_px
        )
        
        return in_roi
    
    def detect_trashcans(self, frame):
        """Detect trashcans in the frame"""
        if self.model is None:
            logger.error("Model not loaded")
            return []
        
        try:
            # Run YOLO detection
            results = self.model(frame, verbose=False)
            
            detections = []
            frame_height, frame_width = frame.shape[:2]
            
            for result in results:
                boxes = result.boxes
                if boxes is not None:
                    for box in boxes:
                        # Get bounding box coordinates
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        confidence = float(box.conf[0].cpu().numpy())
                        class_id = int(box.cls[0].cpu().numpy())
                        class_name = result.names[class_id]
                        
                        # Check if it's a trashcan and meets confidence threshold
                        if (class_name.lower() in [name.lower() for name in TRASHCAN_CLASS_NAMES] and 
                            confidence >= CONFIDENCE_THRESHOLD):
                            
                            # Check if it's in the region of interest
                            if self.is_in_roi((x1, y1, x2, y2), frame_width, frame_height):
                                detection = {
                                    'bbox': (int(x1), int(y1), int(x2), int(y2)),
                                    'confidence': confidence,
                                    'class_name': class_name,
                                    'class_id': class_id
                                }
                                detections.append(detection)
                                logger.info(f"Trashcan detected: {class_name} (confidence: {confidence:.2f})")
            
            return detections
            
        except Exception as e:
            logger.error(f"Error during object detection: {e}")
            return []
    
    def draw_detections(self, frame, detections):
        """Draw detection bounding boxes and ROI on the frame"""
        frame_copy = frame.copy()
        frame_height, frame_width = frame_copy.shape[:2]
        
        # Draw ROI rectangle
        roi_left_px = int(ROI_LEFT * frame_width)
        roi_right_px = int(ROI_RIGHT * frame_width)
        roi_top_px = int(ROI_TOP * frame_height)
        roi_bottom_px = int(ROI_BOTTOM * frame_height)
        
        cv2.rectangle(frame_copy, 
                     (roi_left_px, roi_top_px), 
                     (roi_right_px, roi_bottom_px), 
                     (0, 255, 0), 2)
        cv2.putText(frame_copy, "ROI", (roi_left_px, roi_top_px - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Draw detection bounding boxes
        for detection in detections:
            x1, y1, x2, y2 = detection['bbox']
            confidence = detection['confidence']
            class_name = detection['class_name']
            
            # Draw bounding box
            cv2.rectangle(frame_copy, (x1, y1), (x2, y2), (0, 0, 255), 2)
            
            # Draw label
            label = f"{class_name}: {confidence:.2f}"
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
            cv2.rectangle(frame_copy, (x1, y1 - label_size[1] - 10), 
                         (x1 + label_size[0], y1), (0, 0, 255), -1)
            cv2.putText(frame_copy, label, (x1, y1 - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        return frame_copy
    
    def get_detection_summary(self, detections):
        """Get a summary of detections for MQTT messaging"""
        if not detections:
            return {
                'trashcans_detected': 0,
                'in_roi': 0,
                'status': 'no_trashcans'
            }
        
        in_roi_count = len(detections)
        
        return {
            'trashcans_detected': in_roi_count,
            'in_roi': in_roi_count,
            'status': 'trashcans_present' if in_roi_count > 0 else 'no_trashcans',
            'detections': [
                {
                    'class_name': det['class_name'],
                    'confidence': round(det['confidence'], 3),
                    'bbox': det['bbox']
                }
                for det in detections
            ]
        }

