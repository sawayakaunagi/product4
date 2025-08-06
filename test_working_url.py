#!/usr/bin/env python3
"""
Test script to verify data extraction from working company detail URL
"""

import os
import sys
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def setup_driver():
    """Setup Chrome WebDriver"""
    chrome_options = Options()
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--window-size=1920,1080')
    # chrome_options.add_argument('--headless')  # Comment out for debugging
    
    driver = webdriver.Chrome(options=chrome_options)
    return driver

def extract_company_data(driver):
    """Extract company data using working page structure"""
    data = {
        'company_name': 'N/A',
        'phone_number': 'N/A', 
        'industry': 'N/A',
        'new_graduate_hires': 'N/A'
    }
    
    try:
        # Company name - based on working page structure
        name_selectors = [
            'div.heading1-inner-left h1',  # Primary selector from working page
            'h1',
            '.companyName',
            '.heading1 h1'
        ]
        
        for selector in name_selectors:
            try:
                element = driver.find_element(By.CSS_SELECTOR, selector)
                if element.text.strip():
                    data['company_name'] = element.text.strip()
                    logger.info(f"Found company name: {data['company_name']}")
                    break
            except NoSuchElementException:
                continue
        
        # Phone number - based on working page structure
        phone_selectors = [
            "//th[contains(text(), '本社電話番号')]/following-sibling::td",  # Exact match from working page
            "//th[contains(text(), '電話')]/following-sibling::td",
            "//dt[contains(text(), '電話')]/following-sibling::dd"
        ]
        
        for xpath in phone_selectors:
            try:
                element = driver.find_element(By.XPATH, xpath)
                if element.text.strip():
                    data['phone_number'] = element.text.strip()
                    logger.info(f"Found phone number: {data['phone_number']}")
                    break
            except NoSuchElementException:
                continue
        
        # Industry - based on working page structure
        industry_selectors = [
            "div.heading2 .category ul li span.noLink",  # Primary selector from working page
            "//th[contains(text(), '業種')]/following-sibling::td",
            ".category ul li span",
            ".heading2 .category ul li span"
        ]
        
        industries = []
        for selector in industry_selectors:
            try:
                if selector.startswith('//'):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for element in elements:
                    if element.text.strip():
                        industries.append(element.text.strip())
                
                if industries:
                    data['industry'] = ', '.join(industries[:3])  # Limit to first 3 industries
                    logger.info(f"Found industries: {data['industry']}")
                    break
            except NoSuchElementException:
                continue
        
        # New graduate hires - based on working page structure
        hires_selectors = [
            "//div[contains(text(), '過去3年間の新卒採用者数')]/following-sibling::div//table",  # From working page
            "//th[contains(text(), '過去') and contains(text(), '新卒')]/following-sibling::td",
            "//th[contains(text(), '採用実績')]/following-sibling::td",
            ".recruitData .recruitDataItem table"
        ]
        
        for selector in hires_selectors:
            try:
                if selector.startswith('//'):
                    element = driver.find_element(By.XPATH, selector)
                else:
                    element = driver.find_element(By.CSS_SELECTOR, selector)
                if element.text.strip():
                    # Extract numeric data from table or text
                    text = element.text.strip()
                    data['new_graduate_hires'] = text[:200]  # Limit length
                    logger.info(f"Found hiring data: {data['new_graduate_hires'][:50]}...")
                    break
            except NoSuchElementException:
                continue
                
    except Exception as e:
        logger.error(f"Error extracting company data: {e}")
        
    return data

def main():
    """Test data extraction from working URL"""
    working_url = "https://job.mynavi.jp/27/pc/search/corp212109/outline.html"
    
    driver = setup_driver()
    
    try:
        logger.info(f"Opening working URL: {working_url}")
        driver.get(working_url)
        
        # Wait for page to load
        WebDriverWait(driver, 15).until(
            EC.any_of(
                EC.presence_of_element_located((By.CSS_SELECTOR, "main")),
                EC.presence_of_element_located((By.CSS_SELECTOR, "div#corpInfo")),
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.corpInfo")),
                EC.presence_of_element_located((By.CSS_SELECTOR, "h1"))
            )
        )
        
        logger.info("Page loaded successfully")
        
        # Extract data
        data = extract_company_data(driver)
        
        # Display results
        logger.info("=== EXTRACTION RESULTS ===")
        for key, value in data.items():
            logger.info(f"{key}: {value}")
        
        # Check if extraction was successful
        success_count = sum(1 for value in data.values() if value != 'N/A')
        logger.info(f"Successfully extracted {success_count}/4 fields")
        
        if success_count >= 2:
            logger.info("✅ Data extraction test PASSED")
            return True
        else:
            logger.warning("❌ Data extraction test FAILED")
            return False
            
    except Exception as e:
        logger.error(f"Test failed: {e}")
        return False
        
    finally:
        driver.quit()

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
