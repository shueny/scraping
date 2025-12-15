#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
網頁爬蟲工具
支援多個網址輸入，可指定 class name 或 element 來提取內容
"""

import requests
from bs4 import BeautifulSoup
import argparse
import sys
from typing import List, Dict, Any
import json
from urllib.parse import urljoin
import os
import re
import zipfile


class WebScraper:
    """網頁爬蟲類別"""
    
    def __init__(self, timeout: int = 10):
        """
        初始化爬蟲
        
        Args:
            timeout: 請求超時時間（秒）
        """
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def fetch_url(self, url: str) -> BeautifulSoup:
        """
        獲取網頁內容
        
        Args:
            url: 目標網址
            
        Returns:
            BeautifulSoup 物件
            
        Raises:
            Exception: 當請求失敗時
        """
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            response.encoding = response.apparent_encoding
            return BeautifulSoup(response.text, 'html.parser')
        except requests.exceptions.RequestException as e:
            raise Exception(f"無法獲取網頁 {url}: {str(e)}")
    
    def scrape_by_class(self, soup: BeautifulSoup, class_name: str) -> List[str]:
        """
        根據 class name 提取內容
        
        Args:
            soup: BeautifulSoup 物件
            class_name: CSS class 名稱（可為 "js_galleryThumbnail" 或 ".js_galleryThumbnail"）
            
        Returns:
            符合條件的元素內容列表
        """
        # 若使用者傳入 ".className" 形式，自動去掉前面的點
        if class_name.startswith("."):
            class_name = class_name[1:]

        elements = soup.find_all(class_=class_name)
        results = []
        for element in elements:
            # 提取文字內容
            text = element.get_text(strip=True)
            if text:
                results.append(text)
            # 也保存 HTML 結構（可選）
            # results.append(str(element))
        return results

    def scrape_images_by_class(self, soup: BeautifulSoup, class_name: str, base_url: str) -> List[str]:
        """
        根據 class name 提取該區塊中的圖片 URL
        
        Args:
            soup: BeautifulSoup 物件
            class_name: CSS class 名稱（可為 "js_galleryThumbnail" 或 ".js_galleryThumbnail"）
            base_url: 用來處理相對路徑的基底網址
            
        Returns:
            圖片 URL 列表
        """
        # 若使用者傳入 ".className" 形式，自動去掉前面的點
        if class_name.startswith("."):
            class_name = class_name[1:]

        containers = soup.find_all(class_=class_name)
        image_urls: List[str] = []

        def normalize_image_url(url: str) -> str:
            """
            將類似 /Crop320x213、/Crop600x300 等尺寸尾巴移除
            例如:
              https://images.prop24.com/xxx/Crop320x213 -> https://images.prop24.com/xxx
            """
            if not url:
                return url
            # 去掉查詢參數後處理
            base_part, *rest = url.split("?", 1)
            # 注意：這裡的 \d 是真正的數字匹配，不需要再多一層跳脫
            base_part = re.sub(r"/Crop\d+x\d+(?:\.[A-Za-z0-9]+)?$", "", base_part)
            # 再把查詢參數加回去（如果有）
            if rest:
                return base_part + "?" + rest[0]
            return base_part

        # 優先嘗試常見的圖片屬性
        candidate_attrs = ["lazy-src", "data-src", "data-lazy-src", "data-original", "data-image", "src", "href"]

        for container in containers:
            # 1) 先找 container 裡面的 <img> 標籤
            imgs = container.find_all("img")
            if not imgs and container.name == "img":
                # 如果 container 本身就是 <img>
                imgs = [container]

            for img in imgs:
                img_url = None
                for attr in candidate_attrs:
                    if img.get(attr):
                        img_url = img.get(attr)
                        break

                if img_url:
                    # 統一處理協議相對／相對路徑
                    if img_url.startswith("//"):
                        img_url = "https:" + img_url
                    else:
                        img_url = urljoin(base_url, img_url)

                    img_url = normalize_image_url(img_url)

                    image_urls.append(img_url)

            # 2) 某些網站會把圖片網址放在 style 裡的 background-image
            style = container.get("style") or ""
            if "background-image" in style:
                # 粗略抓出 url(...) 裡面的內容
                start = style.find("url(")
                end = style.find(")", start + 4)
                if start != -1 and end != -1:
                    raw = style[start + 4:end].strip(' "\'')
                    if raw:
                        if raw.startswith("//"):
                            raw = "https:" + raw
                        else:
                            raw = urljoin(base_url, raw)
                        raw = normalize_image_url(raw)
                        image_urls.append(raw)

        # 去重
        deduped = []
        seen = set()
        for u in image_urls:
            if u not in seen:
                seen.add(u)
                deduped.append(u)

        return deduped
    
    def scrape_by_element(self, soup: BeautifulSoup, element_name: str, 
                         class_name: str = None, **kwargs) -> List[Dict[str, Any]]:
        """
        根據 element 名稱提取內容
        
        Args:
            soup: BeautifulSoup 物件
            element_name: HTML 元素名稱（如 'div', 'p', 'a' 等）
            class_name: 可選的 CSS class 名稱
            **kwargs: 其他屬性過濾條件（如 id, attrs 等）
            
        Returns:
            符合條件的元素資訊列表
        """
        filters = {}
        if class_name:
            filters['class_'] = class_name
        filters.update(kwargs)
        
        elements = soup.find_all(element_name, filters)
        results = []
        for element in elements:
            result = {
                'tag': element.name,
                'text': element.get_text(strip=True),
                'html': str(element),
            }
            # 添加所有屬性
            if element.attrs:
                result['attributes'] = element.attrs
            results.append(result)
        return results
    
    def scrape(self, urls: List[str], class_name: str = None, 
               element_name: str = None, extract_images: bool = False, **kwargs) -> Dict[str, Any]:
        """
        爬取多個網址
        
        Args:
            urls: 網址列表
            class_name: CSS class 名稱
            element_name: HTML 元素名稱
            extract_images: 是否專門提取圖片（目前僅對 class 模式做特別處理）
            **kwargs: 其他過濾條件
            
        Returns:
            包含所有結果的字典
        """
        all_results = {}
        
        for url in urls:
            print(f"正在爬取: {url}", file=sys.stderr)
            try:
                soup = self.fetch_url(url)
                
                if class_name:
                    # 使用 class name 提取
                    if extract_images:
                        results = self.scrape_images_by_class(soup, class_name, base_url=url)
                    else:
                        results = self.scrape_by_class(soup, class_name)
                    all_results[url] = {
                        'type': 'class_images' if extract_images else 'class',
                        'selector': class_name,
                        'count': len(results),
                        'results': results
                    }
                elif element_name:
                    # 使用 element 名稱提取
                    results = self.scrape_by_element(soup, element_name, 
                                                     class_name=class_name, **kwargs)
                    all_results[url] = {
                        'type': 'element',
                        'selector': element_name,
                        'filters': kwargs,
                        'count': len(results),
                        'results': results
                    }
                else:
                    raise ValueError("必須指定 class_name 或 element_name")
                
                print(f"  找到 {len(results)} 個符合條件的元素", file=sys.stderr)
                
            except Exception as e:
                all_results[url] = {
                    'error': str(e)
                }
                print(f"  錯誤: {str(e)}", file=sys.stderr)
        
        return all_results

    def download_images_to_zip(self, image_urls: List[str], zip_path: str) -> None:
        """
        下載圖片並打包成 zip 檔
        """
        # 去重
        unique_urls = []
        seen = set()
        for u in image_urls:
            if isinstance(u, str) and u not in seen:
                seen.add(u)
                unique_urls.append(u)

        if not unique_urls:
            print("沒有可下載的圖片 URL", file=sys.stderr)
            return

        os.makedirs(os.path.dirname(zip_path) or ".", exist_ok=True)

        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for idx, url in enumerate(unique_urls, start=1):
                try:
                    print(f"下載圖片 {idx}/{len(unique_urls)}: {url}", file=sys.stderr)
                    resp = self.session.get(url, timeout=self.timeout)
                    resp.raise_for_status()
                    content = resp.content

                    # 從 URL 推出檔名
                    clean_url = url.split("?", 1)[0]
                    filename = os.path.basename(clean_url) or f"image_{idx}"
                    if "." not in filename:
                        filename += ".jpg"

                    # 避免檔名重複
                    base_name, ext = os.path.splitext(filename)
                    candidate = filename
                    counter = 1
                    while candidate in zf.namelist():
                        candidate = f"{base_name}_{counter}{ext}"
                        counter += 1

                    zf.writestr(candidate, content)
                except Exception as e:
                    print(f"下載失敗: {url} -> {e}", file=sys.stderr)


def main():
    """主函數"""
    parser = argparse.ArgumentParser(
        description='網頁爬蟲工具 - 支援多個網址，可指定 class name 或 element 來提取內容',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用範例:
  # 使用 class name 提取
  python web_scraper.py --urls https://example.com --class "title"
  
  # 使用 element 名稱提取
  python web_scraper.py --urls https://example.com --element "div"
  
  # 使用 element + class 組合
  python web_scraper.py --urls https://example.com --element "div" --class "content"
  
  # 多個網址
  python web_scraper.py --urls https://example.com https://example2.com --class "title"
  
  # 輸出為 JSON 格式
  python web_scraper.py --urls https://example.com --class "title" --json
        """
    )
    
    parser.add_argument(
        '--urls', '-u',
        nargs='+',
        required=True,
        help='一個或多個要爬取的網址'
    )
    
    parser.add_argument(
        '--class', '-c',
        dest='class_name',
        help='要提取的 CSS class 名稱'
    )
    
    parser.add_argument(
        '--element', '-e',
        dest='element_name',
        help='要提取的 HTML 元素名稱（如 div, p, a, span 等）'
    )
    
    parser.add_argument(
        '--id',
        dest='element_id',
        help='元素的 id 屬性（與 --element 一起使用）'
    )
    
    parser.add_argument(
        '--json', '-j',
        action='store_true',
        help='以 JSON 格式輸出結果'
    )
    
    parser.add_argument(
        '--timeout', '-t',
        type=int,
        default=10,
        help='請求超時時間（秒），預設為 10'
    )

    parser.add_argument(
        '--images', '-i',
        action='store_true',
        help='專門提取指定 class 區塊中的圖片 URL（例如 .js_galleryThumbnail 的縮圖）'
    )

    parser.add_argument(
        '--download', '-d',
        action='store_true',
        help='下載圖片並輸出為 zip 檔案（需搭配 --images 使用）'
    )

    parser.add_argument(
        '--zip-name',
        dest='zip_name',
        default='images.zip',
        help='輸出的 zip 檔名（預設 images.zip）'
    )
    
    args = parser.parse_args()
    
    # 驗證參數
    if not args.class_name and not args.element_name:
        parser.error("必須指定 --class 或 --element 其中一個")
    
    if args.class_name and args.element_name:
        # 如果同時指定，使用 element + class 組合
        pass
    
    # 準備額外的過濾條件
    filters = {}
    if args.element_id:
        filters['id'] = args.element_id
    
    # 創建爬蟲實例
    scraper = WebScraper(timeout=args.timeout)
    
    # 執行爬取
    results = scraper.scrape(
        urls=args.urls,
        class_name=args.class_name,
        element_name=args.element_name,
        extract_images=args.images,
        **filters
    )

    # 若為圖片模式且要求下載，先整理所有圖片 URL 並打包成 zip
    if args.images and args.download:
        all_image_urls: List[str] = []
        for data in results.values():
            if isinstance(data, dict) and 'results' in data and isinstance(data['results'], list):
                for item in data['results']:
                    if isinstance(item, str):
                        all_image_urls.append(item)

        if all_image_urls:
            zip_path = args.zip_name
            scraper.download_images_to_zip(all_image_urls, zip_path)
            print(f"\n已下載 {len(all_image_urls)} 筆圖片 URL，並打包為 zip 檔：{zip_path}")
        else:
            print("\n沒有可下載的圖片 URL")

    # 輸出結果（如果仍然需要）
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        # 文字格式輸出
        for url, data in results.items():
            print(f"\n{'='*60}")
            print(f"網址: {url}")
            print(f"{'='*60}")
            
            if 'error' in data:
                print(f"錯誤: {data['error']}")
            else:
                print(f"類型: {data['type']}")
                print(f"選擇器: {data['selector']}")
                print(f"找到 {data['count']} 個符合條件的元素\n")
                
                for i, result in enumerate(data['results'], 1):
                    if isinstance(result, dict):
                        print(f"[{i}]")
                        print(f"  標籤: {result.get('tag', 'N/A')}")
                        print(f"  文字: {result.get('text', 'N/A')}")
                        if 'attributes' in result:
                            print(f"  屬性: {result['attributes']}")
                        print()
                    else:
                        print(f"[{i}] {result}\n")


if __name__ == '__main__':
    main()

