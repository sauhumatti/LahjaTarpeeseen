#!/usr/bin/env python3
"""Sync remaining programs that haven't been synced yet."""
import logging
import os
import sys

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

from dotenv import load_dotenv
load_dotenv()

from services.adtraction_sync import AdtractionSyncService
from database.sqlite_db import get_db

service = AdtractionSyncService()

# Get programs that haven't been synced (no products)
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
    remaining = cursor.fetchall()

print(f"Syncing {len(remaining)} remaining programs...")

total_added = 0
for i, (prog_id, prog_name) in enumerate(remaining, 1):
    print(f"\n[{i}/{len(remaining)}] Syncing {prog_name}...")
    try:
        result = service.sync_program(prog_id)
        added = result.get('added', 0)
        total_added += added
        print(f"  ✓ {prog_name}: +{added}, ~{result.get('updated', 0)}, -{result.get('removed', 0)}")
    except Exception as e:
        print(f"  ✗ {prog_name}: {str(e)[:100]}")

print(f"\nDone! Added {total_added} new products.")
