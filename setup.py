
import os
import subprocess
import sys
from pathlib import Path

def print_header():
    """Print setup header"""
    print("🚦" + "="*60 + "🚦")
    print("    SMART TRAFFIC MANAGEMENT SYSTEM SETUP")
    print("    Government of Odisha - Electronics & IT Department")
    print("🚦" + "="*60 + "🚦")

def check_python_version():
    """Check if Python version is compatible"""
    print("\n🐍 Checking Python version...")
    
    if sys.version_info < (3, 7):
        print("❌ Python 3.7+ required!")
        print(f"   Current version: {sys.version}")
        return False
    else:
        print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
        return True

def create_directory_structure():
    """Create project directory structure"""
    print("\n📁 Creating project directories...")
    
    directories = [
        "data",
        "data/videos",
        "data/images", 
        "data/logs",
        "src",
        "models",
        "config",
        "tests",
        "docs"
    ]
    
    created_count = 0
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            created_count += 1
            print(f"   ✅ Created: {directory}/")
        else:
            print(f"   📁 Exists: {directory}/")
    
    print(f"📊 Created {created_count} new directories")

def install_requirements():
    """Install required Python packages"""
    print("\n📦 Installing Python packages...")
    
    requirements = [
        "opencv-python>=4.5.0",
        "numpy>=1.20.0", 
        "pandas>=1.3.0",
        "matplotlib>=3.3.0",
        "streamlit>=1.25.0",
        "plotly>=5.0.0",
        "pillow>=8.0.0"
    ]
    
    print("🔄 Installing packages (this may take a few minutes)...")
    
    for package in requirements:
        try:
            print(f"   Installing {package.split('>=')[0]}...", end=" ")
            result = subprocess.run([
                sys.executable, "-m", "pip", "install", package
            ], capture_output=True, text=True, check=True)
            print("✅")
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install {package}")
            print(f"   Error: {e.stderr}")
            return False
    
    print("✅ All packages installed successfully!")
    return True

def verify_installation():
    """Verify that all packages are properly installed"""
    print("\n🔍 Verifying installation...")
    
    test_imports = [
        ("cv2", "OpenCV"),
        ("numpy", "NumPy"),
        ("pandas", "Pandas"), 
        ("matplotlib", "Matplotlib"),
        ("streamlit", "Streamlit"),
        ("plotly", "Plotly")
    ]
    
    all_good = True
    for module, name in test_imports:
        try:
            __import__(module)
            print(f"   ✅ {name}")
        except ImportError:
            print(f"   ❌ {name} - Failed to import")
            all_good = False
    
    return all_good

def create_config_file():
    """Create configuration file"""
    print("\n⚙️ Creating configuration file...")
    
    config_content = '''# Smart Traffic Management System Configuration
# config/settings.py

# Database settings
DATABASE_PATH = "data/traffic_data.db"

# Video processing settings
DEFAULT_VIDEO_PATH = "data/videos/traffic_sample.mp4"
CAMERA_INDEX = 0  # Default camera (0 for built-in, 1 for external)

# Detection parameters
MIN_VEHICLE_AREA = 1000
MAX_VEHICLE_AREA = 50000
DETECTION_CONFIDENCE = 0.5

# Signal timing constraints (seconds)
MIN_GREEN_TIME = 15
MAX_GREEN_TIME = 90
YELLOW_TIME = 3
ALL_RED_TIME = 2

# Performance thresholds
HIGH_CONGESTION_THRESHOLD = 50  # vehicles
EFFICIENCY_WARNING_THRESHOLD = 60  # percent

# System settings
AUTO_CLEANUP_DAYS = 90  # days to keep data
LOG_LEVEL = "INFO"

# Dashboard settings
DASHBOARD_PORT = 8501
AUTO_REFRESH_INTERVAL = 10  # seconds

# Intersection configuration
DEFAULT_INTERSECTION_ID = "intersection_001"
INTERSECTION_NAME = "Main St & Highway 101"
LOCATION_COORDINATES = (20.2961, 85.8245)  # Bhubaneswar coordinates
'''
    
    config_path = "config/settings.py"
    with open(config_path, 'w') as f:
        f.write(config_content)
    
    print(f"   ✅ Created: {config_path}")

def create_sample_data():
    """Create sample data for testing"""
    print("\n📊 Creating sample data...")
    
    # Create a simple test script
    test_script = '''# test_detection.py - Quick test script
import cv2
import numpy as np

def create_test_video():
    """Create a simple test video with moving rectangles (cars)"""
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter('data/videos/test_traffic.mp4', fourcc, 30.0, (640, 480))
    
    print("🎥 Creating test video...")
    
    for frame_num in range(300):  # 10 seconds at 30fps
        # Create blank frame
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        frame.fill(50)  # Gray background
        
        # Draw road lines
        cv2.line(frame, (0, 240), (640, 240), (255, 255, 255), 2)
        cv2.line(frame, (320, 0), (320, 480), (255, 255, 255), 2)
        
        # Draw moving "vehicles"
        for i in range(3):
            x = (frame_num * 2 + i * 100) % 700 - 60
            y = 200 + i * 50
            if 0 <= x <= 580:
                cv2.rectangle(frame, (x, y), (x + 60, y + 30), (0, 255, 0), -1)
        
        out.write(frame)
    
    out.release()
    print("✅ Test video created: data/videos/test_traffic.mp4")

if __name__ == "__main__":
    create_test_video()
'''
    
    with open("create_test_video.py", 'w') as f:
        f.write(test_script)
    
    print("   ✅ Created: create_test_video.py")
    print("   💡 Run 'python create_test_video.py' to create test video")

def create_run_scripts():
    """Create convenient run scripts"""
    print("\n🚀 Creating run scripts...")
    
    # Windows batch file
    windows_script = '''@echo off
echo Starting Smart Traffic Management System...
cd /d "%~dp0"
python src/main.py %*
pause
'''
    
    with open("run_system.bat", 'w') as f:
        f.write(windows_script)
    
    # Unix shell script  
    unix_script = '''#!/bin/bash
echo "🚦 Starting Smart Traffic Management System..."
cd "$(dirname "$0")"
python3 src/main.py "$@"
'''
    
    with open("run_system.sh", 'w') as f:
        f.write(unix_script)
    
    # Make shell script executable
    try:
        os.chmod("run_system.sh", 0o755)
    except:
        pass  # Windows doesn't need chmod
    
    # Dashboard launcher
    dashboard_script = '''#!/usr/bin/env python3
import subprocess
import sys
import os

print("🌐 Starting Traffic Management Dashboard...")
os.chdir(os.path.dirname(os.path.abspath(__file__)))

try:
    subprocess.run([sys.executable, "-m", "streamlit", "run", "src/dashboard.py"])
except KeyboardInterrupt:
    print("\\n👋 Dashboard stopped")
except FileNotFoundError:
    print("❌ Streamlit not found. Please install: pip install streamlit")
'''
    
    with open("run_dashboard.py", 'w') as f:
        f.write(dashboard_script)
    
    print("   ✅ Created: run_system.bat")
    print("   ✅ Created: run_system.sh") 
    print("   ✅ Created: run_dashboard.py")

def show_next_steps():
    """Show next steps to user"""
    print("\n" + "🎯" + "="*60 + "🎯")
    print("                    SETUP COMPLETE!")
    print("🎯" + "="*60 + "🎯")
    
    print("\n📋 NEXT STEPS:")
    print("1. Get a traffic video:")
    print("   • Download from YouTube (search 'traffic intersection')")
    print("   • Save as: data/videos/traffic_sample.mp4")
    print("   • OR create test video: python create_test_video.py")
    print("   • OR use your webcam (no video needed)")
    
    print("\n2. Test the system:")
    print("   • Basic test: python src/vehicle_detector.py")
    print("   • Full system: python src/main.py")
    print("   • With video: python src/main.py --video data/videos/your_video.mp4")
    print("   • Dashboard: python run_dashboard.py")
    
    print("\n3. Keyboard controls (when running):")
    print("   • 'q' - Quit system")
    print("   • 'p' - Pause/Resume")
    print("   • 'e' - Emergency mode") 
    print("   • 'a' - Toggle auto/manual")
    print("   • 'r' - Reset system")
    
    print("\n4. View results:")
    print("   • Live video with detections")
    print("   • Real-time signal optimization")
    print("   • Traffic data in database")
    print("   • Web dashboard for monitoring")
    
    print("\n📞 Need help? Check:")
    print("   • docs/ folder for documentation")
    print("   • GitHub issues for problems")
    print("   • Video tutorials online")
    
    print("\n")