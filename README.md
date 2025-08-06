# Mynavi 2027 Company Data Scraper

マイナビ2027の検索結果から企業データ（会社名、電話番号、業種、過去3年間の新卒採用者数）を抽出し、Google Sheetsに出力するWebスクレイパーです。

## 機能

- マイナビ2027の企業検索結果から自動的にデータを抽出
- Google Sheetsへの自動出力
- 手動実行とスケジュール実行（cron）の両方に対応
- エラーハンドリングとログ機能
- 複数のCSSセレクターとXPathによる堅牢なデータ抽出

## 必要な環境

- Python 3.7以上
- Google Chrome ブラウザ
- Google Service Account（Google Sheets API用）

## セットアップ

### 1. 依存関係のインストール

```bash
# 自動セットアップ（推奨）
python setup.py

# または手動でインストール
pip install -r requirements.txt
```

### 2. Google Service Accountの設定

1. [Google Cloud Console](https://console.cloud.google.com/)でプロジェクトを作成
2. Google Sheets APIとGoogle Drive APIを有効化
3. Service Accountを作成してJSONキーをダウンロード
4. 環境変数を設定：

```bash
# 方法1: JSONファイルのパスを指定
export GOOGLE_SERVICE_JSON="/path/to/your/service-account.json"

# 方法2: JSON内容を直接指定
export GOOGLE_SERVICE_JSON='{"type": "service_account", "project_id": "your-project", ...}'
```

### 3. Google Sheetsの準備

1. 新しいGoogle Sheetsを作成
2. Service AccountのメールアドレスにSheetの編集権限を付与
3. SheetのIDを`config.py`または環境変数で設定

## 使用方法

### 手動実行

```bash
# 基本的な実行
python mynavi_scraper.py

# スケジューラー経由での手動実行
python scheduler.py --mode manual
```

### スケジュール実行

```bash
# 毎日9:00に実行
python scheduler.py --mode cron --schedule daily --time 09:00

# 毎時実行
python scheduler.py --mode cron --schedule hourly

# 毎週実行
python scheduler.py --mode cron --schedule weekly --time 09:00
```

## 設定

### config.py での設定

```python
# Google Sheets設定
GOOGLE_SHEETS_CONFIG = {
    'GSHEET_ID': "your-google-sheet-id",
    'SHEET_NAME': "企業リストマイナビ2027",
    'HEADERS': ["会社名", "電話番号", "業種", "新卒採用 (直近3年)"]
}

# Mynavi検索URL設定
MYNAVI_CONFIG = {
    'start_url': "https://job.mynavi.jp/27/pc/corpinfo/searchCorpListByGenCond/index/...",
    'timeout': 10,
    'delay_between_requests': 2
}
```

### 環境変数

- `GOOGLE_SERVICE_JSON`: Google Service AccountのJSONファイルパスまたは内容
- `GSHEET_ID`: Google SheetsのID（オプション、config.pyで設定済み）
- `SHEET_NAME`: シート名（オプション、config.pyで設定済み）

## ファイル構成

```
mynavi_scraper/
├── mynavi_scraper.py    # メインスクレイパー
├── scheduler.py         # スケジューラー
├── config.py           # 設定ファイル
├── setup.py            # セットアップスクリプト
├── requirements.txt    # Python依存関係
├── README.md          # このファイル
└── mynavi_scraper.log # ログファイル（実行後に作成）
```

## 抽出されるデータ

| フィールド | 説明 |
|-----------|------|
| 会社名 | 企業の正式名称 |
| 電話番号 | 企業の代表電話番号 |
| 業種 | 企業の業種分類 |
| 新卒採用 (直近3年) | 過去3年間の新卒採用者数 |

## ログ

- 実行ログは `mynavi_scraper.log` に保存されます
- コンソールにもリアルタイムでログが表示されます
- ログレベル: INFO, WARNING, ERROR

## トラブルシューティング

### ChromeDriverエラー

```bash
# ChromeDriverを手動で更新
pip install --upgrade webdriver-manager
```

### Google Sheets接続エラー

1. Service AccountのJSONファイルが正しく設定されているか確認
2. Google Sheets APIが有効になっているか確認
3. Service AccountにSheetへのアクセス権限があるか確認

### データ抽出エラー

- マイナビのページ構造が変更された可能性があります
- `mynavi_scraper.py`内のCSSセレクターとXPathを更新してください

## 注意事項

- このスクレイパーは教育・研究目的で作成されています
- マイナビの利用規約を遵守してください
- 過度なアクセスを避けるため、リクエスト間に適切な間隔を設けています
- 商用利用前には必ずマイナビの許可を得てください

## ライセンス

MIT License

## 貢献

バグ報告や機能改善の提案は、GitHubのIssueでお知らせください。
