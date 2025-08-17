#!/usr/bin/env python3
"""
Screenshot Viewer Utility
View and manage saved screenshots from the trashcan detection system
"""

import cv2
import os
import glob
from pathlib import Path
import argparse
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ScreenshotViewer:
    def __init__(self, screenshot_dir="screenshots"):
        self.screenshot_dir = Path(screenshot_dir)
        self.current_index = 0
        self.screenshots = []
        self.load_screenshots()
        
    def load_screenshots(self):
        """Load all screenshot files from the directory"""
        if not self.screenshot_dir.exists():
            logger.error(f"Screenshot directory does not exist: {self.screenshot_dir}")
            return
        
        # Find all image files
        image_extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp']
        for ext in image_extensions:
            self.screenshots.extend(glob.glob(str(self.screenshot_dir / ext)))
        
        # Sort by modification time (newest first)
        self.screenshots.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        
        logger.info(f"Found {len(self.screenshots)} screenshots in {self.screenshot_dir}")
        
        if not self.screenshots:
            logger.warning("No screenshots found!")
    
    def show_screenshot(self, index):
        """Display a screenshot at the given index"""
        if not self.screenshots or index < 0 or index >= len(self.screenshots):
            logger.error(f"Invalid screenshot index: {index}")
            return
        
        screenshot_path = self.screenshots[index]
        filename = os.path.basename(screenshot_path)
        
        # Load and display image
        image = cv2.imread(screenshot_path)
        if image is None:
            logger.error(f"Failed to load image: {screenshot_path}")
            return
        
        # Get file info
        file_size = os.path.getsize(screenshot_path) / 1024  # KB
        mod_time = datetime.fromtimestamp(os.path.getmtime(screenshot_path))
        
        # Add info overlay
        info_text = f"File: {filename} | Size: {file_size:.1f}KB | Time: {mod_time.strftime('%Y-%m-%d %H:%M:%S')}"
        cv2.putText(image, info_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Show image
        window_name = f"Screenshot {index + 1}/{len(self.screenshots)}: {filename}"
        cv2.imshow(window_name, image)
        
        logger.info(f"Displaying: {filename}")
        return image
    
    def show_next(self):
        """Show next screenshot"""
        if self.screenshots:
            self.current_index = (self.current_index + 1) % len(self.screenshots)
            return self.show_screenshot(self.current_index)
        return None
    
    def show_previous(self):
        """Show previous screenshot"""
        if self.screenshots:
            self.current_index = (self.current_index - 1) % len(self.screenshots)
            return self.show_screenshot(self.current_index)
        return None
    
    def show_current(self):
        """Show current screenshot"""
        if self.screenshots:
            return self.show_screenshot(self.current_index)
        return None
    
    def list_screenshots(self):
        """List all available screenshots"""
        if not self.screenshots:
            logger.info("No screenshots available")
            return
        
        logger.info(f"\nAvailable screenshots ({len(self.screenshots)} total):")
        logger.info("-" * 80)
        
        for i, path in enumerate(self.screenshots):
            filename = os.path.basename(path)
            file_size = os.path.getsize(path) / 1024  # KB
            mod_time = datetime.fromtimestamp(os.path.getmtime(path))
            
            # Determine if it's annotated or original
            if "annotated" in filename:
                type_info = "ANNOTATED"
            elif "original" in filename:
                type_info = "ORIGINAL"
            else:
                type_info = "UNKNOWN"
            
            logger.info(f"{i+1:3d}. {filename:<40} | {type_info:<10} | {file_size:6.1f}KB | {mod_time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    def group_screenshots_by_time(self, time_window_minutes=5):
        """Group screenshots by time window to identify related captures"""
        if not self.screenshots:
            logger.info("No screenshots available for grouping")
            return
        
        # Sort by modification time (newest first)
        sorted_screenshots = sorted(self.screenshots, key=lambda x: os.path.getmtime(x), reverse=True)
        
        logger.info(f"\nGrouping screenshots by time window ({time_window_minutes} minutes):")
        logger.info("-" * 80)
        
        current_group = []
        current_group_time = None
        
        for path in sorted_screenshots:
            mod_time = datetime.fromtimestamp(os.path.getmtime(path))
            filename = os.path.basename(path)
            
            if current_group_time is None:
                # Start first group
                current_group = [path]
                current_group_time = mod_time
                logger.info(f"\n📸 Group 1 - Started at {mod_time.strftime('%Y-%m-%d %H:%M:%S')}:")
            else:
                # Check if within time window
                time_diff = abs((mod_time - current_group_time).total_seconds() / 60)
                
                if time_diff <= time_window_minutes:
                    # Add to current group
                    current_group.append(path)
                else:
                    # Start new group
                    logger.info(f"  📁 {len(current_group)} screenshots in this group")
                    
                    # Start new group
                    current_group = [path]
                    current_group_time = mod_time
                    group_num = len([g for g in logger.handlers if hasattr(g, 'baseFilename')]) + 1
                    logger.info(f"\n📸 Group {group_num} - Started at {mod_time.strftime('%Y-%m-%d %H:%M:%S')}:")
            
            # Show current screenshot in group
            logger.info(f"    • {filename}")
        
        # Show last group info
        if current_group:
            logger.info(f"  📁 {len(current_group)} screenshots in this group")
        
        logger.info(f"\nTotal groups identified: {len([g for g in logger.handlers if hasattr(g, 'baseFilename')]) + 1}")
    
    def delete_screenshot(self, index):
        """Delete a screenshot at the given index"""
        if not self.screenshots or index < 0 or index >= len(self.screenshots):
            logger.error(f"Invalid screenshot index: {index}")
            return False
        
        screenshot_path = self.screenshots[index]
        filename = os.path.basename(screenshot_path)
        
        try:
            os.remove(screenshot_path)
            logger.info(f"Deleted: {filename}")
            
            # Remove from list and adjust index
            del self.screenshots[index]
            if self.current_index >= len(self.screenshots):
                self.current_index = max(0, len(self.screenshots) - 1)
            
            return True
        except Exception as e:
            logger.error(f"Failed to delete {filename}: {e}")
            return False
    
    def cleanup_old_screenshots(self, days_old=7):
        """Delete screenshots older than specified days"""
        if not self.screenshots:
            return 0
        
        current_time = datetime.now()
        deleted_count = 0
        
        for path in self.screenshots[:]:  # Copy list to avoid modification during iteration
            try:
                mod_time = datetime.fromtimestamp(os.path.getmtime(path))
                age_days = (current_time - mod_time).days
                
                if age_days > days_old:
                    os.remove(path)
                    self.screenshots.remove(path)
                    deleted_count += 1
                    logger.info(f"Deleted old screenshot: {os.path.basename(path)} ({age_days} days old)")
            except Exception as e:
                logger.error(f"Error processing {path}: {e}")
        
        logger.info(f"Cleanup completed: {deleted_count} old screenshots deleted")
        return deleted_count

def main():
    parser = argparse.ArgumentParser(description="Screenshot Viewer for Trashcan Detection System")
    parser.add_argument(
        "--dir", 
        default="screenshots", 
        help="Screenshot directory (default: screenshots)"
    )
    parser.add_argument(
        "--list", 
        action="store_true", 
        help="List all available screenshots"
    )
    parser.add_argument(
        "--show", 
        type=int, 
        help="Show specific screenshot by index (1-based)"
    )
    parser.add_argument(
        "--cleanup", 
        type=int, 
        metavar="DAYS", 
        help="Delete screenshots older than DAYS days"
    )
    parser.add_argument(
        "--group", 
        type=int, 
        metavar="MINUTES", 
        default=5,
        help="Group screenshots by time window in minutes (default: 5)"
    )
    
    args = parser.parse_args()
    
    viewer = ScreenshotViewer(args.dir)
    
    if args.list:
        viewer.list_screenshots()
    elif args.show:
        if args.show > 0:
            viewer.current_index = args.show - 1
            viewer.show_current()
            logger.info("Press any key to close the image window")
            cv2.waitKey(0)
            cv2.destroyAllWindows()
        else:
            logger.error("Screenshot index must be positive")
    elif args.cleanup:
        if args.cleanup > 0:
            viewer.cleanup_old_screenshots(args.cleanup)
        else:
            logger.error("Days must be positive")
    elif args.group:
        if args.group > 0:
            viewer.group_screenshots_by_time(args.group)
        else:
            logger.error("Time window must be positive")
    else:
        # Interactive mode
        if not viewer.screenshots:
            logger.error("No screenshots found. Use --list to see available options.")
            return
        
        logger.info("Interactive screenshot viewer")
        logger.info("Controls:")
        logger.info("  n - Next screenshot")
        logger.info("  p - Previous screenshot")
        logger.info("  d - Delete current screenshot")
        logger.info("  l - List all screenshots")
        logger.info("  g - Group screenshots by time")
        logger.info("  q - Quit")
        
        viewer.show_current()
        
        while True:
            key = cv2.waitKey(0) & 0xFF
            
            if key == ord('q'):
                break
            elif key == ord('n'):
                viewer.show_next()
            elif key == ord('p'):
                viewer.show_previous()
            elif key == ord('d'):
                if viewer.screenshots:
                    viewer.delete_screenshot(viewer.current_index)
                    if viewer.screenshots:
                        viewer.show_current()
                    else:
                        logger.info("No screenshots remaining")
                        break
            elif key == ord('l'):
                viewer.list_screenshots()
            elif key == ord('g'):
                viewer.group_screenshots_by_time()
        
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()

