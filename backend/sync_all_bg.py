#!/usr/bin/env python3
"""Background sync script - runs independently and logs progress to file."""
import logging
import os
import sys
import time
from datetime import datetime

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Setup logging to file
log_file = '/tmp/product_sync.log'
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

from dotenv import load_dotenv
load_dotenv()

from services.adtraction_sync import AdtractionSyncService
from database.sqlite_db import get_db

# Programs to skip (too large, causing memory issues)
SKIP_PROGRAMS = ['Finlandia Kirja']

def get_remaining_programs():
    """Get programs that haven't been synced yet."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT p.program_id, p.program_name
            FROM programs p
            LEFT JOIN products pr ON p.program_id = pr.program_id
            WHERE p.status = 'active' AND p.feed_url IS NOT NULL
            GROUP BY p.id
            HAVING COUNT(pr.id) = 0
            ORDER BY p.program_name
        ''')
        return cursor.fetchall()

def get_sync_status():
    """Get current sync status."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM products')
        total_products = cursor.fetchone()[0]

        cursor.execute('''
            SELECT COUNT(DISTINCT p.id)
            FROM programs p
            JOIN products pr ON p.program_id = pr.program_id
            WHERE p.status = 'active'
        ''')
        synced_programs = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM programs WHERE status = 'active'")
        total_programs = cursor.fetchone()[0]

        return {
            'total_products': total_products,
            'synced_programs': synced_programs,
            'total_programs': total_programs
        }

def main():
    logger.info("=" * 50)
    logger.info("Starting background product sync")
    logger.info("=" * 50)

    service = AdtractionSyncService()
    remaining = get_remaining_programs()

    # Filter out skipped programs
    remaining = [(pid, name) for pid, name in remaining if name not in SKIP_PROGRAMS]

    logger.info(f"Found {len(remaining)} programs to sync")
    if SKIP_PROGRAMS:
        logger.info(f"Skipping: {SKIP_PROGRAMS}")

    success = 0
    failed = 0

    for i, (prog_id, prog_name) in enumerate(remaining, 1):
        logger.info(f"[{i}/{len(remaining)}] Syncing {prog_name}...")
        try:
            result = service.sync_program(prog_id)
            added = result.get('added', 0)
            updated = result.get('updated', 0)
            logger.info(f"  ✓ {prog_name}: +{added}, ~{updated}")
            success += 1

            # Small delay between programs
            time.sleep(1)

        except Exception as e:
            logger.error(f"  ✗ {prog_name}: {str(e)[:150]}")
            failed += 1

    # Final status
    status = get_sync_status()
    logger.info("=" * 50)
    logger.info("SYNC COMPLETE")
    logger.info(f"  Success: {success}, Failed: {failed}")
    logger.info(f"  Total products: {status['total_products']:,}")
    logger.info(f"  Programs synced: {status['synced_programs']}/{status['total_programs']}")
    logger.info("=" * 50)

if __name__ == '__main__':
    main()
