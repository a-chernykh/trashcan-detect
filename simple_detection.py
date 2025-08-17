import cv2
import numpy as np
import logging
from config import (
    CONFIDENCE_THRESHOLD, 
    TRASHCAN_CLASS_NAMES, 
    ROI_LEFT, 
    ROI_RIGHT, 
    ROI_TOP, 
    ROI_BOTTOM,
    MIN_AREA_PERCENTAGE,
    MAX_AREA_PERCENTAGE,
    OPTIMAL_AREA_MIN,
    OPTIMAL_AREA_MAX,
    MIN_ASPECT_RATIO,
    MAX_ASPECT_RATIO,
    DARK_THRESHOLD,
    MIN_NOISE_AREA,
    WHITE_RATIO_THRESHOLD,
)
from datetime import datetime
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleTrashcanDetector:
    def __init__(self):
        """Initialize the simple detector using OpenCV's built-in methods"""
        self.cascade_classifier = None
        self.load_cascade()
        
    def load_cascade(self):
        """Load OpenCV cascade classifier for object detection"""
        try:
            # Try to load a pre-trained cascade classifier
            # We'll use a generic object detection approach
            logger.info("Using OpenCV-based object detection")
        except Exception as e:
            logger.warning(f"Could not load cascade classifier: {e}")
    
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
    
    def detect_trashcans_simple(self, frame, debug_mode=False, debug_dir="screenshots"):
        """Simplified detection method: focus on white regions in dark closed image"""
        detections = []
        frame_height, frame_width = frame.shape[:2]
        
        # Create debug directory if needed
        if debug_mode:
            Path(debug_dir).mkdir(exist_ok=True)
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")[:-3]  # More readable format with milliseconds
        
        try:
            # SIMPLIFIED APPROACH: 
            # 1. Find dark regions (trashcans are black in shade)
            # 2. Use morphological closing to connect nearby dark regions
            # 3. Look for large white regions in the closed image (these are trashcans)
            # 4. Since driveway is black, any large white region is likely a trashcan
            
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            if debug_mode:
                gray_filename = f"{debug_dir}/{timestamp}_01_gray.jpg"
                cv2.imwrite(gray_filename, gray)
                logger.debug(f"Saved grayscale image: {gray_filename}")
            
            # Find dark regions (trashcans are black and in shade, so they appear dark)
            # Use a lower threshold to catch more of the dark trashcan
            _, dark_mask = cv2.threshold(gray, DARK_THRESHOLD, 255, cv2.THRESH_BINARY)
            # Invert to get dark regions as white (easier to work with)
            dark_mask = cv2.bitwise_not(dark_mask)
            
            if debug_mode:
                dark_filename = f"{debug_dir}/{timestamp}_02_dark_mask.jpg"
                cv2.imwrite(dark_filename, dark_mask)
                logger.debug(f"Saved dark mask image: {dark_filename}")
            
            # Clean up the dark mask with larger morphology kernels for large objects
            # Use larger kernel to connect large dark regions and remove small noise
            kernel_close = np.ones((15, 15), np.uint8)  # Large kernel for large objects
            kernel_open = np.ones((7, 7), np.uint8)     # Medium kernel to remove small noise
            
            # First close to connect nearby dark regions
            dark_closed = cv2.morphologyEx(dark_mask, cv2.MORPH_CLOSE, kernel_close)

            if debug_mode:
                cv2.imwrite(f"{debug_dir}/{timestamp}_03a_dark_closed.jpg", dark_closed)
                logger.debug(f"Saved dark mask processing images")
            
            # SIMPLIFIED DETECTION: Use pixel ratio in ROI instead of contours
            # Count black vs white pixels in the region of interest
            
            # Calculate ROI boundaries in pixels
            roi_left_px = int(ROI_LEFT * frame_width)
            roi_right_px = int(ROI_RIGHT * frame_width)
            roi_top_px = int(ROI_TOP * frame_height)
            roi_bottom_px = int(ROI_BOTTOM * frame_height)
            
            # Extract ROI from dark_closed image
            roi_image = dark_closed[roi_top_px:roi_bottom_px, roi_left_px:roi_right_px]
            
            if debug_mode:
                # Save ROI image for debugging
                roi_filename = f"{debug_dir}/{timestamp}_04_roi_extract.jpg"
                cv2.imwrite(roi_filename, roi_image)
                logger.debug(f"Saved ROI extract image: {roi_filename}")
            
            # Count black and white pixels in ROI
            total_roi_pixels = roi_image.size
            white_pixels = cv2.countNonZero(roi_image)  # Count non-zero (white) pixels
            black_pixels = total_roi_pixels - white_pixels
            
            # Calculate ratios
            white_ratio = white_pixels / total_roi_pixels
            black_ratio = black_pixels / total_roi_pixels
            
            if debug_mode:
                logger.debug(f"ROI pixel counts: White={white_pixels}, Black={black_pixels}")
                logger.debug(f"ROI ratios: White={white_ratio:.3f}, Black={black_ratio:.3f}")
            
            
            if white_ratio > WHITE_RATIO_THRESHOLD:
                # Trashcans detected based on pixel ratio
                confidence = min(0.95, white_ratio * 2)  # Scale confidence with white ratio
                
                # Create a simple bounding box for the entire ROI
                bbox = (roi_left_px, roi_top_px, roi_right_px, roi_bottom_px)
                
                detection = {
                    'bbox': bbox,
                    'confidence': confidence,
                    'class_name': 'trashcans_present',
                    'class_id': 0,
                    'area': white_pixels,
                    'area_percentage': white_ratio * 100,
                    'white_ratio': white_ratio,
                    'black_ratio': black_ratio
                }
                detections.append(detection)
                
                logger.info(f"Trashcans detected by pixel ratio: white_ratio={white_ratio:.3f}, confidence={confidence:.2f}")
            else:
                logger.info(f"No trashcans detected: white_ratio={white_ratio:.3f} (below threshold {WHITE_RATIO_THRESHOLD})")
            
            # Create visualization showing ROI and pixel counts
            if debug_mode:
                # Draw ROI rectangle on original frame
                roi_viz = frame.copy()
                cv2.rectangle(roi_viz, (roi_left_px, roi_top_px), (roi_right_px, roi_bottom_px), (0, 255, 0), 2)
                
                # Add pixel count information
                info_text = f"White: {white_pixels} ({white_ratio:.1%}) | Black: {black_pixels} ({black_ratio:.1%})"
                cv2.putText(roi_viz, info_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                # Add detection result
                if detections:
                    result_text = f"TRASHCANS DETECTED - Confidence: {confidence:.2f}"
                    cv2.putText(roi_viz, result_text, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                else:
                    result_text = "NO TRASHCANS DETECTED"
                    cv2.putText(roi_viz, result_text, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                
                # Save ROI visualization
                roi_viz_filename = f"{debug_dir}/{timestamp}_05_roi_visualization.jpg"
                cv2.imwrite(roi_viz_filename, roi_viz)
                logger.debug(f"Saved ROI visualization: {roi_viz_filename}")
                
                # Save debug summary
                debug_summary = f"{debug_dir}/{timestamp}_06_debug_summary.txt"
                with open(debug_summary, 'w') as f:
                    f.write(f"Pixel Ratio Detection Summary\n")
                    f.write(f"Frame: {frame_width}x{frame_height}\n")
                    f.write(f"ROI: {ROI_LEFT*100:.1f}%-{ROI_RIGHT*100:.1f}% width, {ROI_TOP*100:.1f}%-{ROI_BOTTOM*100:.1f}% height\n")
                    f.write(f"ROI pixel counts: White={white_pixels}, Black={black_pixels}\n")
                    f.write(f"ROI ratios: White={white_ratio:.3f}, Black={black_ratio:.3f}\n")
                    f.write(f"Detection threshold: White ratio > {WHITE_RATIO_THRESHOLD}\n")
                    f.write(f"Detection parameters:\n")
                    f.write(f"  DARK_THRESHOLD: {DARK_THRESHOLD}\n")
                    f.write(f"  WHITE_RATIO_THRESHOLD: {WHITE_RATIO_THRESHOLD}\n")
                    f.write(f"Final detections: {len(detections)}\n")
                    for i, det in enumerate(detections):
                        f.write(f"  Detection {i+1}: {det['class_name']} (confidence: {det['confidence']:.2f}, white_ratio: {det['white_ratio']:.3f})\n")
                
                logger.debug(f"Saved debug summary: {debug_summary}")
            
            return detections
            
        except Exception as e:
            logger.error(f"Error during simple detection: {e}")
            return []
    
    def detect_trashcans_blob(self, frame, debug_mode=False, debug_dir="screenshots"):
        """Alternative detection method using blob detection for objects without complete contours"""
        detections = []
        frame_height, frame_width = frame.shape[:2]
        
        if debug_mode:
            Path(debug_dir).mkdir(exist_ok=True)
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")[:-3]  # More readable format with milliseconds
        
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Method 1: Adaptive thresholding for varying lighting
            adaptive_thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
            
            # Method 2: Otsu's thresholding for bimodal histograms
            _, otsu_thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Method 3: Simple thresholding with low threshold for dark objects
            _, simple_thresh = cv2.threshold(gray, 80, 255, cv2.THRESH_BINARY)
            
            # Combine all thresholding methods
            combined_thresh = cv2.bitwise_or(adaptive_thresh, otsu_thresh)
            combined_thresh = cv2.bitwise_or(combined_thresh, simple_thresh)
            
            # Invert the image (we want dark objects on white background)
            combined_thresh = cv2.bitwise_not(combined_thresh)
            
            if debug_mode:
                cv2.imwrite(f"{debug_dir}/{timestamp}_blob_01_gray.jpg", gray)
                cv2.imwrite(f"{debug_dir}/{timestamp}_blob_02_adaptive_thresh.jpg", adaptive_thresh)
                cv2.imwrite(f"{debug_dir}/{timestamp}_blob_03_otsu_thresh.jpg", otsu_thresh)
                cv2.imwrite(f"{debug_dir}/{timestamp}_blob_04_simple_thresh.jpg", simple_thresh)
                cv2.imwrite(f"{debug_dir}/{timestamp}_blob_05_combined_thresh.jpg", combined_thresh)
            
            # Morphological operations to clean up the image and connect nearby blobs
            # Use larger kernel for large objects
            kernel_close = np.ones((7, 7), np.uint8)  # Larger kernel for closing gaps
            kernel_open = np.ones((3, 3), np.uint8)   # Smaller kernel for opening
            
            # Close gaps first, then open to remove noise
            cleaned = cv2.morphologyEx(combined_thresh, cv2.MORPH_CLOSE, kernel_close)
            cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel_open)
            
            # Additional dilation to ensure large objects are connected
            kernel_dilate = np.ones((5, 5), np.uint8)
            cleaned = cv2.dilate(cleaned, kernel_dilate, iterations=1)
            
            if debug_mode:
                cv2.imwrite(f"{debug_dir}/{timestamp}_blob_06_morphology.jpg", cleaned)
            
            # Find contours in the cleaned image
            contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Calculate frame area
            frame_area = frame_width * frame_height
            
            # Filter contours with more lenient thresholds for dark objects in shade
            for contour in contours:
                area = cv2.contourArea(contour)
                area_percentage = (area / frame_area) * 100
                
                # More lenient area thresholds for dark objects that might be partially visible
                if 0.1 <= area_percentage <= 0.99:  # 10% to 99% of frame
                    x, y, w, h = cv2.boundingRect(contour)
                    aspect_ratio = w / float(h)
                    
                    # More lenient aspect ratio for dark objects
                    if 0.2 <= aspect_ratio <= 4.0:
                        if self.is_in_roi((x, y, x + w, y + h), frame_width, frame_height):
                            # Calculate confidence based on area and shape consistency
                            if 0.6 <= area_percentage <= 0.95:
                                confidence = 0.9  # High confidence for large objects
                            elif 0.3 <= area_percentage <= 0.99:
                                confidence = 0.8  # Medium confidence for medium objects
                            else:
                                confidence = 0.7   # Lower confidence for others
                            
                            # Additional confidence boost for objects that look like trashcans
                            # Check if the object has reasonable dimensions
                            if w > 100 and h > 100:  # Minimum size in pixels
                                confidence += 0.05
                            
                            if confidence >= CONFIDENCE_THRESHOLD:
                                detection = {
                                    'bbox': (x, y, x + w, y + h),
                                    'confidence': confidence,
                                    'class_name': 'potential_trashcan_blob',
                                    'class_id': 1,
                                    'area': area,
                                    'area_percentage': area_percentage
                                }
                                detections.append(detection)
                                logger.info(f"Blob detection: potential trashcan (confidence: {confidence:.2f}, area: {area}, area%: {area_percentage:.1f}%, bbox: ({x},{y},{x+w},{y+h}))")
            
            if debug_mode:
                # Save blob detection visualization
                blob_viz = frame.copy()
                cv2.drawContours(blob_viz, contours, -1, (0, 255, 0), 2)
                
                # Draw final detections
                for det in detections:
                    x1, y1, x2, y2 = det['bbox']
                    cv2.rectangle(blob_viz, (x1, y1), (x2, y2), (0, 0, 255), 3)
                    cv2.putText(blob_viz, f"TRASHCAN: {det['area_percentage']:.1f}%", (x1, y1 - 10),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                
                cv2.imwrite(f"{debug_dir}/blob_07_final_detections_{timestamp}.jpg", blob_viz)
                
                # Save blob debug summary
                blob_summary = f"{debug_dir}/blob_08_debug_summary_{timestamp}.txt"
                with open(blob_summary, 'w') as f:
                    f.write(f"Blob Detection Summary\n")
                    f.write(f"Frame: {frame_width}x{frame_height}\n")
                    f.write(f"Total contours found: {len(contours)}\n")
                    f.write(f"Frame area: {frame_area}\n")
                    f.write(f"Final detections: {len(detections)}\n")
                    for i, det in enumerate(detections):
                        f.write(f"  Detection {i+1}: {det['class_name']} (confidence: {det['confidence']:.2f}, area: {det['area_percentage']:.1f}%)\n")
                
                logger.debug(f"Saved blob debug summary: {blob_summary}")
            
            return detections
            
        except Exception as e:
            logger.error(f"Error during blob detection: {e}")
            return []

    def detect_trashcans_dark_objects(self, frame, debug_mode=False, debug_dir="screenshots"):
        """Special detection method for very dark objects in shade"""
        detections = []
        frame_height, frame_width = frame.shape[:2]
        
        if debug_mode:
            Path(debug_dir).mkdir(exist_ok=True)
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")[:-3]  # More readable format with milliseconds
        
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            if debug_mode:
                cv2.imwrite(f"{debug_dir}/{timestamp}_dark_01_gray.jpg", gray)
            
            # Analyze histogram to find dark regions
            hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
            
            # Find the darkest 20% of pixels (likely our black trashcans)
            total_pixels = frame_width * frame_height
            dark_threshold = 0
            pixel_count = 0
            
            for i in range(256):
                pixel_count += hist[i]
                if pixel_count >= total_pixels * 0.2:  # 20% darkest pixels
                    dark_threshold = i
                    break
            
            # Create mask for dark regions
            dark_mask = cv2.inRange(gray, 0, dark_threshold)
            
            if debug_mode:
                cv2.imwrite(f"{debug_dir}/{timestamp}_dark_02_dark_mask.jpg", dark_mask)
            
            # Apply multiple thresholding methods for dark objects
            # Method 1: Very low threshold for black objects
            _, thresh_low = cv2.threshold(gray, dark_threshold + 10, 255, cv2.THRESH_BINARY)
            
            # Method 2: Adaptive threshold with very small window
            adaptive_thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 5, -5)
            
            # Method 3: Local thresholding for dark regions
            local_thresh = np.zeros_like(gray)
            for y in range(0, frame_height, 100):
                for x in range(0, frame_width, 100):
                    roi = gray[y:min(y+100, frame_height), x:min(x+100, frame_width)]
                    if roi.size > 0:
                        roi_mean = np.mean(roi)
                        roi_thresh = roi_mean * 0.8  # 80% of local mean
                        _, roi_binary = cv2.threshold(roi, roi_thresh, 255, cv2.THRESH_BINARY)
                        local_thresh[y:min(y+100, frame_height), x:min(x+100, frame_width)] = roi_binary
            
            # Combine all dark object detection methods
            combined_dark = cv2.bitwise_or(dark_mask, thresh_low)
            combined_dark = cv2.bitwise_or(combined_dark, adaptive_thresh)
            combined_dark = cv2.bitwise_or(combined_dark, local_thresh)
            
            if debug_mode:
                cv2.imwrite(f"{debug_dir}/{timestamp}_dark_03_thresh_low.jpg", thresh_low)
                cv2.imwrite(f"{debug_dir}/{timestamp}_dark_04_adaptive_thresh.jpg", adaptive_thresh)
                cv2.imwrite(f"{debug_dir}/{timestamp}_dark_05_local_thresh.jpg", local_thresh)
                cv2.imwrite(f"{debug_dir}/{timestamp}_dark_06_combined_dark.jpg", combined_dark)
            
            # Morphological operations to connect dark regions
            # Use very large kernel for large dark objects
            kernel_close = np.ones((15, 15), np.uint8)  # Very large kernel for large objects
            kernel_dilate = np.ones((7, 7), np.uint8)
            
            # Close large gaps in dark regions
            cleaned_dark = cv2.morphologyEx(combined_dark, cv2.MORPH_CLOSE, kernel_close)
            cleaned_dark = cv2.dilate(cleaned_dark, kernel_dilate, iterations=2)
            
            if debug_mode:
                cv2.imwrite(f"{debug_dir}/{timestamp}_dark_07_morphology.jpg", cleaned_dark)
            
            # Find contours in the cleaned dark regions
            contours, _ = cv2.findContours(cleaned_dark, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Calculate frame area
            frame_area = frame_width * frame_height
            
            # Filter contours for large dark objects
            for contour in contours:
                area = cv2.contourArea(contour)
                area_percentage = (area / frame_area) * 100
                
                # Focus on large dark objects (likely trashcans)
                if 0.3 <= area_percentage <= 0.99:  # 30% to 99% of frame
                    x, y, w, h = cv2.boundingRect(contour)
                    aspect_ratio = w / float(h)
                    
                    # Reasonable aspect ratio for trashcans
                    if 0.3 <= aspect_ratio <= 3.0:
                        if self.is_in_roi((x, y, x + w, y + h), frame_width, frame_height):
                            # High confidence for large dark objects
                            if 0.6 <= area_percentage <= 0.95:
                                confidence = 0.95  # Very high confidence for large dark objects
                            else:
                                confidence = 0.85
                            
                            # Additional confidence for objects that look like large dark blobs
                            if w > 200 and h > 200:  # Large minimum size
                                confidence += 0.05
                            
                            if confidence >= CONFIDENCE_THRESHOLD:
                                detection = {
                                    'bbox': (x, y, x + w, y + h),
                                    'confidence': confidence,
                                    'class_name': 'potential_trashcan_dark',
                                    'class_id': 2,
                                    'area': area,
                                    'area_percentage': area_percentage
                                }
                                detections.append(detection)
                                logger.info(f"Dark object detection: potential trashcan (confidence: {confidence:.2f}, area: {area}, area%: {area_percentage:.1f}%, bbox: ({x},{y},{x+w},{y+h}))")
            
            if debug_mode:
                # Save dark object detection visualization
                dark_viz = frame.copy()
                cv2.drawContours(dark_viz, contours, -1, (0, 255, 0), 2)
                
                # Draw final detections
                for det in detections:
                    x1, y1, x2, y2 = det['bbox']
                    cv2.rectangle(dark_viz, (x1, y1), (x2, y2), (0, 0, 255), 3)
                    cv2.putText(dark_viz, f"DARK TRASHCAN: {det['area_percentage']:.1f}%", (x1, y1 - 10),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                
                cv2.imwrite(f"{debug_dir}/dark_08_final_detections_{timestamp}.jpg", dark_viz)
                
                # Save dark object debug summary
                dark_summary = f"{debug_dir}/dark_09_debug_summary_{timestamp}.txt"
                with open(dark_summary, 'w') as f:
                    f.write(f"Dark Object Detection Summary\n")
                    f.write(f"Frame: {frame_width}x{frame_height}\n")
                    f.write(f"Dark threshold: {dark_threshold}\n")
                    f.write(f"Total contours found: {len(contours)}\n")
                    f.write(f"Frame area: {frame_area}\n")
                    f.write(f"Final detections: {len(detections)}\n")
                    for i, det in enumerate(detections):
                        f.write(f"  Detection {i+1}: {det['class_name']} (confidence: {det['confidence']:.2f}, area: {det['area_percentage']:.1f}%)\n")
                
                logger.debug(f"Saved dark object debug summary: {dark_summary}")
            
            return detections
            
        except Exception as e:
            logger.error(f"Error during dark object detection: {e}")
            return []

    def detect_trashcans(self, frame, debug_mode=False, use_blob_detection=False):
        """Main detection method - uses simple bright region detection"""
        return self.detect_trashcans_simple(frame, debug_mode)
    
    def draw_detections(self, frame, detections, debug_mode=False):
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
        
        # Add timestamp and detection info at the top
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(frame_copy, f"Timestamp: {timestamp}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        detection_count = len(detections)
        status_text = f"Detections: {detection_count}"
        status_color = (0, 255, 0) if detection_count == 0 else (0, 0, 255)
        cv2.putText(frame_copy, status_text, (10, 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, status_color, 2)
        
        # Add ROI info
        roi_info = f"ROI: {ROI_LEFT*100:.0f}%-{ROI_RIGHT*100:.0f}% width, {ROI_TOP*100:.0f}%-{ROI_BOTTOM*100:.0f}% height"
        cv2.putText(frame_copy, roi_info, (10, 90),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        
        # Draw detection bounding boxes
        for i, detection in enumerate(detections):
            x1, y1, x2, y2 = detection['bbox']
            confidence = detection['confidence']
            class_name = detection['class_name']
            area = detection.get('area', 0)
            
            # Draw bounding box with different colors based on confidence
            if confidence >= 0.8:
                color = (0, 255, 0)  # Green for high confidence
            elif confidence >= 0.6:
                color = (0, 255, 255)  # Yellow for medium confidence
            else:
                color = (0, 0, 255)  # Red for low confidence
            
            cv2.rectangle(frame_copy, (x1, y1), (x2, y2), color, 2)
            
            # Draw label with detection number
            label = f"#{i+1}: {class_name} ({confidence:.2f})"
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
            
            # Background rectangle for label
            cv2.rectangle(frame_copy, (x1, y1 - label_size[1] - 10), 
                         (x1 + label_size[0], y1), color, -1)
            
            # Label text
            cv2.putText(frame_copy, label, (x1, y1 - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Draw area information below the bounding box
            area_label = f"Area: {area} ({detection.get('area_percentage', 0):.1f}%)"
            area_label_size = cv2.getTextSize(area_label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]
            cv2.putText(frame_copy, area_label, (x1, y2 + 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
            
            # Draw center point of detection
            center_x = (x1 + x2) // 2
            center_y = (y1 + y2) // 2
            cv2.circle(frame_copy, (center_x, center_y), 3, color, -1)
        
        # Add frame information at the bottom
        frame_info = f"Frame: {frame_width}x{frame_height} | ROI: {ROI_LEFT*100:.0f}%-{ROI_RIGHT*100:.0f}% width, {ROI_TOP*100:.0f}%-{ROI_BOTTOM*100:.0f}% height"
        cv2.putText(frame_copy, frame_info, (10, frame_height - 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        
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
                    'bbox': det['bbox'],
                    'area': det.get('area', 0)
                }
                for det in detections
            ]
        }
