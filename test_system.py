#!/usr/bin/env python3
"""
Test script for Trashcan Detection System
Tests individual components and system integration
"""

import sys
import time
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_imports():
    """Test if all required modules can be imported"""
    logger.info("Testing module imports...")
    
    try:
        from rtsp_capture import RTSPCapture
        from simple_detection import SimpleTrashcanDetector
        from mqtt_client import MQTTClient
        from config import RTSP_URL, MQTT_BROKER
        logger.info("✓ All modules imported successfully")
        return True
    except ImportError as e:
        logger.error(f"✗ Import failed: {e}")
        return False

def test_config():
    """Test configuration values"""
    logger.info("Testing configuration...")
    
    try:
        from config import RTSP_URL, MQTT_BROKER, MQTT_USERNAME, MQTT_PASSWORD
        
        if not RTSP_URL:
            logger.error("✗ RTSP_URL is empty")
            return False
        
        if not MQTT_BROKER:
            logger.error("✗ MQTT_BROKER is empty")
            return False
        
        if not MQTT_USERNAME or not MQTT_PASSWORD:
            logger.error("✗ MQTT credentials are missing")
            return False
        
        logger.info(f"✓ RTSP URL: {RTSP_URL}")
        logger.info(f"✓ MQTT Broker: {MQTT_BROKER}")
        logger.info(f"✓ MQTT Username: {MQTT_USERNAME}")
        logger.info("✓ Configuration loaded successfully")
        return True
        
    except Exception as e:
        logger.error(f"✗ Configuration test failed: {e}")
        return False

def test_rtsp_connection():
    """Test RTSP connection (without full initialization)"""
    logger.info("Testing RTSP connection...")
    
    try:
        from rtsp_capture import RTSPCapture
        from config import RTSP_URL
        
        # Test connection creation (don't actually connect)
        capture = RTSPCapture(RTSP_URL)
        logger.info("✓ RTSP capture object created successfully")
        return True
        
    except Exception as e:
        logger.error(f"✗ RTSP test failed: {e}")
        return False

def test_object_detection():
    """Test object detection module initialization"""
    logger.info("Testing object detection module...")
    
    try:
        from simple_detection import SimpleTrashcanDetector
        
        # Test detector creation
        detector = SimpleTrashcanDetector()
        logger.info("✓ Simple object detector initialized successfully")
        return True
        
    except Exception as e:
        logger.error(f"✗ Object detection test failed: {e}")
        return False

def test_mqtt_client():
    """Test MQTT client creation"""
    logger.info("Testing MQTT client...")
    
    try:
        from mqtt_client import MQTTClient
        
        # Test client creation (don't actually connect)
        client = MQTTClient()
        logger.info("✓ MQTT client created successfully")
        return True
        
    except Exception as e:
        logger.error(f"✗ MQTT client test failed: {e}")
        return False

def test_dependencies():
    """Test if all required packages are available"""
    logger.info("Testing dependencies...")
    
    required_packages = [
        'cv2', 'numpy', 'paho.mqtt.client', 'PIL'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            if package == 'cv2':
                import cv2
            elif package == 'numpy':
                import numpy
            elif package == 'paho.mqtt.client':
                import paho.mqtt.client
            elif package == 'PIL':
                from PIL import Image
                
            logger.info(f"✓ {package} available")
            
        except ImportError:
            missing_packages.append(package)
            logger.error(f"✗ {package} not available")
    
    if missing_packages:
        logger.error(f"Missing packages: {', '.join(missing_packages)}")
        return False
    
    logger.info("✓ All required packages are available")
    return True

def run_all_tests():
    """Run all tests and report results"""
    logger.info("=" * 50)
    logger.info("Starting Trashcan Detection System Tests")
    logger.info("=" * 50)
    
    tests = [
        ("Dependencies", test_dependencies),
        ("Imports", test_imports),
        ("Configuration", test_config),
        ("RTSP Module", test_rtsp_connection),
        ("Object Detection", test_object_detection),
        ("MQTT Client", test_mqtt_client),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        logger.info(f"\n--- Testing {test_name} ---")
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            logger.error(f"✗ {test_name} test crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    logger.info("\n" + "=" * 50)
    logger.info("TEST SUMMARY")
    logger.info("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        logger.info(f"{test_name}: {status}")
        if success:
            passed += 1
    
    logger.info(f"\nResults: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("🎉 All tests passed! System is ready to run.")
        return True
    else:
        logger.error("❌ Some tests failed. Please fix the issues before running the main system.")
        return False

def main():
    """Main test function"""
    try:
        success = run_all_tests()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("\nTests interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error during testing: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
