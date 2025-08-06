#!/bin/bash
# Activation script for Mynavi 2027 Scraper

# Activate virtual environment
source venv/bin/activate

# Check if arguments are provided
if [ $# -eq 0 ]; then
    echo "Usage: ./run.sh [script] [options]"
    echo ""
    echo "Available scripts:"
    echo "  test         - Run setup tests"
    echo "  scraper      - Run the main scraper"
    echo "  scheduler    - Run the scheduler (add --mode and other options)"
    echo ""
    echo "Examples:"
    echo "  ./run.sh test"
    echo "  ./run.sh scraper"
    echo "  ./run.sh scheduler --mode manual"
    echo "  ./run.sh scheduler --mode cron --schedule daily --time 09:00"
    exit 1
fi

case "$1" in
    "test")
        python3 test_setup.py
        ;;
    "scraper")
        python3 mynavi_scraper.py
        ;;
    "scheduler")
        shift  # Remove first argument
        python3 scheduler.py "$@"
        ;;
    *)
        echo "Unknown script: $1"
        echo "Available scripts: test, scraper, scheduler"
        exit 1
        ;;
esac
