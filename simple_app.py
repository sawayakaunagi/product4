#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simple Mynavi Scraper Flask App
シンプルなMynaviスクレイパーWebアプリ
"""

import os
import json
import csv
import tempfile
import threading
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
from flask_socketio import SocketIO, emit
from mynavi_scraper import MynaviScraper
import logging

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('simple_scraper.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Flask アプリケーション初期化
app = Flask(__name__)
app.config['SECRET_KEY'] = 'mynavi_simple_scraper_2027'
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

class SimpleWebHandler:
    """シンプルなWeb版スクレイピング処理ハンドラー"""
    
    def __init__(self):
        self.scraper = None
    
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
            
            socketio.emit('scraping_update', scraping_status)
            
            # 設定辞書を作成
            scraper_config = {
                'start_url': search_url,
                'base_url': "https://job.mynavi.jp",
                'timeout': 15,
                'delay_between_requests': 2,
                'GSHEET_ID': "11BbRxwnaxnkViASKFLC-pwad2sE3Up2l5yDOqbMZNs0",
                'SHEET_NAME': "メーカー営業兵庫",
                'HEADERS': ["会社名", "電話番号", "業種", "新卒採用(直近3年)"],
                'headless': True,
                'window_size': (1920, 1080),
                'user_agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
            }
            
            # スクレイパー初期化
            self.scraper = MynaviScraper(scraper_config)
            
            # ブラウザとGoogle Sheetsの初期化
            self.scraper.setup_browser()
            self.scraper.setup_google_sheets()
            
            # 重複チェック用：既存データの事前読み込み
            logger.info("🔍 既存データを読み込み中...")
            self.scraper.load_existing_companies()
            
            if hasattr(self.scraper, 'existing_companies'):
                logger.info(f"📊 既存企業数: {len(self.scraper.existing_companies)}社")
                socketio.emit('log', f"📊 既存企業数: {len(self.scraper.existing_companies)}社")
            else:
                logger.warning("⚠️ 既存企業データの読み込みに失敗")
                socketio.emit('log', "⚠️ 既存企業データの読み込みに失敗")
            
            # スクレイピング実行
            results = self.scraper.scrape_with_limit(search_url, company_count)
            
            # 完了ステータス更新
            scraping_status.update({
                'is_running': False,
                'progress': 100,
                'message': f'完了: {len(results)}社の情報を取得しました',
                'results': results
            })
            
            socketio.emit('scraping_complete', scraping_status)
            logger.info(f"Simple web scraping completed: {len(results)} companies")
            
        except Exception as e:
            logger.error(f"Simple web scraping error: {e}")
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

# グローバルハンドラーインスタンス
web_handler = SimpleWebHandler()

@app.route('/')
def index():
    """メインページ"""
    return render_template('simple_index.html')

@app.route('/api/start_scraping', methods=['POST'])
def start_scraping():
    """スクレイピング開始API"""
    try:
        data = request.get_json()
        search_url = data.get('search_url', '').strip()
        company_count_str = data.get('company_count', '10')
        
        # URL検証
        if not search_url or 'mynavi.jp' not in search_url:
            return jsonify({'success': False, 'error': '有効なMynaviのURLを入力してください'}), 400
        
        # 企業数検証
        try:
            company_count = int(company_count_str)
            if company_count < 1 or company_count > 1000:
                return jsonify({'success': False, 'error': '企業数は1〜1000の範囲で指定してください'}), 400
        except ValueError:
            return jsonify({'success': False, 'error': '企業数は数値で入力してください'}), 400
        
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
    """結果をCSVでダウンロード（UTF-8とShift-JIS両対応）"""
    try:
        if not scraping_status['results']:
            return jsonify({'error': 'ダウンロード可能な結果がありません'}), 400
        
        # UTF-8 BOM付きCSVファイル作成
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
    emit('status', scraping_status)

@socketio.on('disconnect')
def handle_disconnect():
    """WebSocket切断時"""
    logger.info('Client disconnected from WebSocket')

if __name__ == '__main__':
    logger.info("Starting Simple Mynavi Web Scraper...")
    port = int(os.environ.get('PORT', 8000))
    socketio.run(app, debug=False, host='0.0.0.0', port=port)
