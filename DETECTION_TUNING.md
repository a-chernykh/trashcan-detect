# Detection Tuning Guide

This guide helps you adjust the detection parameters for optimal trashcan detection based on your specific camera setup and trashcan sizes.

## Current Configuration

```python
# Detection Thresholds
MIN_AREA_PERCENTAGE = 0.1    # Minimum object size as percentage of frame (10%)
MAX_AREA_PERCENTAGE = 0.95   # Maximum object size as percentage of frame (95%)
OPTIMAL_AREA_MIN = 0.2       # Optimal minimum area for high confidence (20%)
OPTIMAL_AREA_MAX = 0.8       # Optimal maximum area for high confidence (80%)
MIN_ASPECT_RATIO = 0.5       # Minimum aspect ratio for trashcans
MAX_ASPECT_RATIO = 2.5       # Maximum aspect ratio for trashcans
```

## Understanding the Parameters

### Area Percentages
- **MIN_AREA_PERCENTAGE (0.1)**: Objects smaller than 10% of frame area are ignored
- **MAX_AREA_PERCENTAGE (0.95)**: Objects larger than 95% of frame area are ignored
- **OPTIMAL_AREA_MIN (0.2)**: Objects 20%+ of frame get high confidence (0.9)
- **OPTIMAL_AREA_MAX (0.8)**: Objects 80%+ of frame get lower confidence (0.7)

### Aspect Ratio
- **MIN_ASPECT_RATIO (0.5)**: Minimum width/height ratio (very tall objects)
- **MAX_ASPECT_RATIO (2.5)**: Maximum width/height ratio (very wide objects)

## Tuning for Your Setup

Since your trashcans take up about 90% of the frame:

### Option 1: Adjust for Very Large Trashcans
```python
MIN_AREA_PERCENTAGE = 0.3    # 30% minimum (ignore small objects)
MAX_AREA_PERCENTAGE = 0.98   # 98% maximum (allow very large objects)
OPTIMAL_AREA_MIN = 0.6       # 60% minimum for high confidence
OPTIMAL_AREA_MAX = 0.95      # 95% maximum for high confidence
```

### Option 2: More Restrictive (Fewer False Positives)
```python
MIN_AREA_PERCENTAGE = 0.4    # 40% minimum
MAX_AREA_PERCENTAGE = 0.95   # 95% maximum
OPTIMAL_AREA_MIN = 0.7       # 70% minimum for high confidence
OPTIMAL_AREA_MAX = 0.9       # 90% maximum for high confidence
```

### Option 3: Balanced Approach
```python
MIN_AREA_PERCENTAGE = 0.25   # 25% minimum
MAX_AREA_PERCENTAGE = 0.96   # 96% maximum
OPTIMAL_AREA_MIN = 0.5       # 50% minimum for high confidence
OPTIMAL_AREA_MAX = 0.92      # 92% maximum for high confidence
```

## How to Adjust

1. **Edit `config.py`** and modify the detection threshold values
2. **Test with single detection**: `python main.py --single --debug`
3. **Check screenshots** to see detection results
4. **Adjust values** based on results
5. **Repeat** until you get optimal detection

## Troubleshooting

### Too Many False Positives
- Increase `MIN_AREA_PERCENTAGE`
- Decrease `MAX_AREA_PERCENTAGE`
- Make `OPTIMAL_AREA_MIN` and `OPTIMAL_AREA_MAX` closer together

### Missing Trashcans
- Decrease `MIN_AREA_PERCENTAGE`
- Increase `MAX_AREA_PERCENTAGE`
- Widen the `OPTIMAL_AREA_MIN` to `OPTIMAL_AREA_MAX` range

### Wrong Object Shapes
- Adjust `MIN_ASPECT_RATIO` and `MAX_ASPECT_RATIO`
- Typical trashcans: 0.8 to 1.5 (nearly square to slightly rectangular)

## Example: Perfect for 90% Frame Trashcans

```python
# Detection Thresholds
MIN_AREA_PERCENTAGE = 0.3    # Ignore objects smaller than 30% of frame
MAX_AREA_PERCENTAGE = 0.98   # Allow objects up to 98% of frame
OPTIMAL_AREA_MIN = 0.6       # High confidence for 60%+ objects
OPTIMAL_AREA_MAX = 0.95      # High confidence up to 95% objects
MIN_ASPECT_RATIO = 0.6       # Allow slightly taller objects
MAX_ASPECT_RATIO = 2.0       # Allow moderately wide objects
```

This configuration should detect your large trashcans while minimizing false positives from smaller objects.

