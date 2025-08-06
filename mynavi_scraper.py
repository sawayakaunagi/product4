#!/usr/bin/env python3
"""
Mynavi 2027 Company Data Scraper to Google Sheets
Extracts company information from Mynavi 2027 search results and outputs to Google Sheets.
"""

import os
import json
import time
import logging
from typing import List, Dict, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import gspread
from google.oauth2.service_account import Credentials

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('mynavi_scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MynaviScraper:
    def __init__(self, config: Dict):
        self.config = config
        self.driver = None
        self.wait = None
        self.gc = None
        self.worksheet = None
        self.logger = logger  # グローバルloggerをインスタンス属性として設定
        
    def setup_browser(self):
        """Initialize Chrome browser with appropriate options"""
        chrome_options = Options()
        chrome_options.add_argument('--headless')  # Run in background
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
        
        self.driver = webdriver.Chrome(options=chrome_options)
        self.wait = WebDriverWait(self.driver, 10)
        logger.info("Browser initialized successfully")
        
    def setup_google_sheets(self):
        """Initialize Google Sheets connection"""
        try:
            # Try to load credentials from file first, then environment
            creds_dict = None
            
            # Try credentials.json file first
            credentials_file = os.path.join(os.path.dirname(__file__), 'credentials.json')
            if os.path.exists(credentials_file):
                with open(credentials_file, 'r') as f:
                    creds_dict = json.load(f)
                logger.info("Loaded Google credentials from credentials.json")
            else:
                # Fallback to environment variable
                service_account_json = os.getenv('GOOGLE_SERVICE_JSON')
                if service_account_json:
                    if service_account_json.startswith('{'):
                        creds_dict = json.loads(service_account_json)
                    else:
                        with open(service_account_json, 'r') as f:
                            creds_dict = json.load(f)
                    logger.info("Loaded Google credentials from environment variable")
            
            if not creds_dict:
                logger.warning("No Google credentials found, skipping Google Sheets")
                self.gc = None
                self.worksheet = None
                return
            
            # Set up credentials and authorize
            scopes = [
                'https://www.googleapis.com/auth/spreadsheets',
                'https://www.googleapis.com/auth/drive'
            ]
            credentials = Credentials.from_service_account_info(creds_dict, scopes=scopes)
            self.gc = gspread.authorize(credentials)
            
            # Open the specified spreadsheet and worksheet
            spreadsheet = self.gc.open_by_key(self.config['GSHEET_ID'])
            try:
                self.worksheet = spreadsheet.worksheet(self.config['SHEET_NAME'])
            except gspread.WorksheetNotFound:
                # Create the worksheet if it doesn't exist
                self.worksheet = spreadsheet.add_worksheet(
                    title=self.config['SHEET_NAME'], 
                    rows=1000, 
                    cols=10
                )
                # Add headers
                self.worksheet.append_row(self.config['HEADERS'])
                logger.info(f"Created new worksheet: {self.config['SHEET_NAME']}")
            
            logger.info("Google Sheets connection established successfully")
            
        except Exception as e:
            logger.error(f"Failed to setup Google Sheets: {e}")
            # Don't raise exception, continue without Google Sheets
            self.gc = None
            self.worksheet = None
    
    def extract_company_data_from_detail_page(self) -> Optional[Dict[str, str]]:
        """Extract company data from detail page following YAML specification"""
        try:
            data = {}
            
            # Extract company name (following YAML spec: h1[id*='corp'][class*='Name'], h1[class*='corp'][class*='name'])
            try:
                name_selectors = [
                    "h1[id*='corp'][class*='Name']",
                    "h1[class*='corp'][class*='name']",
                    "h1#corpName",
                    "h1.corpName",
                    "h1[id*='corp']",
                    "h1[class*='corp']"
                ]
                name_element = None
                for selector in name_selectors:
                    try:
                        name_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                        break
                    except NoSuchElementException:
                        continue
                
                data['name'] = name_element.text.strip() if name_element else "N/A"
            except Exception:
                data['name'] = "N/A"
            
            # Extract phone number (following YAML spec: xpath=//th[contains(normalize-space(.),'電話')]/following-sibling::td[1])
            try:
                phone_xpath = "//th[contains(normalize-space(.),'電話')]/following-sibling::td[1]"
                phone_element = self.driver.find_element(By.XPATH, phone_xpath)
                data['phone'] = phone_element.text.strip() if phone_element else "N/A"
            except NoSuchElementException:
                # Fallback selectors
                try:
                    phone_element = self.driver.find_element(By.XPATH, "//th[contains(text(),'電話')]/following-sibling::td[1]")
                    data['phone'] = phone_element.text.strip() if phone_element else "N/A"
                except NoSuchElementException:
                    data['phone'] = "N/A"
            
            # Extract industry (following YAML spec: xpath=//th[contains(normalize-space(.),'業種')]/following-sibling::td[1])
            try:
                industry_xpath = "//th[contains(normalize-space(.),'業種')]/following-sibling::td[1]"
                industry_element = self.driver.find_element(By.XPATH, industry_xpath)
                data['industry'] = industry_element.text.strip() if industry_element else "N/A"
            except NoSuchElementException:
                data['industry'] = "N/A"
            
            # Extract hiring data
            try:
                hires_xpath = "//th[contains(.,'過去') and contains(.,'新卒')]/following-sibling::td[1]"
                hires_element = self.driver.find_element(By.XPATH, hires_xpath)
                data['hires3y'] = hires_element.text.strip() if hires_element else "N/A"
            except NoSuchElementException:
                data['hires3y'] = "N/A"
            
            return data
            
        except Exception as e:
            logger.error(f"Error extracting company data: {e}")
            return None
    
    def extract_company_data(self):
        """Extract company data from detail page using actual HTML structure"""
        data = {
            'company_name': 'N/A',
            'phone_number': 'N/A', 
            'industry': 'N/A',
            'new_graduate_hires': 'N/A'
        }
        
        try:
            # Extract company name - actual structure: div.heading1-inner-left h1
            try:
                element = self.driver.find_element(By.CSS_SELECTOR, "div.heading1-inner-left h1")
                if element.text.strip():
                    data['company_name'] = element.text.strip()
                    logger.info(f"Extracted company name: {data['company_name']}")
            except NoSuchElementException:
                # Fallback selectors
                for selector in ['h1', '.companyName', '.heading1 h1']:
                    try:
                        element = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if element.text.strip():
                            data['company_name'] = element.text.strip()
                            logger.info(f"Extracted company name (fallback): {data['company_name']}")
                            break
                    except NoSuchElementException:
                        continue
            
            # Extract phone number - actual structure: td#corpDescDtoListDescText220
            try:
                element = self.driver.find_element(By.CSS_SELECTOR, "td#corpDescDtoListDescText220")
                if element.text.strip():
                    data['phone_number'] = element.text.strip()
                    logger.info(f"Extracted phone number: {data['phone_number']}")
            except NoSuchElementException:
                # Fallback XPath selectors
                phone_xpaths = [
                    "//th[contains(text(), '本社電話番号')]/following-sibling::td",
                    "//th[contains(text(), '電話')]/following-sibling::td"
                ]
                for xpath in phone_xpaths:
                    try:
                        element = self.driver.find_element(By.XPATH, xpath)
                        if element.text.strip():
                            data['phone_number'] = element.text.strip()
                            logger.info(f"Extracted phone number (fallback): {data['phone_number']}")
                            break
                    except NoSuchElementException:
                        continue
            
            # Extract industry - actual structure: div.heading2 .category ul li span.noLink
            try:
                elements = self.driver.find_elements(By.CSS_SELECTOR, "div.heading2 .category ul li span.noLink")
                industries = []
                for element in elements:
                    if element.text.strip():
                        industries.append(element.text.strip())
                
                if industries:
                    data['industry'] = ', '.join(industries[:3])  # Limit to first 3
                    logger.info(f"Extracted industries: {data['industry']}")
            except NoSuchElementException:
                logger.warning("Could not extract industry information")
            
            # Extract new graduate hires - look for recruitment data tables
            try:
                # Look for the recruitment data section
                recruitment_selectors = [
                    "//div[contains(text(), '過去3年間の新卒採用者数')]/following-sibling::*//table",
                    "//h2[contains(text(), '採用実績')]/following-sibling::*//table",
                    "table.recruitmentTable",
                    ".recruitData table"
                ]
                
                for selector in recruitment_selectors:
                    try:
                        if selector.startswith('//'):
                            element = self.driver.find_element(By.XPATH, selector)
                        else:
                            element = self.driver.find_element(By.CSS_SELECTOR, selector)
                        
                        if element.text.strip():
                            # Extract table data and format it
                            table_text = element.text.strip()
                            # Clean up the text and limit length
                            cleaned_text = ' '.join(table_text.split())[:200]
                            data['new_graduate_hires'] = cleaned_text
                            logger.info(f"Extracted recruitment data: {data['new_graduate_hires'][:50]}...")
                            break
                    except NoSuchElementException:
                        continue
                        
                # If no table found, try to find any recruitment-related text
                if data['new_graduate_hires'] == 'N/A':
                    try:
                        element = self.driver.find_element(By.XPATH, "//text()[contains(., '採用') or contains(., '新卒')]")
                        if element:
                            data['new_graduate_hires'] = "採用情報あり（詳細は企業ページ参照）"
                            logger.info("Found recruitment information (general)")
                    except:
                        pass
                        
            except Exception as e:
                logger.warning(f"Could not extract recruitment data: {e}")
                    
        except Exception as e:
            logger.error(f"Error extracting company data: {e}")
            
        # Log final extraction results
        logger.info(f"Final extraction results: {data}")
        return data
    
    def scrape_all_pages(self):
        """Main scraping method using direct search URL (Maker×Sales×Hyogo)"""
        page_count = 0
        total_companies = 0
        
        try:
            # 1. Open search results page directly
            search_url = self.config['start_url']
            logger.info(f"Opening direct search URL: {search_url}")
            self.driver.get(search_url)
            
            # Wait for search result area to load
            try:
                self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div#searchResultArea")))
                logger.info("Search results loaded successfully")
                time.sleep(3)  # Wait for dynamic content
            except TimeoutException:
                logger.warning("Search result area not found, trying alternative selectors")
                # Try alternative selectors
                alternative_selectors = [".searchResultArea", "div.boxSearchresultEach.corp", "body"]
                for selector in alternative_selectors:
                    try:
                        self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                        logger.info(f"Page loaded with alternative selector: {selector}")
                        break
                    except TimeoutException:
                        continue
            
            # Main page processing loop
            while True:
                page_count += 1
                logger.info(f"Processing page {page_count}")
                
                # Get company cards using new YAML specification
                try:
                    company_cards = self.driver.find_elements(By.CSS_SELECTOR, "div.boxSearchresultEach.corp")
                    logger.info(f"Found {len(company_cards)} company cards on page {page_count}")
                except Exception as e:
                    logger.error(f"Error finding company cards: {e}")
                    company_cards = []
                
                if not company_cards:
                    logger.warning("No company cards found on this page")
                    # Enhanced debugging
                    try:
                        self.driver.save_screenshot(f"debug_page_{page_count}.png")
                        logger.info(f"Debug screenshot saved: debug_page_{page_count}.png")
                        
                        # Save page HTML for analysis
                        with open(f"debug_page_{page_count}.html", "w", encoding="utf-8") as f:
                            f.write(self.driver.page_source)
                        logger.info(f"Debug page HTML saved: debug_page_{page_count}.html")
                        
                        # Check if we're on the right page
                        page_title = self.driver.title
                        current_url = self.driver.current_url
                        logger.info(f"Current page title: {page_title}")
                        logger.info(f"Current URL: {current_url}")
                        
                    except Exception as debug_error:
                        logger.error(f"Debug error: {debug_error}")
                    
                    break
                
                # Process each company card (limit to 5 companies)
                max_companies = min(5, len(company_cards))
                logger.info(f"Processing {max_companies} companies")
                
                for i in range(max_companies):
                    try:
                        # Re-find cards to avoid stale element reference
                        company_cards = self.driver.find_elements(By.CSS_SELECTOR, "div.boxSearchresultEach.corp")
                        
                        if i >= len(company_cards):
                            logger.warning(f"Card index {i} out of range, skipping")
                            break
                            
                        card = company_cards[i]
                        
                        # Find detail link with multiple strategies
                        detail_url = None
                        try:
                            # Strategy 1: Look for specific outline.html links
                            link_selectors = [
                                'a[href*="outline.html"]',
                                'a[href*="/search/corp"]',
                                'a[href*="corpinfo"]',
                                'a'  # Fallback to any link
                            ]
                            
                            for selector in link_selectors:
                                try:
                                    links = card.find_elements(By.CSS_SELECTOR, selector)
                                    for link in links:
                                        href = link.get_attribute('href')
                                        if href and ('outline.html' in href or '/search/corp' in href):
                                            detail_url = href
                                            logger.info(f"Processing company {i+1}/{max_companies}: {detail_url}")
                                            break
                                    if detail_url:
                                        break
                                except NoSuchElementException:
                                    continue
                            
                            if not detail_url:
                                logger.warning(f"No valid detail link found in card {i+1}")
                                continue
                                
                        except Exception as e:
                            logger.error(f"Error finding detail link in card {i+1}: {e}")
                            continue
                        
                        # Navigate to detail page with URL validation and fallback
                        success = False
                        
                        # Try original URL first
                        try:
                            self.driver.get(detail_url)
                            
                            # Check if page loaded successfully (not 404)
                            WebDriverWait(self.driver, 5).until(
                                EC.any_of(
                                    EC.presence_of_element_located((By.CSS_SELECTOR, "main")),
                                    EC.presence_of_element_located((By.CSS_SELECTOR, "div#corpInfo")),
                                    EC.presence_of_element_located((By.CSS_SELECTOR, "div.corpInfo")),
                                    EC.presence_of_element_located((By.CSS_SELECTOR, "h1"))
                                )
                            )
                            
                            # Check if it's an error page
                            if "error" not in self.driver.find_element(By.TAG_NAME, "body").get_attribute("class").lower():
                                success = True
                                logger.info(f"Successfully loaded detail page: {detail_url}")
                            else:
                                logger.warning(f"Detail page is error page: {detail_url}")
                                
                        except (TimeoutException, NoSuchElementException):
                            logger.warning(f"Failed to load detail page: {detail_url}")
                        
                        # If original URL failed, try alternative URL patterns
                        if not success:
                            logger.info(f"Trying alternative URL patterns for company {i+1}")
                            
                            # Extract corp ID from original URL
                            import re
                            corp_id_match = re.search(r'corp(\d+)', detail_url)
                            if corp_id_match:
                                corp_id = corp_id_match.group(1)
                                
                                # Try different URL patterns
                                alternative_urls = [
                                    f"https://job.mynavi.jp/27/pc/search/corp{corp_id}/outline.html",
                                    f"https://job.mynavi.jp/27/pc/corpinfo/displayCorpInfo/index?corpId={corp_id}",
                                    f"https://job.mynavi.jp/27/pc/search/corp{corp_id}/"
                                ]
                                
                                for alt_url in alternative_urls:
                                    try:
                                        logger.info(f"Trying alternative URL: {alt_url}")
                                        self.driver.get(alt_url)
                                        
                                        WebDriverWait(self.driver, 5).until(
                                            EC.any_of(
                                                EC.presence_of_element_located((By.CSS_SELECTOR, "main")),
                                                EC.presence_of_element_located((By.CSS_SELECTOR, "div#corpInfo")),
                                                EC.presence_of_element_located((By.CSS_SELECTOR, "div.corpInfo")),
                                                EC.presence_of_element_located((By.CSS_SELECTOR, "h1"))
                                            )
                                        )
                                        
                                        # Check if it's not an error page
                                        body_class = self.driver.find_element(By.TAG_NAME, "body").get_attribute("class") or ""
                                        if "error" not in body_class.lower():
                                            success = True
                                            detail_url = alt_url  # Update URL for logging
                                            logger.info(f"Successfully loaded alternative URL: {alt_url}")
                                            break
                                            
                                    except (TimeoutException, NoSuchElementException):
                                        continue
                        
                        if not success:
                            logger.warning(f"All URL attempts failed for company {i+1}, skipping")
                            continue
                            
                        # Debug: Save first successful company's detail page for analysis
                        if i == 0:
                            with open(f"debug_detail_page_{page_count}_{i+1}.html", "w", encoding="utf-8") as f:
                                f.write(self.driver.page_source)
                            logger.info(f"Debug detail page HTML saved: debug_detail_page_{page_count}_{i+1}.html")
                            
                            self.driver.save_screenshot(f"debug_detail_page_{page_count}_{i+1}.png")
                            logger.info(f"Debug detail page screenshot saved: debug_detail_page_{page_count}_{i+1}.png")
                        
                        # Page is already successfully loaded, proceed to data extraction
                        logger.info(f"Detail page loaded successfully, proceeding to data extraction for company {i+1}")
                        
                        # Extract company data with enhanced error handling
                        try:
                            logger.info(f"Starting data extraction for company {i+1}")
                            data = self.extract_company_data()
                            logger.info(f"Data extraction completed for company {i+1}: {data}")
                            
                            if data and data['company_name'] and data['company_name'] != 'N/A':
                                logger.info(f"Successfully extracted data for: {data['company_name']}")
                                
                                # Add to Google Sheets
                                try:
                                    self.add_to_sheets(data)
                                    logger.info(f"Data added to sheets for company {i+1}: {data['company_name']}")
                                except Exception as sheets_error:
                                    logger.error(f"Error adding to sheets for company {i+1}: {sheets_error}")
                                
                            else:
                                logger.warning(f"Failed to extract valid data for company {i+1}. Data: {data}")
                                
                        except Exception as extraction_error:
                            logger.error(f"Error during data extraction for company {i+1}: {extraction_error}")
                            import traceback
                            logger.error(f"Traceback: {traceback.format_exc()}")
                        
                        # Go back to search results
                        self.driver.back()
                        time.sleep(2)
                        
                        # Wait for search results to load
                        try:
                            WebDriverWait(self.driver, 10).until(
                                EC.presence_of_element_located((By.CSS_SELECTOR, "div#searchResultArea"))
                            )
                        except TimeoutException:
                            logger.warning("Search result area not found after going back")
                        
                    except Exception as e:
                        logger.error(f"Error processing company {i+1}: {e}")
                        try:
                            self.driver.back()
                            time.sleep(2)
                        except:
                            pass
                        continue
                
                # Check for next page (following YAML spec)
                try:
                    next_button = self.driver.find_element(By.CSS_SELECTOR, "li.pagerNext:not(.isDisabled) a")
                    if next_button:
                        logger.info(f"Moving to page {page_count + 1}")
                        next_button.click()
                        time.sleep(3)
                        
                        # Wait for new page to load
                        WebDriverWait(self.driver, 10).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, "div#searchResultArea"))
                        )
                    else:
                        logger.info("No more pages available (next button disabled)")
                        break
                except NoSuchElementException:
                    logger.info("No more pages available (next button not found)")
                    break
                except Exception as e:
                    logger.error(f"Error navigating to next page: {e}")
                    break
                    
        except Exception as e:
            logger.error(f"Error in scraping process: {e}")
            raise
        
        logger.info(f"✅ 完了：{total_companies} 社をSheets に追記しました")
        return total_companies
    
    def set_search_conditions(self):
        """Set search conditions via UI automation (業種=メーカー, 職種=営業, エリア=兵庫)"""
        try:
            # Wait for search form to be available
            time.sleep(2)
            
            # Set 業種 (Industry) = メーカー
            try:
                industry_select = self.driver.find_element(By.CSS_SELECTOR, "select[name='indust'], select[name='industry']")
                industry_options = industry_select.find_elements(By.TAG_NAME, "option")
                for option in industry_options:
                    if "メーカー" in option.text or "製造" in option.text:
                        option.click()
                        logger.info(f"Selected industry: {option.text}")
                        break
                else:
                    logger.warning("Industry option 'メーカー' not found")
            except NoSuchElementException:
                logger.warning("Industry select element not found")
            
            time.sleep(1)
            
            # Set 職種 (Job Type) = 営業
            try:
                job_select = self.driver.find_element(By.CSS_SELECTOR, "select[name='job'], select[name='occupation']")
                job_options = job_select.find_elements(By.TAG_NAME, "option")
                for option in job_options:
                    if "営業" in option.text:
                        option.click()
                        logger.info(f"Selected job type: {option.text}")
                        break
                else:
                    logger.warning("Job type option '営業' not found")
            except NoSuchElementException:
                logger.warning("Job type select element not found")
            
            time.sleep(1)
            
            # Set エリア (Area) = 兵庫
            try:
                area_select = self.driver.find_element(By.CSS_SELECTOR, "select[name='area'], select[name='location']")
                area_options = area_select.find_elements(By.TAG_NAME, "option")
                for option in area_options:
                    if "兵庫" in option.text:
                        option.click()
                        logger.info(f"Selected area: {option.text}")
                        break
                else:
                    logger.warning("Area option '兵庫' not found")
            except NoSuchElementException:
                logger.warning("Area select element not found")
            
            time.sleep(1)
            logger.info("Search conditions set successfully")
            
        except Exception as e:
            logger.error(f"Error setting search conditions: {e}")
            # Continue anyway - use default conditions
    
    def execute_search(self):
        """Execute search by clicking search button"""
        try:
            # Look for search button with various possible selectors
            search_button_selectors = [
                "button:contains('検索')",
                "input[type='submit'][value*='検索']",
                "button[type='submit']",
                "input[type='submit']",
                ".search-button",
                "#search-btn",
                "button.btn-search"
            ]
            
            search_executed = False
            for selector in search_button_selectors:
                try:
                    if ":contains" in selector:
                        # Use XPath for text-based search
                        search_button = self.driver.find_element(By.XPATH, "//button[contains(text(),'検索')]")
                    else:
                        search_button = self.driver.find_element(By.CSS_SELECTOR, selector)
                    
                    if search_button.is_displayed() and search_button.is_enabled():
                        search_button.click()
                        logger.info(f"Search executed using selector: {selector}")
                        search_executed = True
                        break
                except NoSuchElementException:
                    continue
            
            if not search_executed:
                logger.warning("Search button not found, trying to submit form")
                # Try to submit any form on the page
                try:
                    form = self.driver.find_element(By.TAG_NAME, "form")
                    form.submit()
                    logger.info("Search executed by form submission")
                except NoSuchElementException:
                    logger.error("No form found to submit")
            
            time.sleep(3)  # Wait for search to execute
            
        except Exception as e:
            logger.error(f"Error executing search: {e}")
    
    def navigate_to_search_page(self):
        """Navigate from main page to company search page"""
        try:
            # Look for company search link or button
            search_link_selectors = [
                "a[href*='corpinfo']",
                "a[href*='searchCorp']",
                "a:contains('企業検索')",
                "a:contains('企業を探す')",
                "a:contains('企業情報')",
                ".corp-search",
                "#corp-search",
                "button:contains('企業検索')"
            ]
            
            navigation_successful = False
            for selector in search_link_selectors:
                try:
                    if ":contains" in selector:
                        # Use XPath for text-based search
                        if "企業検索" in selector:
                            search_link = self.driver.find_element(By.XPATH, "//a[contains(text(),'企業検索')]")
                        elif "企業を探す" in selector:
                            search_link = self.driver.find_element(By.XPATH, "//a[contains(text(),'企業を探す')]")
                        elif "企業情報" in selector:
                            search_link = self.driver.find_element(By.XPATH, "//a[contains(text(),'企業情報')]")
                        else:
                            continue
                    else:
                        search_link = self.driver.find_element(By.CSS_SELECTOR, selector)
                    
                    if search_link.is_displayed() and search_link.is_enabled():
                        search_link.click()
                        logger.info(f"Navigated to search page using selector: {selector}")
                        navigation_successful = True
                        time.sleep(3)  # Wait for navigation
                        break
                except NoSuchElementException:
                    continue
            
            if not navigation_successful:
                logger.warning("Could not find search page link, trying direct URL")
                # Try direct navigation to search page
                search_url = "https://job.mynavi.jp/27/pc/corpinfo/searchCorpListByGenCond/index/"
                self.driver.get(search_url)
                time.sleep(3)
            
            # Wait for search page to load
            try:
                self.wait.until(EC.any_of(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "select[name='indust']")),
                    EC.presence_of_element_located((By.CSS_SELECTOR, "form")),
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                ))
                logger.info("Search page loaded successfully")
            except TimeoutException:
                logger.warning("Search page elements not found")
            
        except Exception as e:
            logger.error(f"Error navigating to search page: {e}")
    
    # UI操作関連のメソッドは直接検索URLアプローチでは不要のため削除
    
    def load_existing_companies(self):
        """Load existing company names from spreadsheet for duplicate checking"""
        try:
            if not self.worksheet:
                logger.warning("No worksheet available, cannot load existing companies")
                self.existing_companies = set()
                return
            
            # Get all values from the first column (company names)
            company_names = self.worksheet.col_values(1)
            
            # Skip header row if it exists
            if company_names and ('会社名' in company_names[0] or 'Company' in company_names[0]):
                company_names = company_names[1:]
            
            # Store normalized company names for enhanced duplicate checking
            self.existing_companies = set()
            for name in company_names:
                if name.strip():
                    normalized_name = self.normalize_company_name(name)
                    if normalized_name:
                        self.existing_companies.add(normalized_name)
            
            logger.info(f"Loaded {len(self.existing_companies)} existing companies from spreadsheet")
            
        except Exception as e:
            logger.error(f"Error loading existing companies: {e}")
            self.existing_companies = set()
    
    def normalize_company_name(self, company_name: str) -> str:
        """Normalize company name for consistent duplicate checking"""
        if not company_name:
            return ""
        
        import re
        
        # Convert to lowercase and strip whitespace
        normalized = company_name.lower().strip()
        
        # Remove 【】brackets and contents (e.g., 【旧：...】)
        normalized = re.sub(r'【[^】]*】', '', normalized)
        
        # Remove [] brackets and contents
        normalized = re.sub(r'\[[^\]]*\]', '', normalized)
        
        # Remove () brackets and contents if they contain common indicators
        normalized = re.sub(r'\([^)]*(?:株式会社|有限会社|合同会社|合資会社|合名会社|プライム|スタンダード|グロース|東証|上場)[^)]*\)', '', normalized)
        
        # Convert full-width to half-width
        full_to_half = str.maketrans(
            'ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ０１２３４５６７８９（）',
            'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789()'
        )
        normalized = normalized.translate(full_to_half)
        
        # Remove extra spaces and special characters
        normalized = re.sub(r'\s+', '', normalized)
        
        # Remove company type indicators at the beginning AND end
        prefixes_suffixes = [
            '株式会社', '有限会社', '合同会社', '合資会社', '合名会社', 
            '(株)', '(有)', '㈱', '㈲', '(同)', '(資)', '(名)'
        ]
        
        # Remove prefixes (at the beginning)
        for prefix in prefixes_suffixes:
            if normalized.startswith(prefix.lower()):
                normalized = normalized[len(prefix):].strip()
                break
        
        # Remove suffixes (at the end)
        for suffix in prefixes_suffixes:
            if normalized.endswith(suffix.lower()):
                normalized = normalized[:-len(suffix)].strip()
                break
        
        # Remove any remaining parentheses
        normalized = re.sub(r'[()（）]', '', normalized)
        
        # Final cleanup: remove extra spaces
        normalized = re.sub(r'\s+', '', normalized)
        
        return normalized
    
    def is_company_duplicate(self, company_name: str) -> bool:
        """Check if company already exists using pre-loaded data with enhanced normalization"""
        try:
            if not hasattr(self, 'existing_companies'):
                # Fallback to direct check if existing_companies not loaded
                self.load_existing_companies()
            
            # Normalize the company name for comparison
            normalized_name = self.normalize_company_name(company_name)
            
            if not normalized_name:
                return False
            
            # Debug logging for normalization
            is_duplicate = normalized_name in self.existing_companies
            if is_duplicate:
                logger.debug(f"Duplicate detected - Original: '{company_name}' -> Normalized: '{normalized_name}'")
            else:
                logger.debug(f"New company - Original: '{company_name}' -> Normalized: '{normalized_name}'")
            
            # Check against normalized existing companies
            return is_duplicate
            
        except Exception as e:
            logger.error(f"Error checking for duplicate company: {e}")
            # If there's an error checking, allow the addition to be safe
            return False
    
    def add_to_sheets(self, data: Dict[str, str]):
        """Append company data to Google Sheet with duplicate check"""
        try:
            company_name = data.get('company_name', 'N/A').strip()
            
            # Skip if company name is empty or N/A
            if not company_name or company_name == 'N/A':
                logger.warning("Skipping entry with empty or N/A company name")
                return False
            
            row = [
                company_name,
                data.get('phone_number', 'N/A'),
                data.get('industry', 'N/A'),
                data.get('new_graduate_hires', 'N/A')
            ]
            
            if self.worksheet:
                # Check for duplicates by company name
                if self.is_company_duplicate(company_name):
                    logger.info(f"Company already exists, skipping: {company_name}")
                    return False
                
                self.worksheet.append_row(row)
                logger.info(f"Added new company to Google Sheet: {row}")
                
                # Add to existing companies set to prevent future duplicates
                if hasattr(self, 'existing_companies'):
                    normalized_name = self.normalize_company_name(company_name)
                    if normalized_name:
                        self.existing_companies.add(normalized_name)
                
                return True
            else:
                logger.info(f"Google Sheets not available, data prepared: {row}")
                return False
        except Exception as e:
            logger.error(f"Error appending to sheet: {e}")
            return False
    
    def scrape_with_limit(self, search_url, max_companies=None):
        """Scrape companies with optional limit for web interface"""
        results = []
        page_count = 0
        total_processed = 0
        duplicates_skipped = 0
        new_companies_added = 0
        
        try:
            # Load existing companies from spreadsheet before starting
            logger.info("Loading existing companies from spreadsheet...")
            self.load_existing_companies()
            
            # Open the search URL
            logger.info(f"Opening search URL: {search_url}")
            self.driver.get(search_url)
            time.sleep(3)
            
            # Main page processing loop
            while True:
                page_count += 1
                logger.info(f"Processing page {page_count}")
                
                # Get company cards using new YAML specification
                try:
                    company_cards = self.driver.find_elements(By.CSS_SELECTOR, "div.boxSearchresultEach.corp")
                    logger.info(f"Found {len(company_cards)} company cards on page {page_count}")
                except Exception as e:
                    logger.error(f"Error finding company cards: {e}")
                    company_cards = []
                
                if not company_cards:
                    logger.warning("No company cards found on this page")
                    break
                
                # Determine how many companies to process on this page
                companies_to_process = len(company_cards)
                if max_companies:
                    remaining = max_companies - total_processed
                    companies_to_process = min(companies_to_process, remaining)
                
                logger.info(f"Processing {companies_to_process} companies")
                
                for i in range(companies_to_process):
                    current_index = total_processed + i + 1
                    
                    try:
                        # Re-find cards to avoid stale element reference
                        company_cards = self.driver.find_elements(By.CSS_SELECTOR, "div.boxSearchresultEach.corp")
                        
                        if i >= len(company_cards):
                            logger.warning(f"Card index {i} out of range, skipping")
                            break
                            
                        card = company_cards[i]
                        
                        # Find detail link with multiple strategies
                        detail_url = None
                        try:
                            # Strategy 1: Look for specific outline.html links
                            link_selectors = [
                                'a[href*="outline.html"]',
                                'a[href*="/search/corp"]',
                                'a[href*="corpinfo"]',
                                'a'  # Fallback to any link
                            ]
                            
                            for selector in link_selectors:
                                try:
                                    links = card.find_elements(By.CSS_SELECTOR, selector)
                                    for link in links:
                                        href = link.get_attribute('href')
                                        if href and ('outline.html' in href or '/search/corp' in href):
                                            detail_url = href
                                            break
                                    if detail_url:
                                        break
                                except NoSuchElementException:
                                    continue
                            
                            if not detail_url:
                                logger.warning(f"No valid detail link found in card {current_index}")
                                continue
                                
                        except Exception as e:
                            logger.error(f"Error finding detail link in card {current_index}: {e}")
                            continue
                        
                        # Try to get company name from card before accessing detail page
                        company_name_preview = None
                        try:
                            # Try to extract company name from the card itself
                            name_selectors = [
                                'h3 a',
                                '.corpName a',
                                '.companyName',
                                'a[href*="outline.html"]',
                                'a[href*="corpinfo"]'
                            ]
                            
                            for name_selector in name_selectors:
                                try:
                                    name_element = card.find_element(By.CSS_SELECTOR, name_selector)
                                    company_name_preview = name_element.text.strip()
                                    if company_name_preview:
                                        break
                                except NoSuchElementException:
                                    continue
                        except Exception as e:
                            logger.debug(f"Could not extract company name from card {current_index}: {e}")
                        
                        # Check for duplicate before accessing detail page
                        if company_name_preview and self.is_company_duplicate(company_name_preview):
                            duplicates_skipped += 1
                            logger.info(f"Duplicate company skipped before detail access ({duplicates_skipped}): {company_name_preview}")
                            continue
                        
                        # Log progress with total count if available
                        if max_companies:
                            logger.info(f"Processing company {current_index}/{max_companies}: {detail_url}")
                            if company_name_preview:
                                logger.info(f"  Company preview: {company_name_preview}")
                        else:
                            logger.info(f"Processing company {current_index}: {detail_url}")
                            if company_name_preview:
                                logger.info(f"  Company preview: {company_name_preview}")
                        
                        # Navigate to detail page with URL validation and fallback
                        success = False
                        
                        # Try original URL first
                        try:
                            self.driver.get(detail_url)
                            
                            # Check if page loaded successfully (not 404)
                            WebDriverWait(self.driver, 5).until(
                                EC.any_of(
                                    EC.presence_of_element_located((By.CSS_SELECTOR, "main")),
                                    EC.presence_of_element_located((By.CSS_SELECTOR, "div#corpInfo")),
                                    EC.presence_of_element_located((By.CSS_SELECTOR, "div.corpInfo")),
                                    EC.presence_of_element_located((By.CSS_SELECTOR, "h1"))
                                )
                            )
                            
                            # Check if it's an error page
                            body_class = self.driver.find_element(By.TAG_NAME, "body").get_attribute("class") or ""
                            if "error" not in body_class.lower():
                                success = True
                                logger.info(f"Successfully loaded detail page: {detail_url}")
                            else:
                                logger.warning(f"Detail page is error page: {detail_url}")
                                
                        except (TimeoutException, NoSuchElementException):
                            logger.warning(f"Failed to load detail page: {detail_url}")
                        
                        if success:
                            # Page loaded successfully, proceed to data extraction
                            logger.info(f"Detail page loaded successfully, proceeding to data extraction for company {current_index}")
                            
                            # Extract company data
                            try:
                                logger.info(f"Starting data extraction for company {current_index}")
                                data = self.extract_company_data()
                                logger.info(f"Data extraction completed for company {current_index}: {data}")
                                
                                if data and data['company_name'] and data['company_name'] != 'N/A':
                                    # Try to add to sheets with duplicate check
                                    added_successfully = self.add_to_sheets(data)
                                    
                                    if added_successfully:
                                        results.append(data)
                                        new_companies_added += 1
                                        logger.info(f"New company added to sheets ({new_companies_added}): {data['company_name']}")
                                    else:
                                        duplicates_skipped += 1
                                        logger.info(f"Duplicate company skipped ({duplicates_skipped}): {data['company_name']}")
                                        # Still add to results for display purposes
                                        results.append(data)
                                else:
                                    logger.warning(f"Failed to extract valid data for company {current_index}. Data: {data}")
                            except Exception as e:
                                logger.error(f"Error during data extraction for company {current_index}: {e}")
                                continue
                        
                        # Go back to search results
                        self.driver.back()
                        time.sleep(2)
                        
                        # Wait for search results to reload
                        try:
                            WebDriverWait(self.driver, 10).until(
                                EC.presence_of_element_located((By.CSS_SELECTOR, "div.boxSearchresultEach.corp"))
                            )
                        except TimeoutException:
                            logger.warning("Search result area not found after going back")
                            break
                        
                    except Exception as e:
                        logger.error(f"Error processing company {current_index}: {e}")
                        continue
                
                total_processed += companies_to_process
                
                # Check if we've reached the limit
                if max_companies and total_processed >= max_companies:
                    logger.info(f"Reached maximum company limit: {max_companies}")
                    break
                
                # Check for next page (only if we haven't reached the limit)
                try:
                    next_button = self.driver.find_element(By.CSS_SELECTOR, "a.next, a[title*='次'], a[href*='page='], .pagination a:last-child")
                    if next_button and next_button.is_enabled():
                        logger.info(f"Moving to page {page_count + 1}")
                        next_button.click()
                        time.sleep(3)
                    else:
                        logger.info("No more pages available (next button disabled)")
                        break
                except:
                    logger.info("No more pages available (next button not found)")
                    break
                    
        except Exception as e:
            logger.error(f"Error during scraping: {e}")
        
        # Log final statistics with duplicate information
        logger.info(f"✅ スクレイピング完了統計:")
        logger.info(f"   - 処理した企業数: {len(results)} 社")
        logger.info(f"   - 新規追加: {new_companies_added} 社")
        logger.info(f"   - 重複スキップ: {duplicates_skipped} 社 (事前チェック含む)")
        logger.info(f"   - 処理ページ数: {page_count} ページ")
        if hasattr(self, 'existing_companies'):
            logger.info(f"   - 既存企業数: {len(self.existing_companies)} 社")
        
        return results
    
    def run(self):
        """Main execution method"""
        try:
            logger.info("Starting Mynavi scraper")
            
            # Setup browser
            self.setup_browser()
            self.setup_google_sheets()
            
            # Use direct search URL approach
            self.scrape_all_pages()
            
        except Exception as e:
            logger.error(f"Error during execution: {e}")
        finally:
            if self.driver:
                self.driver.quit()
                logger.info("Browser closed")


def main():
    """Main function to run the scraper"""
    config = {
        'start_url': "https://job.mynavi.jp/27/pc/corpinfo/searchCorpListByGenCond/index/?cond=FW:/IC:2,4,5,6,7,8,9,10,11,12,13,14,16,18,20,63,64,67/LICM:1/func=PCTopQuickSearch&showNum=1000",
        'GSHEET_ID': "11BbRxwnaxnkViASKFLC-pwad2sE3Up2l5yDOqbMZNs0",
        'SHEET_NAME': "企業リストマイナビ2027",
        'HEADERS': ["会社名", "電話番号", "業種", "新卒採用 (直近3年)"]
    }
    
    scraper = MynaviScraper(config)
    scraper.run()

if __name__ == "__main__":
    main()
