#!/usr/bin/env python3
"""
Setup script for Mynavi 2027 Scraper
Installs dependencies and sets up the environment
"""

import subprocess
import sys
import os
from pathlib import Path

def install_requirements():
    """Install Python requirements"""
    try:
        print("Installing Python requirements...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Python requirements installed successfully")
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing requirements: {e}")
        return False
    return True

def setup_chromedriver():
    """Setup ChromeDriver using webdriver-manager"""
    try:
        print("Setting up ChromeDriver...")
        from webdriver_manager.chrome import ChromeDriverManager
        from selenium import webdriver
        from selenium.webdriver.chrome.service import Service
        
        # This will download and setup ChromeDriver automatically
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service)
        driver.quit()
        print("✅ ChromeDriver setup successfully")
    except Exception as e:
        print(f"❌ Error setting up ChromeDriver: {e}")
        return False
    return True

def check_environment():
    """Check if required environment variables are set"""
    print("Checking environment variables...")
    
    required_vars = ['GOOGLE_SERVICE_JSON']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing environment variables: {', '.join(missing_vars)}")
        print("\nPlease set the following environment variables:")
        for var in missing_vars:
            if var == 'GOOGLE_SERVICE_JSON':
                print(f"  {var}: Path to your Google Service Account JSON file or the JSON content as a string")
        return False
    else:
        print("✅ All required environment variables are set")
    return True

def create_sample_env():
    """Create a sample .env file"""
    env_content = """# Mynavi 2027 Scraper Environment Variables
# Copy this file to .env and fill in your actual values

# Google Service Account JSON
# Option 1: Path to JSON file
GOOGLE_SERVICE_JSON=/path/to/your/service-account.json

# Option 2: JSON content as string (escape quotes properly)
# GOOGLE_SERVICE_JSON='{"type": "service_account", "project_id": "your-project", ...}'

# Optional: Custom configuration
# GSHEET_ID=your-google-sheet-id
# SHEET_NAME=your-sheet-name
"""
    
    with open('.env.sample', 'w') as f:
        f.write(env_content)
    print("✅ Created .env.sample file")

def main():
    print("🚀 Setting up Mynavi 2027 Scraper...")
    print("=" * 50)
    
    # Install requirements
    if not install_requirements():
        sys.exit(1)
    
    # Setup ChromeDriver
    if not setup_chromedriver():
        print("⚠️  ChromeDriver setup failed, but you can try running the scraper anyway")
    
    # Create sample environment file
    create_sample_env()
    
    # Check environment
    env_ok = check_environment()
    
    print("\n" + "=" * 50)
    if env_ok:
        print("✅ Setup completed successfully!")
        print("\nYou can now run the scraper:")
        print("  python mynavi_scraper.py")
        print("  python scheduler.py --mode manual")
    else:
        print("⚠️  Setup completed with warnings")
        print("Please set the required environment variables before running the scraper")
        print("See .env.sample for guidance")

if __name__ == "__main__":
    main()
