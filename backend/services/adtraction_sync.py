"""
Adtraction feed sync service.
Fetches product feeds from Adtraction API and stores them in local SQLite.
"""
import os
import time
import logging
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Optional
from html import unescape
import re
import requests

from database.sqlite_db import get_db, row_to_dict, rows_to_dicts

logger = logging.getLogger(__name__)

# Adtraction API configuration
ADTRACTION_API_KEY = os.getenv("ADTRACTION_API_KEY")
ADTRACTION_CHANNEL_ID = "1960209101"  # lahjatarpeeseen.fi
ADTRACTION_BASE_URL = "https://api.adtraction.com/v2"

# Rate limiting: 30 requests per minute = 2 seconds between requests
RATE_LIMIT_DELAY = 2.0


class AdtractionSyncService:
    """Service for syncing Adtraction product feeds to local database."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or ADTRACTION_API_KEY
        if not self.api_key:
            raise ValueError("ADTRACTION_API_KEY environment variable not set")
        self.headers = {"X-Token": self.api_key}
        self.last_request_time = 0

    def _rate_limit(self):
        """Ensure we don't exceed rate limits."""
        elapsed = time.time() - self.last_request_time
        if elapsed < RATE_LIMIT_DELAY:
            time.sleep(RATE_LIMIT_DELAY - elapsed)
        self.last_request_time = time.time()

    def fetch_programs(self, market: str = "FI") -> list[dict]:
        """Fetch all available programs from Adtraction API."""
        self._rate_limit()
        url = f"{ADTRACTION_BASE_URL}/partner/programs"
        params = {"channelId": ADTRACTION_CHANNEL_ID, "market": market}

        response = requests.get(url, headers=self.headers, params=params, timeout=30)
        response.raise_for_status()

        return response.json()

    def save_programs_to_db(self, programs: list[dict], approved_only: bool = True) -> int:
        """Save programs to database, return count of approved programs with feeds.

        Args:
            programs: List of program dicts from API
            approved_only: If True, only save programs with approvalStatus=1
        """
        with get_db() as conn:
            cursor = conn.cursor()
            feed_count = 0
            saved_count = 0

            for prog in programs:
                # Filter by approval status if requested
                approval_status = prog.get("approvalStatus")
                if approved_only and approval_status != 1:
                    continue

                has_feed = prog.get("feed", False)
                feed_url = prog.get("feedURL")

                if has_feed:
                    feed_count += 1

                # Get commission info
                commissions = prog.get("commissions", [])
                commission_rate = ""
                commission_type = ""
                if commissions:
                    first_comm = commissions[0]
                    commission_rate = f"{first_comm.get('value', '')}{first_comm.get('type', '')}"
                    commission_type = first_comm.get('name', '')

                cursor.execute("""
                    INSERT INTO programs (
                        program_id, program_name, program_url, feed_url, market,
                        currency, commission_rate, commission_type, category_name, logo_url, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(program_id) DO UPDATE SET
                        program_name = excluded.program_name,
                        program_url = excluded.program_url,
                        feed_url = excluded.feed_url,
                        currency = excluded.currency,
                        commission_rate = excluded.commission_rate,
                        commission_type = excluded.commission_type,
                        category_name = excluded.category_name,
                        logo_url = excluded.logo_url,
                        status = excluded.status,
                        updated_at = CURRENT_TIMESTAMP
                """, (
                    str(prog.get("programId")),
                    prog.get("programName", ""),
                    prog.get("programURL", ""),
                    feed_url,
                    prog.get("market", "FI"),
                    prog.get("currency", "EUR"),
                    commission_rate,
                    commission_type,
                    prog.get("categoryName", ""),
                    prog.get("logoURL", ""),
                    "active" if has_feed and feed_url else "no_feed"
                ))
                saved_count += 1

            conn.commit()
            logger.info(f"Saved {saved_count} approved programs ({feed_count} with feeds)")
            return feed_count

    def get_programs_with_feeds(self) -> list[dict]:
        """Get all programs that have feed URLs from database."""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM programs
                WHERE feed_url IS NOT NULL AND feed_url != ''
                AND status = 'active'
                ORDER BY program_name
            """)
            return rows_to_dicts(cursor.fetchall())

    def fetch_feed(self, feed_url: str) -> str:
        """Fetch XML feed content from Adtraction."""
        self._rate_limit()
        response = requests.get(feed_url, timeout=120)
        response.raise_for_status()
        return response.text

    def parse_feed(self, xml_content: str) -> list[dict]:
        """Parse Adtraction XML feed into product dictionaries."""
        products = []

        try:
            root = ET.fromstring(xml_content)
        except ET.ParseError as e:
            logger.error(f"Failed to parse XML: {e}")
            return products

        for product_elem in root.findall('.//product'):
            try:
                # Extract basic fields
                sku = product_elem.findtext('SKU', '').strip()
                name = product_elem.findtext('Name', '').strip()

                if not sku or not name:
                    continue

                # Clean description HTML
                description = product_elem.findtext('Description', '') or ''
                description = self._clean_html(description)

                # Parse price - handle comma as decimal separator
                price_str = product_elem.findtext('Price', '0') or '0'
                price = self._parse_price(price_str)

                original_price_str = product_elem.findtext('OriginalPrice', '') or ''
                original_price = self._parse_price(original_price_str) if original_price_str else None

                # Stock status
                in_stock_str = product_elem.findtext('Instock', 'yes') or 'yes'
                in_stock = in_stock_str.lower() in ('yes', 'true', '1', 'in stock')

                # Extract extra images from Extras
                extra_images = []
                extras = product_elem.find('Extras')
                if extras is not None:
                    for extra in extras:
                        name_elem = extra.findtext('Name', '')
                        if 'image' in name_elem.lower() or 'alternative' in name_elem.lower():
                            value = extra.findtext('Value', '')
                            if value:
                                extra_images.extend(value.split(','))

                product = {
                    'sku': sku,
                    'name': name,
                    'description': description[:5000] if description else None,  # Limit description length
                    'price': price,
                    'original_price': original_price,
                    'currency': product_elem.findtext('Currency', 'EUR') or 'EUR',
                    'category': product_elem.findtext('Category', '') or None,
                    'brand': product_elem.findtext('Brand', '') or None,
                    'image_url': product_elem.findtext('ImageUrl', '') or None,
                    'product_url': product_elem.findtext('ProductUrl', '') or None,
                    'tracking_url': product_elem.findtext('TrackingUrl', '') or '',
                    'in_stock': 1 if in_stock else 0,
                    'ean': product_elem.findtext('Ean', '') or None,
                    'extra_images': ','.join(extra_images[:5]) if extra_images else None,  # Limit to 5 extra images
                }

                products.append(product)

            except Exception as e:
                logger.warning(f"Failed to parse product: {e}")
                continue

        return products

    def _clean_html(self, html: str) -> str:
        """Remove HTML tags and clean up text."""
        if not html:
            return ""
        # Unescape HTML entities
        text = unescape(html)
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', ' ', text)
        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def _parse_price(self, price_str: str) -> float:
        """Parse price string handling comma/period decimal separators."""
        if not price_str:
            return 0.0
        # Remove currency symbols and whitespace
        price_str = re.sub(r'[€$£\s]', '', price_str)
        # Handle comma as decimal separator (European format)
        if ',' in price_str and '.' in price_str:
            # Both present: assume comma is thousand separator
            price_str = price_str.replace(',', '')
        elif ',' in price_str:
            # Only comma: assume decimal separator
            price_str = price_str.replace(',', '.')
        try:
            return float(price_str)
        except ValueError:
            return 0.0

    def sync_program(self, program_id: str) -> dict:
        """Sync a single program's feed to the database."""
        # Get program info
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM programs WHERE program_id = ?", (program_id,))
            program = row_to_dict(cursor.fetchone())

        if not program:
            raise ValueError(f"Program {program_id} not found")

        if not program.get('feed_url'):
            raise ValueError(f"Program {program_id} has no feed URL")

        # Create sync log entry
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO sync_logs (program_id, status, sync_type)
                VALUES (?, 'running', 'full')
            """, (program_id,))
            sync_log_id = cursor.lastrowid
            conn.commit()

        try:
            # Fetch and parse feed
            logger.info(f"Fetching feed for {program['program_name']}...")
            xml_content = self.fetch_feed(program['feed_url'])

            logger.info(f"Parsing feed for {program['program_name']}...")
            products = self.parse_feed(xml_content)

            logger.info(f"Found {len(products)} products in {program['program_name']}")

            # Get existing product SKUs for this program
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT sku FROM products WHERE program_id = ?",
                    (program_id,)
                )
                existing_skus = set(row['sku'] for row in cursor.fetchall())

            # Process products
            stats = {"added": 0, "updated": 0, "removed": 0}
            incoming_skus = set()

            with get_db() as conn:
                cursor = conn.cursor()

                for product in products:
                    product['program_id'] = program_id
                    incoming_skus.add(product['sku'])

                    if product['sku'] in existing_skus:
                        # Update existing
                        cursor.execute("""
                            UPDATE products SET
                                name = ?, description = ?, price = ?, original_price = ?,
                                currency = ?, category = ?, brand = ?, image_url = ?,
                                product_url = ?, tracking_url = ?, in_stock = ?, ean = ?,
                                extra_images = ?, updated_at = CURRENT_TIMESTAMP,
                                feed_updated_at = CURRENT_TIMESTAMP
                            WHERE program_id = ? AND sku = ?
                        """, (
                            product['name'], product['description'], product['price'],
                            product['original_price'], product['currency'], product['category'],
                            product['brand'], product['image_url'], product['product_url'],
                            product['tracking_url'], product['in_stock'], product['ean'],
                            product['extra_images'], program_id, product['sku']
                        ))
                        stats['updated'] += 1
                    else:
                        # Insert new
                        cursor.execute("""
                            INSERT INTO products (
                                program_id, sku, name, description, price, original_price,
                                currency, category, brand, image_url, product_url,
                                tracking_url, in_stock, ean, extra_images, feed_updated_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                        """, (
                            program_id, product['sku'], product['name'], product['description'],
                            product['price'], product['original_price'], product['currency'],
                            product['category'], product['brand'], product['image_url'],
                            product['product_url'], product['tracking_url'], product['in_stock'],
                            product['ean'], product['extra_images']
                        ))
                        stats['added'] += 1

                # Mark removed products (products in DB but not in feed)
                removed_skus = existing_skus - incoming_skus
                if removed_skus:
                    placeholders = ','.join('?' * len(removed_skus))
                    cursor.execute(f"""
                        DELETE FROM products
                        WHERE program_id = ? AND sku IN ({placeholders})
                    """, (program_id, *removed_skus))
                    stats['removed'] = len(removed_skus)

                # Update program stats
                cursor.execute("""
                    UPDATE programs SET
                        last_sync_at = CURRENT_TIMESTAMP,
                        products_count = (SELECT COUNT(*) FROM products WHERE program_id = ?),
                        updated_at = CURRENT_TIMESTAMP
                    WHERE program_id = ?
                """, (program_id, program_id))

                conn.commit()

            # Update sync log as completed
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE sync_logs SET
                        status = 'completed',
                        completed_at = CURRENT_TIMESTAMP,
                        products_added = ?,
                        products_updated = ?,
                        products_removed = ?
                    WHERE id = ?
                """, (stats['added'], stats['updated'], stats['removed'], sync_log_id))
                conn.commit()

            logger.info(f"Sync completed for {program['program_name']}: "
                       f"+{stats['added']}, ~{stats['updated']}, -{stats['removed']}")

            return {
                "status": "completed",
                "program_id": program_id,
                "program_name": program['program_name'],
                **stats
            }

        except Exception as e:
            # Update sync log as failed
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE sync_logs SET
                        status = 'failed',
                        completed_at = CURRENT_TIMESTAMP,
                        error_message = ?
                    WHERE id = ?
                """, (str(e), sync_log_id))
                conn.commit()

            logger.error(f"Sync failed for {program_id}: {e}")
            raise

    def sync_all_programs(self) -> dict:
        """Sync all programs with feeds."""
        programs = self.get_programs_with_feeds()
        results = {
            "total": len(programs),
            "completed": 0,
            "failed": 0,
            "programs": []
        }

        for program in programs:
            try:
                result = self.sync_program(program['program_id'])
                results['completed'] += 1
                results['programs'].append(result)
            except Exception as e:
                results['failed'] += 1
                results['programs'].append({
                    "status": "failed",
                    "program_id": program['program_id'],
                    "program_name": program['program_name'],
                    "error": str(e)
                })

        return results


def initialize_programs(approved_only: bool = True):
    """Fetch programs from Adtraction and save to database.

    Args:
        approved_only: If True, only save programs with approvalStatus=1
    """
    service = AdtractionSyncService()

    # Fetch programs for FI market
    logger.info("Fetching programs from Adtraction API...")
    programs = service.fetch_programs(market="FI")
    logger.info(f"Found {len(programs)} total programs in FI market")

    # Count approved
    approved_programs = [p for p in programs if p.get("approvalStatus") == 1]
    approved_with_feeds = [p for p in approved_programs if p.get("feed") and p.get("feedURL")]
    logger.info(f"Approved programs: {len(approved_programs)}, with feeds: {len(approved_with_feeds)}")

    # Save to database (only approved by default)
    feed_count = service.save_programs_to_db(programs, approved_only=approved_only)

    return {
        "total_programs": len(programs),
        "approved_programs": len(approved_programs),
        "approved_with_feeds": len(approved_with_feeds),
        "saved_with_feeds": feed_count
    }


def cleanup_unapproved_programs():
    """Remove programs from database that are not in the approved list."""
    service = AdtractionSyncService()

    # Fetch current approved programs from API
    logger.info("Fetching approved programs from API...")
    programs = service.fetch_programs(market="FI")
    approved_ids = {str(p["programId"]) for p in programs if p.get("approvalStatus") == 1}
    logger.info(f"Found {len(approved_ids)} approved programs")

    with get_db() as conn:
        cursor = conn.cursor()

        # Get current programs in database
        cursor.execute("SELECT program_id, program_name FROM programs")
        db_programs = cursor.fetchall()

        removed = []
        for row in db_programs:
            if row['program_id'] not in approved_ids:
                # Delete products for this program first
                cursor.execute("DELETE FROM products WHERE program_id = ?", (row['program_id'],))
                products_deleted = cursor.rowcount

                # Delete the program
                cursor.execute("DELETE FROM programs WHERE program_id = ?", (row['program_id'],))
                removed.append({"name": row['program_name'], "products_deleted": products_deleted})
                logger.info(f"Removed unapproved program: {row['program_name']} ({products_deleted} products)")

        conn.commit()

    return {
        "removed_count": len(removed),
        "removed_programs": removed
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Initialize programs
    result = initialize_programs()
    print(f"Initialized: {result}")

    # Get programs with feeds
    service = AdtractionSyncService()
    programs = service.get_programs_with_feeds()
    print(f"\nPrograms with feeds ({len(programs)}):")
    for p in programs[:5]:
        print(f"  - {p['program_name']}")
    if len(programs) > 5:
        print(f"  ... and {len(programs) - 5} more")
