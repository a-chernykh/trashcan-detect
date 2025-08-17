# Trashcan Detection System

A Python-based system that captures frames from an RTSP stream, detects trashcans using OpenCV-based object detection, and publishes results to Home Assistant via MQTT.

## Features

- **RTSP Stream Capture**: Connects to IP camera streams and captures frames
- **Object Detection**: Uses OpenCV-based contour detection to identify potential trashcans in specified regions of interest
- **MQTT Integration**: Publishes detection results to Home Assistant
- **Configurable ROI**: Define specific areas of the frame to monitor
- **Continuous Monitoring**: Runs continuously with configurable intervals
- **Logging**: Comprehensive logging for debugging and monitoring
- **Python 3.13 Compatible**: Tested and working with the latest Python versions
- **Screenshot Capture**: Automatically saves annotated screenshots with bounding boxes
- **Screenshot Management**: Built-in utility to view, manage, and cleanup saved screenshots

## Requirements

- Python 3.8 or higher (tested with Python 3.13)
- OpenCV with RTSP support
- Network access to RTSP stream and MQTT broker

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd trashcan-detect
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Test the system**:
   ```bash
   python test_system.py
   ```

## Configuration

### Setting Up Credentials

1. **Copy the credentials template**:
   ```bash
   cp credentials.template.py credentials.py
   ```

2. **Edit `credentials.py`** with your actual values:
   - RTSP camera username, password, and IP address
   - MQTT broker username, password, and IP address

3. **Important**: The `credentials.py` file is gitignored and will not be committed to version control.

### Customizing Settings

Edit `config.py` to customize:

- **RTSP Stream**: Camera URL and credentials (automatically constructed from credentials.py)
- **MQTT Settings**: Broker address, credentials, and topic (automatically loaded from credentials.py)
- **Detection Parameters**: Confidence threshold and class names
- **Region of Interest**: Define the area to monitor (lower left by default)
- **Capture Interval**: How often to capture and analyze frames

### Default Configuration

The system is configured to:
- Monitor the bottom 40% of the frame (ROI: 20-80% width, 60-100% height)
- Detect objects with 50% confidence or higher
- Capture frames every 30 seconds
- Publish to MQTT topic: `home/driveway/trashcan`

## Usage

### Basic Usage

**Run continuously** (default):
```bash
python main.py
```

**Run a single detection cycle**:
```bash
python main.py --single
```

**Save screenshots**:
```bash
python main.py --save-screenshots
```

**Custom screenshot directory**:
```bash
 python main.py --save-screenshots --screenshot-dir my_screenshots
```

### Command Line Options

- `--single`: Run one detection cycle and exit
- `--save-screenshots`: Save captured frames to disk
- `--screenshot-dir DIR`: Specify directory for screenshots (default: `screenshots`)

## Object Detection Method

This system uses a **simplified OpenCV-based detection approach** instead of YOLOv8 for better Python 3.13 compatibility:

- **Contour Detection**: Uses edge detection and contour finding to identify objects
- **Shape Analysis**: Filters objects based on area and aspect ratio
- **ROI Filtering**: Only considers objects within the specified region of interest
- **Confidence Scoring**: Calculates confidence based on object size and shape characteristics

While this approach may be less accurate than YOLOv8, it provides:
- Better compatibility with newer Python versions
- Faster processing (no deep learning model loading)
- Lower resource requirements
- Easier deployment and maintenance

## MQTT Message Format

The system publishes JSON messages to the configured MQTT topic:

```json
{
  "timestamp": "2024-01-15T10:30:00.123456",
  "trashcans_detected": 2,
  "in_roi": 2,
  "status": "trashcans_present",
  "detections": [
    {
      "class_name": "potential_trashcan",
      "confidence": 0.85,
      "bbox": [100, 200, 150, 250],
      "area": 5000
    }
  ]
}
```

### Status Values

- `no_trashcans`: No potential trashcans detected in ROI
- `trashcans_present`: One or more potential trashcans detected in ROI

## Home Assistant Integration

### MQTT Sensor

Add this to your `configuration.yaml`:

```yaml
mqtt:
  sensor:
    - name: "Driveway Trashcan Status"
      state_topic: "home/driveway/trashcan"
      value_template: "{{ value_json.status }}"
      json_attributes_topic: "home/driveway/trashcan"
      json_attributes_template: "{{ value_json | tojson }}"
      
    - name: "Driveway Trashcan Count"
      state_topic: "home/driveway/trashcan"
      value_template: "{{ value_json.trashcans_detected }}"
      unit_of_measurement: "trashcans"
```

### Automation Example

```yaml
automation:
  - alias: "Notify when trashcans detected"
    trigger:
      platform: mqtt
      topic: "home/driveway/trashcan"
      value_template: "{{ value_json.status }}"
    condition:
      condition: template
      value_template: "{{ trigger.payload_json.status == 'trashcans_present' }}"
    action:
      - service: notify.mobile_app
        data:
          title: "Trashcans Detected"
          message: "{{ trigger.payload_json.trashcans_detected }} potential trashcan(s) detected in driveway"
```

## Troubleshooting

### Common Issues

1. **RTSP Connection Failed**
   - Verify camera IP and credentials
   - Check network connectivity
   - Ensure camera supports H.264 encoding

2. **MQTT Connection Failed**
   - Verify broker IP and credentials
   - Check firewall settings
   - Ensure MQTT broker is running

3. **No Detections**
   - Adjust confidence threshold in `config.py`
   - Verify ROI settings match camera view
   - Check if objects are within the defined region
   - Adjust area thresholds in `simple_detection.py`

4. **Performance Issues**
   - Reduce capture frequency
   - Adjust contour filtering parameters
   - Check system resources

### Logs

The system creates detailed logs in `trashcan_detection.log`. Check this file for:
- Connection status
- Detection results
- Error messages
- Performance metrics

## Development

### Project Structure

```
trashcan-detect/
├── main.py              # Main application
├── config.py            # Configuration settings
├── rtsp_capture.py      # RTSP stream handling
├── simple_detection.py  # OpenCV-based detection
├── mqtt_client.py       # MQTT communication
├── test_system.py       # System testing
├── view_screenshots.py  # Screenshot viewer utility
├── requirements.txt     # Python dependencies
├── start.sh            # Linux/Mac startup script
├── start.bat           # Windows startup script
└── README.md           # This file
```

### Detection Tuning

To improve detection accuracy, you can adjust parameters in `simple_detection.py`:

```python
# Minimum area threshold (adjust based on camera resolution)
if area > 1000:  # Increase for higher resolution cameras

# Aspect ratio range for trashcans
if 0.5 <= aspect_ratio <= 2.0:  # Adjust based on trashcan shapes

# Confidence calculation
confidence = min(0.9, area / 10000)  # Normalize based on expected sizes
```

### Adding New Object Classes

The current system uses a generic "potential_trashcan" classification. To add specific object types, modify the detection logic in `simple_detection.py`.

### Custom ROI

Adjust the region of interest by modifying these values in `config.py`:

```python
ROI_LEFT = 0.2      # 20% from left edge
ROI_RIGHT = 0.8     # 80% from left edge (20% from right edge)
ROI_TOP = 0.6       # 60% from top edge (bottom 40% of frame)
ROI_BOTTOM = 1.0    # 100% from top edge (bottom of frame)
```

**Current Configuration:**
- **Horizontal Coverage**: 20% from left edge to 20% from right edge (60% of frame width)
- **Vertical Coverage**: Bottom 40% of the frame (from 60% to 100% of frame height)
- **Purpose**: Captures the bottom center area where trashcans are typically placed in driveways

### Screenshot Configuration

The system automatically saves screenshots with bounding boxes and annotations:

- **Annotated Screenshots**: Frames with detection bounding boxes, ROI markers, and metadata
- **Original Frames**: Optional saving of unmodified frames (configurable)
- **Quality Control**: Configurable JPEG quality for optimal file size vs. quality
- **Automatic Organization**: Unique timestamped filenames with millisecond precision for easy tracking and grouping

Configure screenshot behavior in `config.py`:

```python
# Screenshot Configuration
SCREENSHOT_QUALITY = 95  # JPEG quality (1-100)
SCREENSHOT_DIR = "screenshots"  # All screenshots go here (including debug)
SAVE_ORIGINAL_FRAME = False  # Save original frame without annotations
SAVE_ANNOTATED_FRAME = True  # Save frame with bounding boxes and annotations
```

**Note**: All screenshots (regular, annotated, and debug) are now saved to the same `screenshots/` directory for simplified organization.

### Screenshot Viewer Utility

Use the built-in screenshot viewer to manage captured images:

```bash
# List all screenshots
python view_screenshots.py --list

# Show specific screenshot
python view_screenshots.py --show 1

# Group screenshots by time window (default: 5 minutes)
python view_screenshots.py --group 5

# Interactive viewer
python view_screenshots.py

# Cleanup old screenshots (older than 7 days)
python view_screenshots.py --cleanup 7
```

**Interactive Controls:**
- `n` - Next screenshot
- `p` - Previous screenshot  
- `d` - Delete current screenshot
- `l` - List all screenshots
- `g` - Group screenshots by time
- `q` - Quit

### Screenshot Naming and Organization

The system uses a unique timestamp format for all screenshots to ensure easy organization and grouping:

**Timestamp Format**: `YYYY-MM-DD_HH-MM-SS_mmm`
- **YYYY-MM-DD**: Date (Year-Month-Day)
- **HH-MM-SS**: Time (Hour-Minute-Second) 
- **mmm**: Milliseconds (3 digits for uniqueness)

**Example Filenames**:
- `2024-12-15_14-30-22_456_screenshot.jpg` - Regular screenshot
- `2024-12-15_14-30-22_789_annotated.jpg` - Annotated screenshot
- `2024-12-15_14-30-23_123_01_gray.jpg` - Debug grayscale image
- `2024-12-15_14-30-23_456_02_dark_mask.jpg` - Debug dark mask

**Directory Structure**:
- All screenshots (regular, annotated, and debug) are saved in the `screenshots/` directory
- Simplified organization with no separate debug directory

**Benefits**:
- ✅ **Unique filenames**: No conflicts even with rapid captures
- ✅ **Chronological sorting**: Easy to sort by creation time
- ✅ **Time-based grouping**: Group related screenshots by capture session
- ✅ **Millisecond precision**: Distinguish between captures in the same second

### Screenshot Analysis

The system saves detailed annotated screenshots that include:

- **Detection Bounding Boxes**: Color-coded by confidence level
  - Green: High confidence (≥80%)
  - Yellow: Medium confidence (60-79%)
  - Red: Low confidence (<60%)
- **ROI Visualization**: Green rectangle showing the monitored area
- **Metadata Overlay**: Timestamp, detection count, frame dimensions
- **Detection Details**: Confidence scores, object areas, detection numbers
- **Center Points**: Small circles marking the center of each detection

This makes it easy to:
- Verify detection accuracy
- Debug false positives/negatives
- Tune detection parameters
- Document system performance
- Share results with stakeholders

## Python 3.13 Compatibility Notes

This system has been specifically tested and configured for Python 3.13:

- **Simplified Dependencies**: Removed YOLOv8/ultralytics dependencies that don't support Python 3.13
- **OpenCV-Based Detection**: Uses OpenCV's built-in methods for better compatibility
- **Minimal Requirements**: Only essential packages with proven Python 3.13 support
- **Tested Installation**: All components verified to work with Python 3.13

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review the logs
3. Open an issue on GitHub
4. Check the Home Assistant community forums
