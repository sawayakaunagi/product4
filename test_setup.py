#!/usr/bin/env python3
"""
Test script to verify the setup and configuration
"""

import os
import json
import sys
from pathlib import Path

def test_python_dependencies():
    """Test if all required Python packages are installed"""
    print("Testing Python dependencies...")
    
    required_packages = [
        'selenium',
        'gspread',
        'google.auth',
        'webdriver_manager'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"  ✅ {package}")
        except ImportError:
            print(f"  ❌ {package}")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\nMissing packages: {', '.join(missing_packages)}")
        print("Run: pip install -r requirements.txt")
        return False
    
    return True

def test_chrome_browser():
    """Test if Chrome browser is available"""
    print("\nTesting Chrome browser...")
    
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from webdriver_manager.chrome import ChromeDriverManager
        from selenium.webdriver.chrome.service import Service
        
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        driver.get("https://www.google.com")
        driver.quit()
        
        print("  ✅ Chrome browser and ChromeDriver")
        return True
        
    except Exception as e:
        print(f"  ❌ Chrome browser setup failed: {e}")
        return False

def test_google_credentials():
    """Test Google Service Account credentials"""
    print("\nTesting Google credentials...")
    
    service_account_json = os.getenv('GOOGLE_SERVICE_JSON')
    
    if not service_account_json:
        print("  ❌ GOOGLE_SERVICE_JSON environment variable not set")
        return False
    
    try:
        # Try to parse as JSON
        if service_account_json.startswith('{'):
            creds_dict = json.loads(service_account_json)
        else:
            # Assume it's a file path
            if not os.path.exists(service_account_json):
                print(f"  ❌ Service account file not found: {service_account_json}")
                return False
            
            with open(service_account_json, 'r') as f:
                creds_dict = json.load(f)
        
        # Check required fields
        required_fields = ['type', 'project_id', 'private_key_id', 'private_key', 'client_email']
        for field in required_fields:
            if field not in creds_dict:
                print(f"  ❌ Missing field in service account JSON: {field}")
                return False
        
        print("  ✅ Google Service Account JSON is valid")
        return True
        
    except json.JSONDecodeError as e:
        print(f"  ❌ Invalid JSON in service account: {e}")
        return False
    except Exception as e:
        print(f"  ❌ Error reading service account: {e}")
        return False

def test_google_sheets_connection():
    """Test connection to Google Sheets"""
    print("\nTesting Google Sheets connection...")
    
    try:
        import gspread
        from google.oauth2.service_account import Credentials
        from config import GOOGLE_SHEETS_CONFIG
        
        service_account_json = os.getenv('GOOGLE_SERVICE_JSON')
        if not service_account_json:
            print("  ❌ GOOGLE_SERVICE_JSON not set")
            return False
        
        # Parse credentials
        if service_account_json.startswith('{'):
            creds_dict = json.loads(service_account_json)
        else:
            with open(service_account_json, 'r') as f:
                creds_dict = json.load(f)
        
        # Set up credentials
        scopes = [
            'https://www.googleapis.com/auth/spreadsheets',
            'https://www.googleapis.com/auth/drive'
        ]
        credentials = Credentials.from_service_account_info(creds_dict, scopes=scopes)
        gc = gspread.authorize(credentials)
        
        # Try to open the spreadsheet
        spreadsheet = gc.open_by_key(GOOGLE_SHEETS_CONFIG['GSHEET_ID'])
        print(f"  ✅ Connected to spreadsheet: {spreadsheet.title}")
        
        # Check if worksheet exists
        try:
            worksheet = spreadsheet.worksheet(GOOGLE_SHEETS_CONFIG['SHEET_NAME'])
            print(f"  ✅ Found worksheet: {GOOGLE_SHEETS_CONFIG['SHEET_NAME']}")
        except gspread.WorksheetNotFound:
            print(f"  ⚠️  Worksheet '{GOOGLE_SHEETS_CONFIG['SHEET_NAME']}' not found (will be created)")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Google Sheets connection failed: {e}")
        return False

def test_mynavi_url():
    """Test if Mynavi URL is accessible"""
    print("\nTesting Mynavi URL accessibility...")
    
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from webdriver_manager.chrome import ChromeDriverManager
        from selenium.webdriver.chrome.service import Service
        from config import MYNAVI_CONFIG
        
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        driver.get(MYNAVI_CONFIG['start_url'])
        title = driver.title
        driver.quit()
        
        if 'mynavi' in title.lower() or 'マイナビ' in title:
            print(f"  ✅ Mynavi page accessible: {title}")
            return True
        else:
            print(f"  ⚠️  Page loaded but might not be Mynavi: {title}")
            return True
            
    except Exception as e:
        print(f"  ❌ Mynavi URL test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Mynavi 2027 Scraper Setup")
    print("=" * 50)
    
    tests = [
        test_python_dependencies,
        test_chrome_browser,
        test_google_credentials,
        test_google_sheets_connection,
        test_mynavi_url
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"  ❌ Test failed with exception: {e}")
            results.append(False)
    
    print("\n" + "=" * 50)
    print("Test Results:")
    
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print(f"✅ All tests passed ({passed}/{total})")
        print("\nYour scraper is ready to run!")
        print("Execute with: python mynavi_scraper.py")
    else:
        print(f"⚠️  {passed}/{total} tests passed")
        print("\nPlease fix the failing tests before running the scraper.")
        
        if not results[0]:  # Dependencies
            print("- Install dependencies: pip install -r requirements.txt")
        if not results[1]:  # Chrome
            print("- Install Google Chrome browser")
        if not results[2] or not results[3]:  # Google credentials/sheets
            print("- Set up Google Service Account and GOOGLE_SERVICE_JSON environment variable")
        if not results[4]:  # Mynavi URL
            print("- Check internet connection and Mynavi URL accessibility")

if __name__ == "__main__":
    main()
