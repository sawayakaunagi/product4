#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mynavi 2027 Web Scraper - Flask Web Application
Web版Mynaviスクレイパー
"""

import os
import re
import json
import logging
import threading
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
from flask_socketio import SocketIO, emit
from mynavi_scraper import MynaviScraper
import tempfile
import csv
import config

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('web_scraper.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Flask アプリケーション初期化
app = Flask(__name__)
app.config['SECRET_KEY'] = 'mynavi_scraper_secret_key_2027'
socketio = SocketIO(app, cors_allowed_origins="*")

# グローバル変数
scraping_status = {
    'is_running': False,
    'progress': 0,
    'total_companies': 0,
    'current_company': 0,
    'message': '',
    'results': [],
    'error': None
}

class WebScrapingHandler:
    """Web版スクレイピング処理ハンドラー"""
    
    def __init__(self):
        self.scraper = None
        
    def validate_mynavi_url(self, url):
        """Mynavi URLの妥当性チェック"""
        if not url:
            return False, "URLが入力されていません"
        
        if not url.startswith('https://job.mynavi.jp/'):
            return False, "有効なMynavi URLではありません"
        
        # 検索結果URLのパターンチェック
        if 'searchCorpListByGenCond' not in url and 'search' not in url:
            return False, "検索結果URLではありません"
        
        return True, "OK"
    
    def validate_company_count(self, count_str):
        """企業数の妥当性チェック"""
        try:
            count = int(count_str)
            if count <= 0:
                return False, "企業数は1以上の数値を入力してください"
            if count > 1000:
                return False, "企業数は1000以下で入力してください"
            return True, count
        except ValueError:
            return False, "企業数は数値で入力してください"
    
    def start_scraping(self, search_url, company_count):
        """スクレイピング開始"""
        global scraping_status
        
        try:
            # ステータス初期化
            scraping_status.update({
                'is_running': True,
                'progress': 0,
                'total_companies': company_count,
                'current_company': 0,
                'message': 'スクレイピングを開始しています...',
                'results': [],
                'error': None
            })
            
            # WebSocketで進捗通知
            socketio.emit('scraping_update', scraping_status)
            
            # 設定辞書を作成（MynaviScraperが期待するキー名で作成）
            scraper_config = {
                'start_url': search_url,
                'base_url': config.MYNAVI_CONFIG['base_url'],
                'timeout': config.MYNAVI_CONFIG['timeout'],
                'delay_between_requests': config.MYNAVI_CONFIG['delay_between_requests'],
                'GSHEET_ID': config.GOOGLE_SHEETS_CONFIG['GSHEET_ID'],
                'SHEET_NAME': config.GOOGLE_SHEETS_CONFIG['SHEET_NAME'],
                'HEADERS': config.GOOGLE_SHEETS_CONFIG['HEADERS'],
                'SERVICE_ACCOUNT_JSON_ENV': config.GOOGLE_SHEETS_CONFIG['SERVICE_ACCOUNT_JSON_ENV'],
                'headless': config.BROWSER_CONFIG['headless'],
                'window_size': config.BROWSER_CONFIG['window_size'],
                'user_agent': config.BROWSER_CONFIG['user_agent']
            }
            
            # スクレイパー初期化
            self.scraper = MynaviScraper(scraper_config)
            
            # カスタムログハンドラーを追加
            web_handler = WebLogHandler()
            self.scraper.logger.addHandler(web_handler)
            
            # ブラウザとGoogle Sheetsの初期化
            self.scraper.setup_browser()
            self.scraper.setup_google_sheets()
            
            # スクレイピング実行（企業数制限付き）
            results = self.scraper.scrape_with_limit(search_url, company_count)
            
            # 完了ステータス更新
            scraping_status.update({
                'is_running': False,
                'progress': 100,
                'message': f'完了: {len(results)}社の情報を取得しました',
                'results': results
            })
            
            socketio.emit('scraping_complete', scraping_status)
            logger.info(f"Web scraping completed: {len(results)} companies")
            
        except Exception as e:
            logger.error(f"Web scraping error: {e}")
            scraping_status.update({
                'is_running': False,
                'error': str(e),
                'message': f'エラーが発生しました: {str(e)}'
            })
            socketio.emit('scraping_error', scraping_status)
        finally:
            # ブラウザのクリーンアップ
            if hasattr(self, 'scraper') and self.scraper and hasattr(self.scraper, 'driver') and self.scraper.driver:
                try:
                    self.scraper.driver.quit()
                    logger.info("Browser closed successfully")
                except Exception as cleanup_error:
                    logger.warning(f"Error closing browser: {cleanup_error}")

class WebLogHandler(logging.Handler):
    """WebSocket経由でログを送信するハンドラー"""
    
    def emit(self, record):
        global scraping_status
        
        log_message = self.format(record)
        
        # 進捗情報を抽出
        if "Processing company" in log_message:
            # "Processing company 3/5" のような形式から進捗を抽出
            match = re.search(r'Processing company (\d+)/(\d+)', log_message)
            if match:
                current = int(match.group(1))
                total = int(match.group(2))
                scraping_status.update({
                    'current_company': current,
                    'progress': int((current / total) * 100),
                    'message': f'{current}/{total}社目を処理中...'
                })
                socketio.emit('scraping_update', scraping_status)
        
        elif "Successfully extracted data for:" in log_message:
            company_name = log_message.split("Successfully extracted data for: ")[-1]
            scraping_status['message'] = f'{company_name} の情報を取得しました'
            socketio.emit('scraping_update', scraping_status)

# グローバルハンドラーインスタンス
web_handler = WebScrapingHandler()

@app.route('/')
def index():
    """メインページ"""
    return render_template('index.html')

@app.route('/api/start_scraping', methods=['POST'])
def start_scraping():
    """スクレイピング開始API"""
    try:
        data = request.get_json()
        search_url = data.get('search_url', '').strip()
        company_count_str = data.get('company_count', '').strip()
        
        # URL検証
        url_valid, url_message = web_handler.validate_mynavi_url(search_url)
        if not url_valid:
            return jsonify({'success': False, 'error': url_message}), 400
        
        # 企業数検証
        count_valid, count_result = web_handler.validate_company_count(company_count_str)
        if not count_valid:
            return jsonify({'success': False, 'error': count_result}), 400
        
        company_count = count_result
        
        # 既に実行中の場合はエラー
        if scraping_status['is_running']:
            return jsonify({'success': False, 'error': 'スクレイピングが既に実行中です'}), 400
        
        # バックグラウンドでスクレイピング開始
        thread = threading.Thread(
            target=web_handler.start_scraping,
            args=(search_url, company_count)
        )
        thread.daemon = True
        thread.start()
        
        return jsonify({'success': True, 'message': 'スクレイピングを開始しました'})
        
    except Exception as e:
        logger.error(f"Start scraping API error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/status')
def get_status():
    """スクレイピング状況取得API"""
    return jsonify(scraping_status)

@app.route('/api/download_csv')
def download_csv():
    """結果をCSVでダウンロード"""
    try:
        if not scraping_status['results']:
            return jsonify({'error': 'ダウンロード可能な結果がありません'}), 400
        
        # 一時CSVファイル作成（UTF-8 BOM付きで確実に開けるように）
        temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv', encoding='utf-8-sig', newline='')
        
        writer = csv.writer(temp_file, quoting=csv.QUOTE_ALL)
        # ヘッダー行
        writer.writerow(['会社名', '電話番号', '業種', '新卒採用(直近3年)'])
        
        # データ行
        for result in scraping_status['results']:
            writer.writerow([
                str(result.get('company_name', 'N/A')).strip(),
                str(result.get('phone_number', 'N/A')).strip(),
                str(result.get('industry', 'N/A')).strip(),
                str(result.get('new_graduate_hires', 'N/A')).strip()
            ])
        
        temp_file.close()
        
        # ファイル名生成
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'mynavi_companies_{timestamp}.csv'
        
        return send_file(
            temp_file.name,
            as_attachment=True,
            download_name=filename,
            mimetype='text/csv; charset=utf-8'
        )
        
    except Exception as e:
        logger.error(f"CSV download error: {e}")
        return jsonify({'error': str(e)}), 500

@socketio.on('connect')
def handle_connect():
    """WebSocket接続時"""
    logger.info('Client connected to WebSocket')
    emit('connected', {'message': 'WebSocket接続が確立されました'})

@socketio.on('disconnect')
def handle_disconnect():
    """WebSocket切断時"""
    logger.info('Client disconnected from WebSocket')

if __name__ == '__main__':
    # 環境変数チェック
    if not os.getenv('GOOGLE_SERVICE_JSON'):
        logger.warning("GOOGLE_SERVICE_JSON environment variable not set")
    
    logger.info("Starting Mynavi Web Scraper...")
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
