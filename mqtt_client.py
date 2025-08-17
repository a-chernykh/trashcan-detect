import paho.mqtt.client as mqtt
import json
import logging
import time
from datetime import datetime
from config import MQTT_BROKER, MQTT_PORT, MQTT_USERNAME, MQTT_PASSWORD, MQTT_TOPIC

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MQTTClient:
    def __init__(self):
        self.client = None
        self.is_connected = False
        self.last_message_time = None
        
        # Home Assistant discovery configuration
        self.discovery_prefix = "homeassistant"
        self.device_name = "Trashcan Detection System"
        self.device_id = "trashcan_detector"
        self.device_manufacturer = "Custom"
        self.device_model = "OpenCV-based Trashcan Detector"
        self.device_version = "1.0.0"
        
    def connect(self):
        """Connect to MQTT broker"""
        try:
            self.client = mqtt.Client()
            
            # Set username and password
            self.client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
            
            # Set callbacks
            self.client.on_connect = self.on_connect
            self.client.on_disconnect = self.on_disconnect
            self.client.on_publish = self.on_publish
            
            # Connect to broker
            self.client.connect(MQTT_BROKER, MQTT_PORT, 60)
            
            # Start the loop
            self.client.loop_start()
            
            logger.info(f"Connecting to MQTT broker at {MQTT_BROKER}:{MQTT_PORT}")
            
        except Exception as e:
            logger.error(f"Error connecting to MQTT broker: {e}")
            return False
        
        return True
    
    def disconnect(self):
        """Disconnect from MQTT broker"""
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
            self.is_connected = False
            logger.info("Disconnected from MQTT broker")
    
    def on_connect(self, client, userdata, flags, rc):
        """Callback for when the client connects to the broker"""
        if rc == 0:
            self.is_connected = True
            logger.info("Successfully connected to MQTT broker")
        else:
            logger.error(f"Failed to connect to MQTT broker with code: {rc}")
            self.is_connected = False
    
    def on_disconnect(self, client, userdata, rc):
        """Callback for when the client disconnects from the broker"""
        self.is_connected = False
        if rc != 0:
            logger.warning(f"Unexpected disconnection from MQTT broker with code: {rc}")
        else:
            logger.info("Disconnected from MQTT broker")
    
    def on_publish(self, client, userdata, mid):
        """Callback for when a message is published"""
        logger.debug(f"Message published with ID: {mid}")
    
    def publish_detection_result(self, detection_summary):
        """Publish detection results to MQTT topic"""
        if not self.is_connected:
            logger.error("Not connected to MQTT broker")
            return False
        
        try:
            # Prepare message payload
            message = {
                'timestamp': datetime.now().isoformat(),
                'trashcans_detected': detection_summary['trashcans_detected'],
                'in_roi': detection_summary['in_roi'],
                'status': detection_summary['status'],
                'detections': detection_summary.get('detections', [])
            }
            
            # Convert to JSON
            payload = json.dumps(message, indent=2)
            
            # Publish message with retain=True to ensure it persists
            result = self.client.publish(MQTT_TOPIC, payload, qos=1, retain=True)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                self.last_message_time = datetime.now()
                logger.info(f"Detection result published to {MQTT_TOPIC}: {detection_summary['status']} (retained)")
                logger.debug(f"Published payload: {payload}")
                return True
            else:
                logger.error(f"Failed to publish message: {result.rc}")
                return False
                
        except Exception as e:
            logger.error(f"Error publishing detection result: {e}")
            return False
    
    def wait_for_connection(self, timeout=10):
        """Wait for connection to be established"""
        import time
        start_time = time.time()
        
        while not self.is_connected and (time.time() - start_time) < timeout:
            time.sleep(0.1)
        
        return self.is_connected
    
    def publish_home_assistant_discovery(self):
        """Publish Home Assistant discovery messages for automatic sensor creation"""
        if not self.is_connected:
            logger.error("Not connected to MQTT broker")
            return False
        
        try:
            logger.info("Publishing Home Assistant discovery messages...")
            
            # Device info for all sensors
            device_info = {
                "identifiers": [self.device_id],
                "name": self.device_name,
                "manufacturer": self.device_manufacturer,
                "model": self.device_model
            }
            
            # 1. Binary Sensor for Trashcan Detection Status
            binary_sensor_config = {
                "device": device_info,
                "name": "Trashcan Detection Status",
                "unique_id": f"{self.device_id}_trashcan_status",
                "device_class": "presence",
                "state_topic": MQTT_TOPIC,  # Use main topic, not /status
                "value_template": "{{ 'ON' if value_json.status == 'trashcans_present' else 'OFF' }}",
                "availability_topic": f"{MQTT_TOPIC}/availability",
                "payload_available": "online",
                "payload_not_available": "offline"
            }

            # Publish all discovery messages
            discovery_configs = [
                ("binary_sensor", f"{self.device_id}_trashcan_status", binary_sensor_config),
            ]
            
            for device_type, unique_id, config in discovery_configs:
                topic = f"{self.discovery_prefix}/{device_type}/{unique_id}/config"
                payload = json.dumps(config, indent=2)
                
                logger.info(f"Publishing discovery config to topic: {topic}")
                logger.debug(f"Discovery payload: {payload}")
                
                result = self.client.publish(topic, payload, qos=1, retain=True)
                
                if result.rc == mqtt.MQTT_ERR_SUCCESS:
                    logger.info(f"✅ Published {device_type} discovery config: {unique_id}")
                else:
                    logger.error(f"❌ Failed to publish {device_type} discovery config: {result.rc}")
            
            # Publish availability message (retained so it persists)
            self.publish_availability("online")
            
            # Wait a moment for messages to be published
            time.sleep(1)
            
            logger.info("Home Assistant discovery messages published successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error publishing Home Assistant discovery: {e}")
            return False
    
    def publish_availability(self, status):
        """Publish availability status for Home Assistant sensors"""
        if not self.is_connected:
            return False
        
        try:
            payload = status
            # Always retain availability messages and use QoS 1 for reliability
            result = self.client.publish(f"{MQTT_TOPIC}/availability", payload, qos=1, retain=True)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.debug(f"Availability status published: {status}")
                return True
            else:
                logger.error(f"Failed to publish availability: {result.rc}")
                return False
                
        except Exception as e:
            logger.error(f"Error publishing availability: {e}")
            return False
    
    def check_discovery_topics(self):
        """Log all the discovery topics that will be used"""
        logger.info("=== Home Assistant Discovery Topics ===")
        logger.info(f"Discovery prefix: {self.discovery_prefix}")
        logger.info(f"Base MQTT topic: {MQTT_TOPIC}")
        logger.info(f"Device ID: {self.device_id}")
        
        discovery_topics = [
            f"{self.discovery_prefix}/binary_sensor/{self.device_id}_trashcan_status/config",
        ]
        
        for topic in discovery_topics:
            logger.info(f"Discovery topic: {topic}")
        
        logger.info("=== End Discovery Topics ===")
    
    def force_discovery(self):
        """Force re-publish of all discovery messages"""
        logger.info("Forcing Home Assistant discovery message re-publish...")
        return self.publish_home_assistant_discovery()
    
    def test_sensors(self):
        """Test all sensors by publishing test data"""
        if not self.is_connected:
            logger.error("Not connected to Mqtt broker")
            return False
        
        try:
            logger.info("Testing sensors with sample data...")
            
            # Test data that will make all sensors show values
            test_data = {
                'timestamp': datetime.now().isoformat(),
                'trashcans_detected': 2,
                'in_roi': 2,
                'status': 'trashcans_present',
                'detections': [
                    {
                        'confidence': 85.5,
                        'bbox': [100, 200, 300, 400],
                        'area': 50000
                    }
                ]
            }
            
            payload = json.dumps(test_data, indent=2)
            # Use QoS 1 and retain=True to ensure the message persists
            result = self.client.publish(MQTT_TOPIC, payload, qos=1, retain=True)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.info(f"Test data published successfully: {test_data['status']} (retained)")
                return True
            else:
                logger.error(f"Failed to publish test data: {result.rc}")
                return False
                
        except Exception as e:
            logger.error(f"Error testing sensors: {e}")
            return False
    
    def force_sensors_available(self):
        """Force sensors to show as available by publishing online status and test data"""
        if not self.is_connected:
            logger.error("Not connected to MQTT broker")
            return False
        
        try:
            logger.info("Forcing sensors to be available...")
            
            # First publish online availability
            self.publish_availability("online")
            
            logger.info("Sensors forced to be available")
            return True
            
        except Exception as e:
            logger.error(f"Error forcing sensors available: {e}")
            return False
    
    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()

