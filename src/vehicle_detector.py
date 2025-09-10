
import cv2
import numpy as np
import time
from datetime import datetime

class VehicleDetector:
    """Simple vehicle detection using background subtraction"""
    
    def __init__(self):
        print("🚗 Initializing Vehicle Detector...")
        
        # Background subtractor for detecting moving objects
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            detectShadows=True,
            varThreshold=50,
            history=500
        )
        
        # Parameters for vehicle detection
        self.min_area = 1000      # Minimum area to consider as vehicle
        self.max_area = 50000     # Maximum area to avoid false detections
        
        # Counting parameters
        self.vehicle_count = 0
        self.counting_line_position = 0.6  # 60% down from top of frame
        self.vehicles_crossed = []
        
        print("✅ Vehicle Detector initialized successfully!")
    
    def preprocess_frame(self, frame):
        """Clean and prepare frame for processing"""
        # Resize frame for faster processing
        frame = cv2.resize(frame, (800, 600))
        
        # Apply Gaussian blur to reduce noise
        blurred = cv2.GaussianBlur(frame, (5, 5), 0)
        
        return blurred
    
    def detect_vehicles(self, frame):
        """Detect vehicles in the current frame"""
        # Apply background subtraction
        fg_mask = self.bg_subtractor.apply(frame)
        
        # Remove shadows (they appear as gray pixels)
        fg_mask[fg_mask == 127] = 0
        
        # Clean up the mask
        kernel = np.ones((5, 5), np.uint8)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
        
        # Find contours (vehicle shapes)
        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        detected_vehicles = []
        
        for contour in contours:
            area = cv2.contourArea(contour)
            
            # Filter by size to get only vehicles
            if self.min_area < area < self.max_area:
                # Get bounding rectangle
                x, y, w, h = cv2.boundingRect(contour)
                
                # Basic shape filtering (vehicles are wider than they are tall)
                aspect_ratio = w / h
                if 0.5 < aspect_ratio < 4.0:
                    detected_vehicles.append({
                        'x': x,
                        'y': y,
                        'width': w,
                        'height': h,
                        'center': (x + w//2, y + h//2),
                        'area': area
                    })
        
        return detected_vehicles, fg_mask
    
    def count_vehicles_crossing_line(self, vehicles, frame_height):
        """Count vehicles crossing the counting line"""
        counting_line_y = int(frame_height * self.counting_line_position)
        new_count = 0
        
        for vehicle in vehicles:
            center_y = vehicle['center'][1]
            
            # Check if vehicle crossed the counting line
            if abs(center_y - counting_line_y) < 20:  # 20 pixel tolerance
                vehicle_id = f"{vehicle['x']}-{vehicle['y']}"
                
                if vehicle_id not in self.vehicles_crossed:
                    self.vehicles_crossed.append(vehicle_id)
                    self.vehicle_count += 1
                    new_count += 1
        
        # Clean old vehicle IDs to prevent memory issues
        if len(self.vehicles_crossed) > 100:
            self.vehicles_crossed = self.vehicles_crossed[-50:]
        
        return new_count, counting_line_y
    
    def draw_detections(self, frame, vehicles, counting_line_y):
        """Draw detection results on frame"""
        frame_height, frame_width = frame.shape[:2]
        
        # Draw counting line
        cv2.line(frame, (0, counting_line_y), (frame_width, counting_line_y), 
                (0, 255, 255), 2)
        cv2.putText(frame, "COUNTING LINE", (10, counting_line_y - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        
        # Draw vehicle bounding boxes
        for vehicle in vehicles:
            x, y, w, h = vehicle['x'], vehicle['y'], vehicle['width'], vehicle['height']
            
            # Draw rectangle around vehicle
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            
            # Draw center point
            center = vehicle['center']
            cv2.circle(frame, center, 5, (0, 0, 255), -1)
            
            # Show area for debugging
            cv2.putText(frame, f"Area: {vehicle['area']}", (x, y-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        
        # Display statistics
        cv2.rectangle(frame, (10, 10), (300, 100), (0, 0, 0), -1)
        cv2.putText(frame, f"Total Vehicles: {self.vehicle_count}", (15, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame, f"Current Frame: {len(vehicles)}", (15, 55),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame, f"Time: {datetime.now().strftime('%H:%M:%S')}", (15, 80),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
        
        return frame
    
    def process_video(self, video_path):
        """Main function to process traffic video"""
        print(f"🎥 Opening video: {video_path}")
        
        # Open video file
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            print("❌ Error: Could not open video file!")
            print("💡 Make sure you have a video file in data/videos/")
            return
        
        # Get video properties
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        print(f"📊 Video info: {total_frames} frames at {fps} FPS")
        
        frame_count = 0
        start_time = time.time()
        
        print("▶️ Starting video processing... Press 'q' to quit, 'p' to pause")
        
        while True:
            ret, frame = cap.read()
            
            if not ret:
                print("🏁 End of video reached!")
                break
            
            frame_count += 1
            
            # Preprocess frame
            processed_frame = self.preprocess_frame(frame)
            
            # Detect vehicles
            vehicles, mask = self.detect_vehicles(processed_frame)
            
            # Count vehicles crossing line
            new_count, counting_line_y = self.count_vehicles_crossing_line(
                vehicles, processed_frame.shape[0]
            )
            
            if new_count > 0:
                print(f"🚗 New vehicle(s) detected! Total count: {self.vehicle_count}")
            
            # Draw results
            display_frame = self.draw_detections(processed_frame, vehicles, counting_line_y)
            
            # Show frames
            cv2.imshow('Smart Traffic Counter', display_frame)
            cv2.imshow('Detection Mask', mask)
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("⏹️ Stopping video processing...")
                break
            elif key == ord('p'):
                print("⏸️ Paused - Press any key to continue...")
                cv2.waitKey(0)
            
            # Progress indicator
            if frame_count % (fps * 5) == 0:  # Every 5 seconds
                elapsed_time = time.time() - start_time
                progress = (frame_count / total_frames) * 100
                print(f"📈 Progress: {progress:.1f}% - Elapsed: {elapsed_time:.1f}s - Vehicles: {self.vehicle_count}")
        
        # Cleanup
        cap.release()
        cv2.destroyAllWindows()
        
        # Final statistics
        total_time = time.time() - start_time
        print("\n" + "="*50)
        print("📊 FINAL RESULTS")
        print("="*50)
        print(f"🚗 Total vehicles detected: {self.vehicle_count}")
        print(f"⏱️ Processing time: {total_time:.2f} seconds")
        print(f"🎥 Frames processed: {frame_count}")
        print(f"⚡ Average FPS: {frame_count/total_time:.2f}")
        print("="*50)

def main():
    """Main function to run the vehicle detector"""
    print("🚦 SMART TRAFFIC MANAGEMENT SYSTEM")
    print("🔧 Vehicle Detection Module v1.0")
    print("-" * 40)
    
    # Create detector
    detector = VehicleDetector()
    
    # Video file path (update this with your video file)
    video_path = "data/videos/traffic_sample.mp4"
    
    print(f"🎯 Looking for video at: {video_path}")
    
    # Check if video exists
    import os
    if not os.path.exists(video_path):
        print("❌ Video file not found!")
        print("📝 To test this system:")
        print("   1. Download a traffic video from YouTube")
        print("   2. Save it as 'data/videos/traffic_sample.mp4'")
        print("   3. Run this script again")
        print("\n💡 Alternative: Use your webcam for testing")
        
        # Option to use webcam
        use_webcam = input("🔄 Use webcam instead? (y/n): ").lower()
        if use_webcam == 'y':
            video_path = 0  # Use default camera
        else:
            return
    
    # Process the video
    detector.process_video(video_path)
    
    print("\n✅ Vehicle detection completed!")
    print("🎯 Next steps:")
    print("   1. Try with different videos")
    print("   2. Adjust detection parameters")
    print("   3. Add traffic signal control logic")

if __name__ == "__main__":
    main()