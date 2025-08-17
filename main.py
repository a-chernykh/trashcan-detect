#!/usr/bin/env python3
"""
Trashcan Detection System
Main application that captures frames from RTSP stream, detects trashcans,
and publishes results to Home Assistant via MQTT.
"""

import time
import logging
import argparse
import os
import cv2
from datetime import datetime
from pathlib import Path

from rtsp_capture import RTSPCapture
from simple_detection import SimpleTrashcanDetector
from mqtt_client import MQTTClient
from config import (
    RTSP_URL, 
    SCREENSHOT_INTERVAL, 
    MQTT_TOPIC,
    SCREENSHOT_QUALITY,
    SCREENSHOT_DIR,
    SAVE_ORIGINAL_FRAME,
    SAVE_ANNOTATED_FRAME,
    USE_BLOB_DETECTION
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trashcan_detection.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class TrashcanDetectionSystem:
    def __init__(self, save_screenshots=False, screenshot_dir="screenshots", debug_mode=False):
        self.save_screenshots = True  # Always save screenshots with bounding boxes
        self.screenshot_dir = screenshot_dir
        self.debug_mode = debug_mode
        self.running = False
        
        # Create screenshot directory if needed
        Path(self.screenshot_dir).mkdir(exist_ok=True)
        
        # Initialize components
        self.rtsp_capture = None
        self.detector = None
        self.mqtt_client = None
        
    def initialize_components(self):
        """Initialize all system components"""
        try:
            logger.info("Initializing system components...")
            
            # Initialize RTSP capture
            self.rtsp_capture = RTSPCapture(RTSP_URL)
            if not self.rtsp_capture.connect():
                raise Exception("Failed to connect to RTSP stream")
            
            # Initialize simple object detector
            self.detector = SimpleTrashcanDetector()
            
            # Initialize MQTT client
            self.mqtt_client = MQTTClient()
            if not self.mqtt_client.connect():
                raise Exception("Failed to connect to MQTT broker")
            
            # Wait for MQTT connection
            if not self.mqtt_client.wait_for_connection():
                raise Exception("MQTT connection timeout")
            
            # Publish Home Assistant discovery messages
            logger.info("Setting up Home Assistant discovery...")
            self.mqtt_client.check_discovery_topics()
            
            if self.mqtt_client.publish_home_assistant_discovery():
                logger.info("Home Assistant discovery messages published successfully")
            else:
                logger.warning("Failed to publish Home Assistant discovery messages")
            
            logger.info("All components initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize components: {e}")
            return False
    
    def cleanup(self):
        """Clean up system resources"""
        logger.info("Cleaning up system resources...")
        
        # Don't publish offline status - keep sensors available
        # The sensors will remain available even when the system is not running
        logger.info("Keeping sensors available in Home Assistant")
        
        if self.rtsp_capture:
            self.rtsp_capture.disconnect()
        
        if self.mqtt_client:
            self.mqtt_client.disconnect()
        
        logger.info("Cleanup completed")
    
    def process_frame(self):
        """Process a single frame: capture, detect, and publish results"""
        try:
            # Capture the latest frame from RTSP stream each time
            # This ensures we're always processing the current moment, not skipping ahead
            frame = self.rtsp_capture.capture_latest_frame()
            
            if frame is None:
                logger.warning("Failed to capture frame from RTSP stream")
                return False
            
            # Get frame information and check if frame is actually changing
            frame_info = self.rtsp_capture.get_frame_info(frame)
            logger.info(f"Processing frame: {frame_info['width']}x{frame_info['height']} at {frame_info['timestamp']} (hash: {frame_info['frame_hash']})")
            
            # Store current frame hash for next comparison
            self.last_frame_hash = frame_info['frame_hash']
            
            # Save original frame if configured
            if SAVE_ORIGINAL_FRAME:
                timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")[:-3]  # More readable format with milliseconds
                original_filename = f"{self.screenshot_dir}/{timestamp}_original.jpg"
                cv2.imwrite(original_filename, frame, [cv2.IMWRITE_JPEG_QUALITY, SCREENSHOT_QUALITY])
                logger.info(f"Original frame saved: {original_filename}")
            
            # Detect trashcans with debug mode using the simplified pixel ratio method
            detections = self.detector.detect_trashcans_simple(frame, debug_mode=self.debug_mode)
            
            # Get detection summary
            detection_summary = self.detector.get_detection_summary(detections)
            
            # Save annotated screenshot if configured
            if SAVE_ANNOTATED_FRAME:
                # Draw detections on frame
                annotated_frame = self.detector.draw_detections(frame, detections)
                
                # Save annotated screenshot
                timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")[:-3]  # More readable format with milliseconds
                annotated_filename = f"{self.screenshot_dir}/{timestamp}_annotated.jpg"
                cv2.imwrite(annotated_filename, annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, SCREENSHOT_QUALITY])
                logger.info(f"Annotated screenshot saved: {annotated_filename}")
            
            # Publish results to MQTT
            if self.mqtt_client.publish_detection_result(detection_summary):
                logger.info(f"Detection results published: {detection_summary['status']}")
            else:
                logger.error("Failed to publish detection results")
                return False
            
            # Log detection details
            if detections:
                logger.info(f"Detected {len(detections)} potential trashcan(s) in ROI")
                for det in detections:
                    logger.info(f"  - {det['class_name']} (confidence: {det['confidence']:.2f}, white_ratio: {det.get('white_ratio', 0):.3f})")
            else:
                logger.info("No potential trashcans detected in ROI")
            
            return True
            
        except Exception as e:
            logger.error(f"Error processing frame: {e}")
            return False
    
    def run_continuous(self):
        """Run the detection system continuously"""
        if not self.initialize_components():
            logger.error("Failed to initialize components. Exiting.")
            return
        
        self.running = True
        logger.info("Starting continuous trashcan detection...")
        
        try:
            cycle_count = 0
            last_availability_check = time.time()
            
            while self.running:
                cycle_count += 1
                start_time = time.time()
                
                logger.info(f"=== Starting detection cycle #{cycle_count} ===")
                
                # Process current frame (captures fresh frame each time)
                success = self.process_frame()
                
                if not success:
                    logger.warning("Frame processing failed, continuing...")
                
                # Publish availability status every 5 minutes
                current_time = time.time()
                if current_time - last_availability_check > 300:  # 5 minutes
                    if self.mqtt_client and self.mqtt_client.is_connected:
                        self.mqtt_client.publish_availability("online")
                        last_availability_check = current_time
                        logger.debug("Published availability status to Home Assistant")
                
                # Calculate sleep time to maintain interval
                processing_time = time.time() - start_time
                sleep_time = max(0, SCREENSHOT_INTERVAL - processing_time)
                
                if sleep_time > 0:
                    logger.info(f"Cycle #{cycle_count} completed in {processing_time:.1f}s. Waiting {sleep_time:.1f}s until next capture...")
                    time.sleep(sleep_time)
                else:
                    logger.info(f"Cycle #{cycle_count} completed in {processing_time:.1f}s. Starting next cycle immediately...")
                
        except KeyboardInterrupt:
            logger.info("Received interrupt signal, stopping...")
        except Exception as e:
            logger.error(f"Unexpected error in main loop: {e}")
        finally:
            self.running = False
            self.cleanup()
    
    def run_single(self):
        """Run a single detection cycle"""
        if not self.initialize_components():
            logger.error("Failed to initialize components. Exiting.")
            return
        
        try:
            logger.info("Running single detection cycle...")
            success = self.process_frame()
            
            if success:
                logger.info("Single detection cycle completed successfully")
            else:
                logger.error("Single detection cycle failed")
                
        except Exception as e:
            logger.error(f"Error in single detection cycle: {e}")
        finally:
            self.cleanup()

def main():
    parser = argparse.ArgumentParser(description="Trashcan Detection System")
    parser.add_argument(
        "--single", 
        action="store_true", 
        help="Run a single detection cycle instead of continuous mode"
    )
    parser.add_argument(
        "--screenshot-dir", 
        default=SCREENSHOT_DIR, 
        help=f"Directory to save screenshots (default: {SCREENSHOT_DIR})"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug mode with additional logging and visualization"
    )
    parser.add_argument(
        "--force-discovery",
        action="store_true",
        help="Force re-publish of Home Assistant discovery messages"
    )
    parser.add_argument(
        "--test-sensors",
        action="store_true",
        help="Test sensors by publishing sample data"
    )
    parser.add_argument(
        "--force-available",
        action="store_true",
        help="Force sensors to show as available in Home Assistant"
    )
    
    args = parser.parse_args()
    
    # Set debug logging level
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.info("Debug mode enabled")
    
    # Create and run the detection system
    system = TrashcanDetectionSystem(
        save_screenshots=True,  # Always save screenshots
        screenshot_dir=args.screenshot_dir,
        debug_mode=args.debug
    )
    
    try:
        if args.force_discovery:
            # Just initialize MQTT and force discovery
            system = TrashcanDetectionSystem(
                save_screenshots=False,
                screenshot_dir=args.screenshot_dir,
                debug_mode=args.debug
            )
            if system.initialize_components():
                logger.info("Forcing Home Assistant discovery...")
                system.mqtt_client.force_discovery()
                system.cleanup()
            else:
                logger.error("Failed to initialize components for discovery")
        elif args.test_sensors:
            # Just initialize MQTT and test sensors
            system = TrashcanDetectionSystem(
                save_screenshots=False,
                screenshot_dir=args.screenshot_dir,
                debug_mode=args.debug
            )
            if system.initialize_components():
                logger.info("Testing sensors with sample data...")
                system.mqtt_client.test_sensors()
                system.cleanup()
            else:
                logger.error("Failed to initialize components for sensor testing")
        elif args.force_available:
            # Just initialize MQTT and force sensors available
            system = TrashcanDetectionSystem(
                save_screenshots=False,
                screenshot_dir=args.screenshot_dir,
                debug_mode=args.debug
            )
            if system.initialize_components():
                logger.info("Forcing sensors to be available...")
                system.mqtt_client.force_sensors_available()
                system.cleanup()
            else:
                logger.error("Failed to initialize components for forcing sensors available")
        elif args.single:
            system.run_single()
        else:
            system.run_continuous()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        system.cleanup()

if __name__ == "__main__":
    main()
