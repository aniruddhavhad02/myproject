#!/usr/bin/env python3
"""
Cherish Cloud Setup Script
This script sets up and runs the Cherish Cloud application.
"""

import os
import sys
import subprocess
import platform

def run_command(command, shell=True):
    """Run a command and return True if successful"""
    try:
        result = subprocess.run(command, shell=shell, check=True, capture_output=True, text=True)
        print(f"✓ {command}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ {command} failed: {e.stderr}")
        return False

def check_python_version():
    """Check if Python version is 3.8 or higher"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8 or higher is required")
        return False
    print(f"✓ Python {version.major}.{version.minor}.{version.micro}")
    return True

def install_dependencies():
    """Install Python dependencies"""
    print("\n📦 Installing dependencies...")
    
    # Upgrade pip first
    if not run_command(f"{sys.executable} -m pip install --upgrade pip"):
        return False
    
    # Install requirements
    if not run_command(f"{sys.executable} -m pip install -r requirements.txt"):
        print("❌ Failed to install dependencies")
        return False
    
    return True

def setup_nltk_data():
    """Download required NLTK data"""
    print("\n🔤 Setting up NLTK data...")
    
    try:
        import nltk
        nltk.download('punkt', quiet=True)
        nltk.download('stopwords', quiet=True)
        nltk.download('wordnet', quiet=True)
        nltk.download('vader_lexicon', quiet=True)
        print("✓ NLTK data downloaded")
        return True
    except Exception as e:
        print(f"❌ Failed to setup NLTK data: {e}")
        return False

def create_directories():
    """Create necessary directories"""
    print("\n📁 Creating directories...")
    
    dirs = ['uploads', 'logs', 'data']
    for directory in dirs:
        try:
            os.makedirs(directory, exist_ok=True)
            print(f"✓ Created {directory}")
        except Exception as e:
            print(f"❌ Failed to create {directory}: {e}")
            return False
    
    return True

def check_environment():
    """Check if .env file exists"""
    if not os.path.exists('.env'):
        print("⚠️  .env file not found, using default configuration")
        print("   Copy .env.example to .env and customize if needed")
    else:
        print("✓ Environment configuration found")

def main():
    """Main setup function"""
    print("🌟 Cherish Cloud Setup")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        return False
    
    # Install dependencies
    if not install_dependencies():
        return False
    
    # Setup NLTK data
    if not setup_nltk_data():
        return False
    
    # Create directories
    if not create_directories():
        return False
    
    # Check environment
    check_environment()
    
    print("\n" + "=" * 50)
    print("🎉 Setup completed successfully!")
    print("\nTo start the application:")
    print("  python main.py")
    print("\nOr use:")
    print("  python setup.py --run")
    print("\nThen open http://localhost:8000 in your browser")
    
    return True

def run_application():
    """Run the Cherish Cloud application"""
    print("🚀 Starting Cherish Cloud...")
    try:
        import uvicorn
        uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
    except KeyboardInterrupt:
        print("\n👋 Cherish Cloud stopped")
    except Exception as e:
        print(f"❌ Failed to start application: {e}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--run":
        run_application()
    else:
        success = main()
        if success:
            response = input("\nWould you like to start the application now? (y/n): ")
            if response.lower() in ['y', 'yes']:
                print()
                run_application()
        else:
            print("❌ Setup failed. Please check the errors above.")
            sys.exit(1)
