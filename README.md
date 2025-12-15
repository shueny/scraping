# 網頁爬蟲工具

一個功能完整的網頁爬蟲工具，支援多個網址輸入，可指定 class name 或 element 來提取內容。

## 功能特點

- ✅ 支援多個網址同時爬取
- ✅ 可根據 CSS class 名稱提取內容
- ✅ 可根據 HTML 元素名稱提取內容
- ✅ 支援組合條件（element + class + id）
- ✅ 支援 JSON 格式輸出
- ✅ 錯誤處理和進度顯示

## 安裝

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本用法

#### 1. 使用 class name 提取

```bash
python web_scraper.py --urls https://example.com --class "title"
```

#### 2. 使用 element 名稱提取

```bash
python web_scraper.py --urls https://example.com --element "div"
```

#### 3. 組合使用 element + class

```bash
python web_scraper.py --urls https://example.com --element "div" --class "content"
```

#### 4. 多個網址

```bash
python web_scraper.py --urls https://example.com https://example2.com --class "title"
```

#### 5. JSON 格式輸出

```bash
python web_scraper.py --urls https://example.com --class "title" --json
```

#### 6. 使用 id 屬性過濾

```bash
python web_scraper.py --urls https://example.com --element "div" --id "main-content"
```

### 參數說明

- `--urls` / `-u`: 一個或多個要爬取的網址（必需）
- `--class` / `-c`: 要提取的 CSS class 名稱
- `--element` / `-e`: 要提取的 HTML 元素名稱（如 div, p, a, span 等）
- `--id`: 元素的 id 屬性（與 --element 一起使用）
- `--json` / `-j`: 以 JSON 格式輸出結果
- `--timeout` / `-t`: 請求超時時間（秒），預設為 10

## 輸出格式

### 文字格式（預設）

```
============================================================
網址: https://example.com
============================================================
類型: class
選擇器: title
找到 3 個符合條件的元素

[1] 標題一

[2] 標題二

[3] 標題三
```

### JSON 格式

```json
{
  "https://example.com": {
    "type": "class",
    "selector": "title",
    "count": 3,
    "results": [
      "標題一",
      "標題二",
      "標題三"
    ]
  }
}
```

## 範例

### 範例 1: 爬取新聞標題

```bash
python web_scraper.py --urls https://news.example.com --class "news-title"
```

### 範例 2: 爬取所有連結

```bash
python web_scraper.py --urls https://example.com --element "a"
```

### 範例 3: 爬取特定 div 元素

```bash
python web_scraper.py --urls https://example.com --element "div" --class "article-content"
```

## 注意事項

1. 某些網站可能有反爬蟲機制，請遵守網站的 robots.txt 和使用條款
2. 建議適當設定 `--timeout` 參數以避免長時間等待
3. 對於需要 JavaScript 渲染的動態網頁，此工具可能無法正確提取內容（建議使用 Selenium）

## 授權

MIT License

