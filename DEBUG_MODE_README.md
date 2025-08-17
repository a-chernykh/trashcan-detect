# Debug Mode Guide

When you run the system with `--debug` flag, it saves intermediate screenshots showing each step of the OpenCV processing pipeline. This helps diagnose why objects aren't being detected.

## How to Enable Debug Mode

```bash
# Single detection cycle with debug
python main.py --single --debug

# Continuous mode with debug
python main.py --debug
```

## Debug Screenshots Generated

The system creates debug screenshots in the main `screenshots/` directory with timestamped files:

### 1. **[timestamp]_01_gray.jpg**
- **What it shows**: Original frame converted to grayscale
- **Purpose**: See the frame in black and white
- **What to look for**: Dark regions where trashcans are located

### 2. **[timestamp]_02_dark_mask.jpg**
- **What it shows**: Binary mask of dark regions (threshold < 60)
- **Purpose**: See which pixels are dark enough to be trashcans
- **What to look for**: White regions corresponding to dark trashcan locations

### 3a. **[timestamp]_03a_dark_closed.jpg**
- **What it shows**: Dark mask after closing operation (connects nearby regions)
- **Purpose**: See how morphological closing connects broken dark regions
- **What to look for**: More connected white regions

### 3b. **[timestamp]_03b_dark_cleaned.jpg**
- **What it shows**: Dark mask after opening operation (removes noise)
- **Purpose**: See final cleaned mask after noise removal
- **What to look for**: Clean, connected white regions without small noise

### 4. **[timestamp]_04_all_contours.jpg**
- **What it shows**: All detected contours drawn on original frame
- **Purpose**: See what OpenCV found in the dark regions
- **What to look for**: Green outlines around all detected objects

### 5. **[timestamp]_05_filtered_contours.jpg**
- **What it shows**: Contours after applying all filters, color-coded by rejection reason
- **Purpose**: See why objects were accepted or rejected
- **Color coding**:
  - 🔴 **Red**: Area rejected (too small or too large)
  - 🟠 **Orange**: Aspect ratio rejected (wrong shape)
  - 🟡 **Yellow**: ROI rejected (outside monitored area)
  - 🟢 **Green**: **TRASHCAN** - Final detection

### 6. **06_debug_summary_[timestamp].txt**
- **What it shows**: Text summary of detection process
- **Purpose**: See exact numbers and thresholds used

## How It Works

### **Simple Dark Region Detection**
1. **Convert to grayscale** - Remove color information
2. **Threshold at 60** - Separate dark objects (trashcans) from bright background
3. **Invert mask** - Make dark regions white (easier to work with)
4. **Morphological closing** - Connect nearby dark regions with 15x15 kernel
5. **Morphological opening** - Remove small noise with 7x7 kernel
6. **Dilation** - Ensure large objects are fully connected
7. **Noise filtering** - Remove contours smaller than 1000 pixels
8. **Find contours** - Detect object boundaries
9. **Filter by area and ROI** - Apply size and location constraints

### **Why This Works for Your Setup**
- **Trashcans are black and in shade** → Low brightness values (< 60)
- **Background is brighter** → Higher brightness values (> 60)
- **Large kernel closing** → Connects broken dark regions
- **Noise filtering** → Removes small top contours
- **Large objects (90% of frame)** → Easy to detect with area filtering

## Troubleshooting

### **Problem**: Small contours at top, no large trashcan at bottom
**Solutions**:
1. **Lower the threshold**: Change `DARK_THRESHOLD = 60` to `40` or `30` in `config.py`
2. **Increase noise filtering**: Change `MIN_NOISE_AREA = 1000` to `2000` or `5000` in `config.py`
3. **Check morphological kernels**: Ensure kernels are large enough (15x15 for closing)

### **Problem**: No dark regions detected
**Solutions**:
1. **Lower the threshold**: Change `DARK_THRESHOLD = 60` to `40` or `30` in `config.py`
2. **Check lighting**: Ensure trashcans are darker than background
3. **Examine grayscale image**: Look for darkness differences

### **Problem**: Too many dark regions
**Solutions**:
1. **Raise the threshold**: Change `DARK_THRESHOLD = 60` to `80` or `100` in `config.py`
2. **Increase noise filtering**: Change `MIN_NOISE_AREA = 1000` to `2000` or `5000` in `config.py`

### **Problem**: Dark regions detected but filtered out
**Solutions**:
1. **Check ROI settings**: Ensure ROI covers trashcan locations
2. **Adjust area thresholds**: Modify area percentages in `config.py`
3. **Check aspect ratio**: Modify `MIN_ASPECT_RATIO` and `MAX_ASPECT_RATIO`

## Quick Parameter Tuning

### **For more sensitive detection**:
```python
# In config.py
DARK_THRESHOLD = 40        # Lower from 60 to 40 (more sensitive)
MIN_NOISE_AREA = 2000      # Raise from 1000 to 2000 (less noise)
```

### **For less sensitive detection**:
```python
# In config.py
DARK_THRESHOLD = 80        # Raise from 60 to 80 (less sensitive)
MIN_NOISE_AREA = 500       # Lower from 1000 to 500 (more contours)
```

### **For smaller trashcans**:
```python
# In config.py
MIN_AREA_PERCENTAGE = 0.4    # Lower from 0.6 to 0.4
OPTIMAL_AREA_MIN = 0.6       # Lower from 0.8 to 0.6
```

## Current Settings Analysis

With your current settings:
- **DARK_THRESHOLD = 60** - Detects pixels with brightness < 60
- **MIN_NOISE_AREA = 1000** - Ignores contours smaller than 1000 pixels
- **MIN_AREA_PERCENTAGE = 0.6** - Objects must be at least 60% of frame
- **ROI covers bottom 40% of frame**

This should detect your large trashcans while filtering out small noise at the top.

Run debug mode and let the screenshots show you exactly what's happening with the dark region detection!
