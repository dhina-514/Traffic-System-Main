import cv2
import threading
import time
import argparse
from datetime import datetime
import sys
import os

# Import our custom modules
try:
    from vehicle_detector import VehicleDetector
    from signal_controller import TrafficSignalController
    from database import TrafficDatabase
except ImportError as e:
    print(f"❌ Import Error: {e}")
    print("💡 Make sure all files are in the src/ directory:")
    print("   - vehicle_detector.py")
    print("   - signal_controller.py") 
    print("   - database.py")
    sys.exit(1)

class SmartTrafficSystem:
    """Main Smart Traffic Management System"""
    
    def __init__(self, intersection_id="intersection_001", video_source=None):
        print("🚦 SMART TRAFFIC MANAGEMENT SYSTEM")
        print("=" * 50)
        
        self.intersection_id = intersection_id
        self.video_source = video_source
        self.is_running = False
        self.use_webcam = video_source == 0
        
        # Initialize components
        print("🔧 Initializing system components...")
        
        try:
            # Database
            self.database = TrafficDatabase()
            print("✅ Database initialized")
            
            # Vehicle detector
            self.detector = VehicleDetector()
            print("✅ Vehicle detector initialized")
            
            # Signal controller
            self.controller = TrafficSignalController(intersection_id, self.database)
            print("✅ Signal controller initialized")
            
        except Exception as e:
            print(f"❌ Initialization error: {e}")
            sys.exit(1)
        
        # Performance tracking
        self.total_detections = 0
        self.processing_fps = 0
        self.start_time = datetime.now()
        
        print("✅ Smart Traffic System initialized successfully!")
    
    def process_frame_for_traffic(self, frame):
        """Process a single frame to detect and count traffic"""
        try:
            # Detect vehicles in all four directions
            # This is a simplified version - in reality, you'd define 
            # regions of interest (ROI) for each direction
            
            vehicles, mask = self.detector.detect_vehicles(frame)
            
            # For demo purposes, distribute detected vehicles across directions
            # In a real system, you'd analyze vehicle positions and movement
            total_vehicles = len(vehicles)
            
            if total_vehicles > 0:
                # Simple distribution logic (replace with actual directional analysis)
                traffic_counts = {
                    'north': total_vehicles // 4 + (total_vehicles % 4 > 0),
                    'south': total_vehicles // 4 + (total_vehicles % 4 > 1),
                    'east': total_vehicles // 4 + (total_vehicles % 4 > 2),
                    'west': total_vehicles // 4
                }
            else:
                traffic_counts = {'north': 0, 'south': 0, 'east': 0, 'west': 0}
            
            return vehicles, mask, traffic_counts
            
        except Exception as e:
            print(f"⚠️ Frame processing error: {e}")
            return [], None, {'north': 0, 'south': 0, 'east': 0, 'west': 0}
    
    def update_traffic_display(self, frame, vehicles, traffic_counts, signal_status):
        """Update frame with traffic information and signal status"""
        try:
            # Draw vehicle detections
            for vehicle in vehicles:
                x, y, w, h = vehicle['x'], vehicle['y'], vehicle['width'], vehicle['height']
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.circle(frame, vehicle['center'], 5, (0, 0, 255), -1)
            
            # Create info panel
            frame_height, frame_width = frame.shape[:2]
            panel_height = 120
            
            # Black panel for information
            cv2.rectangle(frame, (0, 0), (frame_width, panel_height), (0, 0, 0), -1)
            
            # Traffic counts
            y_offset = 25
            cv2.putText(frame, f"TRAFFIC COUNT:", (10, y_offset),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            y_offset += 25
            cv2.putText(frame, f"N:{traffic_counts['north']} S:{traffic_counts['south']} E:{traffic_counts['east']} W:{traffic_counts['west']}", 
                       (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
            
            # Signal timing
            y_offset += 25
            timing = signal_status['optimized_timing']
            cv2.putText(frame, f"SIGNAL TIMING: NS:{timing['north_south']}s EW:{timing['east_west']}s", 
                       (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
            
            # System status
            y_offset += 25
            mode = "AUTO" if signal_status['control_status']['auto_mode'] else "MANUAL"
            emergency = " | EMERGENCY!" if signal_status['control_status']['emergency_override'] else ""
            cv2.putText(frame, f"MODE: {mode}{emergency} | FPS: {self.processing_fps:.1f}", 
                       (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            # Efficiency score
            efficiency = signal_status['performance']['efficiency_score']
            color = (0, 255, 0) if efficiency > 70 else (0, 165, 255) if efficiency > 40 else (0, 0, 255)
            cv2.putText(frame, f"EFFICIENCY: {efficiency:.1f}%", 
                       (frame_width - 200, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            # Alerts
            if signal_status['alerts']:
                alert_y = frame_height - 30
                for alert in signal_status['alerts'][-2:]:  # Show last 2 alerts
                    alert_color = (0, 0, 255) if alert['severity'] == 'high' else (0, 165, 255)
                    cv2.putText(frame, f"⚠️ {alert['message']}", 
                               (10, alert_y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, alert_color, 1)
                    alert_y -= 20
            
            return frame
            
        except Exception as e:
            print(f"⚠️ Display update error: {e}")
            return frame
    
    def run_detection_loop(self):
        """Main detection and processing loop"""
        print(f"🎥 Starting video processing from: {self.video_source}")
        
        # Open video source
        cap = cv2.VideoCapture(self.video_source)
        
        if not cap.isOpened():
            print("❌ Failed to open video source!")
            if isinstance(self.video_source, str):
                print(f"💡 Make sure video file exists: {self.video_source}")
            else:
                print("💡 Make sure camera is connected and not used by another application")
            return
        
        # Video properties
        if not self.use_webcam:
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            print(f"📊 Video: {total_frames} frames at {fps} FPS")
        
        frame_count = 0
        last_fps_time = time.time()
        
        print("▶️ Starting real-time processing... Press 'q' to quit")
        print("🎛️ Controls:")
        print("   'q' - Quit")
        print("   'p' - Pause/Resume")
        print("   'e' - Emergency mode (60s)")
        print("   'a' - Toggle auto/manual mode")
        print("   'r' - Reset system")
        
        try:
            while self.is_running:
                ret, frame = cap.read()
                
                if not ret:
                    if self.use_webcam:
                        print("⚠️ Failed to read from camera")
                        break
                    else:
                        print("🏁 End of video reached, restarting...")
                        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)  # Restart video
                        continue
                
                frame_count += 1
                
                # Process frame for traffic detection
                vehicles, mask, traffic_counts = self.process_frame_for_traffic(frame)
                
                # Update traffic controller
                self.controller.update_traffic_data(traffic_counts)
                
                # Get signal status
                signal_status = self.controller.get_current_status()
                
                # Update display
                display_frame = self.update_traffic_display(frame, vehicles, traffic_counts, signal_status)
                
                # Calculate FPS
                current_time = time.time()
                if current_time - last_fps_time >= 1.0:
                    self.processing_fps = frame_count / (current_time - self.start_time)
                    last_fps_time = current_time
                
                # Show frames
                cv2.imshow('Smart Traffic Management System', display_frame)
                if mask is not None:
                    cv2.imshow('Vehicle Detection Mask', mask)
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                
                if key == ord('q'):
                    print("⏹️ Stopping system...")
                    break
                elif key == ord('p'):
                    print("⏸️ Paused - Press any key to continue...")
                    cv2.waitKey(0)
                elif key == ord('e'):
                    print("🚨 Activating emergency mode...")
                    self.controller.emergency_mode(60)
                elif key == ord('a'):
                    if self.controller.auto_mode:
                        self.controller.manual_override(30, 30)
                        print("🖐️ Switched to manual mode")
                    else:
                        self.controller.restore_auto_mode()
                        print("🔄 Switched to auto mode")
                elif key == ord('r'):
                    print("🔄 Resetting system...")
                    self.controller.restore_auto_mode()
                    self.total_detections = 0
                
                # Update total detections
                self.total_detections += len(vehicles)
                
                # Periodic status update
                if frame_count % 150 == 0:  # Every ~5 seconds at 30fps
                    elapsed_time = (datetime.now() - self.start_time).total_seconds()
                    print(f"📈 Status: {frame_count} frames, {self.total_detections} vehicles, {elapsed_time:.1f}s")
        
        except KeyboardInterrupt:
            print("\n⏹️ System interrupted by user")
        
        except Exception as e:
            print(f"❌ Error in detection loop: {e}")
        
        finally:
            # Cleanup
            cap.release()
            cv2.destroyAllWindows()
            
            # Final statistics
            elapsed_time = (datetime.now() - self.start_time).total_seconds()
            print("\n" + "="*60)
            print("📊 SESSION SUMMARY")
            print("="*60)
            print(f"🎥 Frames processed: {frame_count}")
            print(f"🚗 Total vehicles detected: {self.total_detections}")
            print(f"⏱️ Total runtime: {elapsed_time:.1f} seconds")
            print(f"⚡ Average FPS: {frame_count/elapsed_time:.2f}")
            print(f"🔄 Signal cycles completed: {self.controller.cycles_completed}")
            print(f"🎯 Vehicles served: {self.controller.total_vehicles_served}")
            print("="*60)
    
    def start(self):
        """Start the smart traffic management system"""
        self.is_running = True
        self.start_time = datetime.now()
        
        print(f"🚀 Starting Smart Traffic Management System for {self.intersection_id}")
        
        # Start the main detection loop
        self.run_detection_loop()
    
    def stop(self):
        """Stop the system gracefully"""
        self.is_running = False
        print("⏹️ Smart Traffic System stopped")

def main():
    """Main function with command line argument parsing"""
    parser = argparse.ArgumentParser(description='Smart Traffic Management System')
    parser.add_argument('--video', '-v', type=str, 
                       help='Path to traffic video file (default: webcam)')
    parser.add_argument('--intersection', '-i', type=str, 
                       default='intersection_001',
                       help='Intersection ID (default: intersection_001)')
    parser.add_argument('--demo', action='store_true',
                       help='Run with demo video')
    
    args = parser.parse_args()
    
    # Determine video source
    if args.demo:
        video_source = "data/videos/traffic_sample.mp4"
    elif args.video:
        video_source = args.video
    else:
        video_source = 0  # Default to webcam
    
    print(f"🎯 Video source: {video_source}")
    print(f"📍 Intersection: {args.intersection}")
    
    # Check if video file exists (if not using webcam)
    if isinstance(video_source, str) and not os.path.exists(video_source):
        print(f"❌ Video file not found: {video_source}")
        print("\n💡 Options:")
        print("   1. Use webcam: python main.py")
        print("   2. Specify video: python main.py --video path/to/video.mp4")
        print("   3. Download sample video to data/videos/traffic_sample.mp4")
        return
    
    try:
        # Create and start the system
        system = SmartTrafficSystem(args.intersection, video_source)
        system.start()
        
    except KeyboardInterrupt:
        print("\n⏹️ System stopped by user")
    except Exception as e:
        print(f"❌ System error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()