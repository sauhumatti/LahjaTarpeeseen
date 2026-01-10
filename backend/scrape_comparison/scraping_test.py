#!/usr/bin/env python3
"""
Scraping Comparison Test Script

This script tests both raw HTML and Puppeteer-based scraping methods on the same URL
and saves the results to separate files for comparison.

Usage:
    python scrape_test.py <url>
    
Example:
    python scrape_test.py https://www.example.com/product/12345
"""

import sys
import os
import time
import asyncio
import logging
import argparse
import requests
from datetime import datetime
from bs4 import BeautifulSoup
from urllib.parse import urlparse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

# Create output directory
OUTPUT_DIR = "scrape_comparison"
os.makedirs(OUTPUT_DIR, exist_ok=True)

async def scrape_with_puppeteer(url):
    """Scrape page using Puppeteer (headless browser)"""
    try:
        from pyppeteer import launch
    except ImportError:
        logger.error("PyPuppeteer is not installed. Run 'pip install pyppeteer'")
        return None

    logger.info("Starting Puppeteer-based scraping")
    start_time = time.time()
    
    browser = None
    try:
        # Launch browser
        browser = await launch({
            'headless': True,
            'args': ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage']
        })
        
        # Open new page
        page = await browser.newPage()
        
        # Set viewport and user agent
        await page.setViewport({'width': 1280, 'height': 800})
        await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36')
        
        # Navigate to URL
        await page.goto(url, {'waitUntil': 'networkidle0', 'timeout': 30000})
        
        # Wait to ensure dynamic content is loaded
        await page.waitFor(2000)
        
        # Get page content
        content = await page.content()
        
        # Get screenshot for comparison
        screenshot_path = os.path.join(OUTPUT_DIR, "puppeteer_screenshot.png")
        await page.screenshot({'path': screenshot_path})
        logger.info(f"Screenshot saved to {screenshot_path}")
        
        elapsed = time.time() - start_time
        logger.info(f"Puppeteer scraping completed in {elapsed:.2f} seconds")
        
        return content
        
    except Exception as e:
        logger.error(f"Puppeteer scraping error: {e}")
        return None
    finally:
        if browser:
            await browser.close()

def scrape_with_requests(url):
    """Scrape page using direct HTTP request"""
    logger.info("Starting raw HTTP request scraping")
    start_time = time.time()
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache',
            'Referer': 'https://www.google.com/'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        content = response.text
        
        elapsed = time.time() - start_time
        logger.info(f"Requests-based scraping completed in {elapsed:.2f} seconds")
        
        return content
    except Exception as e:
        logger.error(f"HTTP request scraping error: {e}")
        return None

def extract_metadata(content, method):
    """Extract basic metadata from HTML content"""
    if not content:
        return {}
        
    soup = BeautifulSoup(content, 'html.parser')
    
    # Basic metadata
    metadata = {
        "method": method,
        "title": soup.title.string.strip() if soup.title else "No title found",
        "meta_tags": len(soup.find_all('meta')),
        "total_links": len(soup.find_all('a')),
        "images": len(soup.find_all('img')),
        "scripts": len(soup.find_all('script')),
        "content_length": len(content),
    }
    
    # Look for JSON-LD data
    json_ld = soup.find_all('script', type='application/ld+json')
    metadata["has_json_ld"] = len(json_ld) > 0
    
    # Look for product info
    metadata["product_price"] = None
    price_selectors = [
        'span.price', '.product-price', '[itemprop="price"]',
        'meta[property="product:price:amount"]', '.price', '#price'
    ]
    
    for selector in price_selectors:
        price_elem = soup.select_one(selector)
        if price_elem:
            if price_elem.name == 'meta':
                metadata["product_price"] = price_elem.get('content')
            else:
                metadata["product_price"] = price_elem.text.strip()
            break
            
    return metadata

def save_results(url, raw_content, puppeteer_content, raw_metadata, puppeteer_metadata):
    """Save scraping results to files"""
    # Create timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Create domain-specific folder
    domain = urlparse(url).netloc.replace(".", "_")
    results_dir = os.path.join(OUTPUT_DIR, f"{domain}_{timestamp}")
    os.makedirs(results_dir, exist_ok=True)
    
    # Save raw content
    if raw_content:
        with open(os.path.join(results_dir, "raw_html.txt"), "w", encoding="utf-8") as f:
            f.write(raw_content)
    
    # Save puppeteer content
    if puppeteer_content:
        with open(os.path.join(results_dir, "puppeteer_html.txt"), "w", encoding="utf-8") as f:
            f.write(puppeteer_content)
    
    # Save metadata comparison
    import json
    with open(os.path.join(results_dir, "comparison.json"), "w", encoding="utf-8") as f:
        comparison = {
            "url": url,
            "timestamp": timestamp,
            "raw_http": raw_metadata,
            "puppeteer": puppeteer_metadata,
            "differences": {}
        }
        
        # Calculate differences
        all_keys = set(raw_metadata.keys()) | set(puppeteer_metadata.keys())
        for key in all_keys:
            raw_val = raw_metadata.get(key)
            pup_val = puppeteer_metadata.get(key)
            
            if raw_val != pup_val:
                comparison["differences"][key] = {
                    "raw_http": raw_val,
                    "puppeteer": pup_val
                }
                
        json.dump(comparison, f, indent=2)
    
    # Save HTML comparison report
    create_html_report(url, results_dir, raw_metadata, puppeteer_metadata, comparison["differences"])
    
    logger.info(f"All results saved to {results_dir}")
    return results_dir

def create_html_report(url, results_dir, raw_metadata, puppeteer_metadata, differences):
    """Create HTML report comparing the two methods"""
    report_path = os.path.join(results_dir, "comparison_report.html")
    
    html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Scraping Comparison: {url}</title>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; margin: 0; padding: 20px; color: #333; }}
        h1 {{ color: #2c3e50; }}
        h2 {{ color: #3498db; margin-top: 20px; }}
        table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 10px; text-align: left; }}
        th {{ background-color: #f2f2f2; }}
        tr:nth-child(even) {{ background-color: #f9f9f9; }}
        .highlight {{ background-color: #ffe6e6; }}
        .metadata {{ margin-bottom: 30px; }}
        .screenshots {{ display: flex; margin: 20px 0; }}
        .screenshot {{ margin-right: 20px; }}
        pre {{ background: #f8f8f8; border: 1px solid #ddd; padding: 10px; overflow: auto; }}
        .different {{ color: #c0392b; font-weight: bold; }}
    </style>
</head>
<body>
    <h1>Scraping Comparison Report</h1>
    <p><strong>URL:</strong> <a href="{url}" target="_blank">{url}</a></p>
    <p><strong>Date:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    
    <h2>Comparison Summary</h2>
    <table>
        <tr>
            <th>Metric</th>
            <th>Raw HTTP Request</th>
            <th>Puppeteer</th>
            <th>Different?</th>
        </tr>
"""
    
    # Combine all keys from both metadata dictionaries
    all_keys = sorted(set(raw_metadata.keys()) | set(puppeteer_metadata.keys()))
    
    for key in all_keys:
        raw_value = raw_metadata.get(key, "N/A")
        pup_value = puppeteer_metadata.get(key, "N/A")
        is_different = key in differences
        different_class = ' class="different"' if is_different else ''
        
        html_content += f"""
        <tr>
            <td>{key}</td>
            <td{different_class if is_different else ''}>{raw_value}</td>
            <td{different_class if is_different else ''}>{pup_value}</td>
            <td>{is_different if is_different else ''}</td>
        </tr>"""
    
    html_content += """
    </table>
    
    <h2>Screenshots</h2>
    <div class="screenshots">
        <div class="screenshot">
            <h3>Puppeteer Screenshot</h3>
            <img src="puppeteer_screenshot.png" alt="Puppeteer Screenshot" style="max-width: 100%; border: 1px solid #ddd;">
        </div>
    </div>
    
    <h2>Files</h2>
    <ul>
        <li><a href="raw_html.txt">Raw HTML Content</a></li>
        <li><a href="puppeteer_html.txt">Puppeteer HTML Content</a></li>
        <li><a href="comparison.json">Comparison Data (JSON)</a></li>
    </ul>
</body>
</html>
"""
    
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    
    return report_path

async def main():
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="Compare raw HTTP and Puppeteer scraping methods")
    parser.add_argument("url", help="URL to scrape")
    parser.add_argument("--chrome-path", help="Path to Chrome executable (optional)")
    args = parser.parse_args()
    
    url = args.url
    
    if not url:
        logger.error("Please provide a URL to scrape")
        sys.exit(1)
    
    logger.info(f"Testing scraping methods on URL: {url}")
    
    # 1. Scrape with raw HTTP request
    raw_content = scrape_with_requests(url)
    raw_metadata = extract_metadata(raw_content, "raw_http") if raw_content else {}
    
    # 2. Scrape with Puppeteer
    puppeteer_content = await scrape_with_puppeteer(url)
    puppeteer_metadata = extract_metadata(puppeteer_content, "puppeteer") if puppeteer_content else {}
    
    # 3. Save results
    if raw_content or puppeteer_content:
        results_dir = save_results(url, raw_content, puppeteer_content, raw_metadata, puppeteer_metadata)
        logger.info(f"Scraping completed. Open {os.path.join(results_dir, 'comparison_report.html')} to view comparison")
    else:
        logger.error("Both scraping methods failed")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scrape_test.py <url>")
        sys.exit(1)
    
    asyncio.run(main())