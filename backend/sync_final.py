#!/usr/bin/env python3
import sys
import logging
sys.path.insert(0, '/opt/projects/lahjatarpeeseen/backend')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/product_sync.log', mode='a'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

from services.adtraction_sync import AdtractionSyncService

# Skip Spartoo - it's too large and kills the process
REMAINING = ['Storytel FI', 'Sukkamestarit FI', 'Uittokalusto.fi']

def main():
    sync = AdtractionSyncService()
    
    programs = sync.get_programs_with_feeds()
    remaining = [p for p in programs if p['program_name'] in REMAINING]
    
    logger.info(f"Syncing {len(remaining)} remaining programs (skipping Spartoo FI)...")
    
    for i, prog in enumerate(remaining, 1):
        logger.info(f"[{i}/{len(remaining)}] Syncing {prog['program_name']}...")
        try:
            result = sync.sync_program(prog['program_id'])
            logger.info(f"  ✓ {prog['program_name']}: +{result['added']}, ~{result['updated']}")
        except Exception as e:
            logger.error(f"  ✗ {prog['program_name']}: {e}")
    
    # Final count
    from db.database import get_db
    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    in_stock = db.execute("SELECT COUNT(*) FROM products WHERE in_stock = 1").fetchone()[0]
    logger.info(f"SYNC COMPLETE! Total: {total} products, {in_stock} in stock")

if __name__ == "__main__":
    main()
