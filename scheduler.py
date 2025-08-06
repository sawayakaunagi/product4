#!/usr/bin/env python3
"""
Scheduler for Mynavi 2027 Scraper
Supports both manual execution and cron-based scheduling
"""

import argparse
import schedule
import time
import logging
from datetime import datetime
from mynavi_scraper import MynaviScraper
from config import MYNAVI_CONFIG, GOOGLE_SHEETS_CONFIG

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def run_scraper():
    """Execute the scraper"""
    try:
        logger.info(f"Starting scheduled scraper run at {datetime.now()}")
        
        config = {
            **MYNAVI_CONFIG,
            **GOOGLE_SHEETS_CONFIG
        }
        
        scraper = MynaviScraper(config)
        scraper.run()
        
        logger.info(f"Scheduled scraper run completed at {datetime.now()}")
        
    except Exception as e:
        logger.error(f"Error in scheduled run: {e}")

def main():
    parser = argparse.ArgumentParser(description='Mynavi 2027 Scraper Scheduler')
    parser.add_argument('--mode', choices=['manual', 'cron'], default='manual',
                       help='Execution mode: manual (run once) or cron (scheduled)')
    parser.add_argument('--schedule', default='daily',
                       choices=['hourly', 'daily', 'weekly'],
                       help='Schedule frequency for cron mode')
    parser.add_argument('--time', default='09:00',
                       help='Time to run daily schedule (HH:MM format)')
    
    args = parser.parse_args()
    
    if args.mode == 'manual':
        logger.info("Running scraper in manual mode")
        run_scraper()
    
    elif args.mode == 'cron':
        logger.info(f"Starting scraper in cron mode with {args.schedule} schedule")
        
        if args.schedule == 'hourly':
            schedule.every().hour.do(run_scraper)
        elif args.schedule == 'daily':
            schedule.every().day.at(args.time).do(run_scraper)
        elif args.schedule == 'weekly':
            schedule.every().week.at(args.time).do(run_scraper)
        
        logger.info("Scheduler started. Press Ctrl+C to stop.")
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            logger.info("Scheduler stopped by user")

if __name__ == "__main__":
    main()
