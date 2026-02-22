#!/usr/bin/env python3
"""
VTO Studio Setup Script
Helps set up the Virtual Try-On system with all dependencies
"""

import os
import sys
import subprocess
import platform

def print_header(text):
    """Print formatted header"""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60 + "\n")

def print_step(step, text):
    """Print formatted step"""
    print(f"[{step}] {text}")

def check_python_version():
    """Check if Python version is compatible"""
    print_step("✓", "Checking Python version...")
    version = sys.version_info
    
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print(f"❌ Error: Python 3.8+ required. You have Python {version.major}.{version.minor}")
        return False
    
    print(f"   ✓ Python {version.major}.{version.minor}.{version.micro} detected")
    return True

def check_pip():
    """Check if pip is installed"""
    print_step("✓", "Checking pip...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "--version"], 
                      check=True, capture_output=True)
        print("   ✓ pip is installed")
        return True
    except:
        print("❌ Error: pip not found")
        return False

def create_directories():
    """Create necessary directories"""
    print_step("✓", "Creating directories...")
    
    directories = ['data', 'templates', 'static', 'logs']
    
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"   ✓ Created {directory}/")
        else:
            print(f"   ✓ {directory}/ already exists")
    
    return True

def install_dependencies():
    """Install Python dependencies"""
    print_step("✓", "Installing dependencies...")
    
    try:
        # Upgrade pip first
        print("   → Upgrading pip...")
        subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"],
                      check=True, capture_output=True)
        
        # Install requirements
        print("   → Installing packages from requirements.txt...")
        result = subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
                              capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"❌ Error installing dependencies:\n{result.stderr}")
            return False
        
        print("   ✓ All dependencies installed successfully")
        return True
    
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def download_yolo_model():
    """Download YOLO pose model"""
    print_step("✓", "Downloading YOLO model...")
    
    try:
        from ultralytics import YOLO
        
        # This will automatically download the model if not present
        print("   → Downloading yolov8n-pose.pt...")
        model = YOLO('yolov8n-pose.pt')
        print("   ✓ YOLO model downloaded successfully")
        return True
    
    except Exception as e:
        print(f"   ⚠ Warning: Could not download YOLO model: {e}")
        print("   → Model will be downloaded on first run")
        return True  # Not critical for setup

def check_camera():
    """Check if camera is available"""
    print_step("✓", "Checking camera...")
    
    try:
        import cv2
        
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            print("   ✓ Camera detected")
            cap.release()
            return True
        else:
            print("   ⚠ Warning: Camera not detected")
            print("   → Make sure a webcam is connected")
            return True  # Not critical for setup
    
    except Exception as e:
        print(f"   ⚠ Warning: Could not check camera: {e}")
        return True

def create_sample_model():
    """Create a simple fallback 3D model"""
    print_step("✓", "Setting up 3D models...")
    
    model_path = 'data/t_shirt.glb'
    
    if os.path.exists(model_path):
        print(f"   ✓ Model found at {model_path}")
        return True
    
    print("   ℹ No model found - system will use fallback mesh")
    print("   → See 3D_MODEL_GUIDE.md for how to add your own models")
    
    return True

def test_imports():
    """Test if all required packages can be imported"""
    print_step("✓", "Testing package imports...")
    
    packages = [
        'flask',
        'cv2',
        'numpy',
        'open3d',
        'ultralytics',
    ]
    
    all_ok = True
    for package in packages:
        try:
            __import__(package)
            print(f"   ✓ {package}")
        except ImportError:
            print(f"   ❌ {package} - import failed")
            all_ok = False
    
    return all_ok

def create_run_script():
    """Create a convenience script to run the application"""
    print_step("✓", "Creating run script...")
    
    if platform.system() == 'Windows':
        script_name = 'run.bat'
        content = '@echo off\npython app.py\npause'
    else:
        script_name = 'run.sh'
        content = '#!/bin/bash\npython3 app.py'
    
    with open(script_name, 'w') as f:
        f.write(content)
    
    if platform.system() != 'Windows':
        os.chmod(script_name, 0o755)
    
    print(f"   ✓ Created {script_name}")
    return True

def print_next_steps():
    """Print what to do next"""
    print_header("Setup Complete!")
    
    print("📝 Next Steps:\n")
    print("1. (Optional) Add your 3D garment model:")
    print("   - Place GLB file in data/t_shirt.glb")
    print("   - See 3D_MODEL_GUIDE.md for help\n")
    
    print("2. Start the server:")
    if platform.system() == 'Windows':
        print("   - Double-click run.bat")
        print("   - Or run: python app.py\n")
    else:
        print("   - Run: ./run.sh")
        print("   - Or run: python3 app.py\n")
    
    print("3. Open your browser:")
    print("   - Go to: http://localhost:5000\n")
    
    print("4. Allow camera access when prompted\n")
    
    print("💡 Tips:")
    print("   - Read README.md for full documentation")
    print("   - Edit config.py to customize settings")
    print("   - Check 3D_MODEL_GUIDE.md for model resources")
    print("\n" + "=" * 60 + "\n")

def main():
    """Main setup function"""
    print_header("VTO Studio Setup")
    
    print("This script will set up the Virtual Try-On system.\n")
    
    # Run setup steps
    steps = [
        ("Checking Python version", check_python_version),
        ("Checking pip", check_pip),
        ("Creating directories", create_directories),
        ("Installing dependencies", install_dependencies),
        ("Testing imports", test_imports),
        ("Downloading YOLO model", download_yolo_model),
        ("Checking camera", check_camera),
        ("Setting up 3D models", create_sample_model),
        ("Creating run script", create_run_script),
    ]
    
    for step_name, step_func in steps:
        if not step_func():
            print(f"\n❌ Setup failed at: {step_name}")
            print("Please fix the error and run setup again.\n")
            return False
    
    # Print success message
    print_next_steps()
    
    return True

if __name__ == '__main__':
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠ Setup interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
