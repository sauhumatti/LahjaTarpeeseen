"""
Sync management API endpoints.
Handles Adtraction feed synchronization.
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional
import logging

from services.adtraction_sync import AdtractionSyncService, initialize_programs
from database.sqlite_db import get_db, rows_to_dicts, row_to_dict

router = APIRouter(prefix="/api/sync", tags=["sync"])
logger = logging.getLogger(__name__)


class SyncTriggerResponse(BaseModel):
    message: str
    program_id: Optional[str] = None
    status: str


class ProgramResponse(BaseModel):
    program_id: str
    program_name: str
    program_url: Optional[str]
    feed_url: Optional[str]
    market: str
    currency: str
    commission_rate: Optional[str]
    category_name: Optional[str]
    logo_url: Optional[str]
    last_sync_at: Optional[str]
    products_count: int
    status: str


@router.get("/programs")
async def list_programs(with_feeds_only: bool = True):
    """List all Adtraction programs."""
    with get_db() as conn:
        cursor = conn.cursor()
        if with_feeds_only:
            cursor.execute("""
                SELECT * FROM programs
                WHERE feed_url IS NOT NULL AND feed_url != ''
                ORDER BY program_name
            """)
        else:
            cursor.execute("SELECT * FROM programs ORDER BY program_name")
        programs = rows_to_dicts(cursor.fetchall())

    return {"programs": programs, "total": len(programs)}


@router.post("/programs/refresh")
async def refresh_programs():
    """Fetch latest programs from Adtraction API and update database."""
    try:
        result = initialize_programs()
        return {
            "message": "Programs refreshed from Adtraction",
            **result
        }
    except Exception as e:
        logger.error(f"Failed to refresh programs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/trigger/{program_id}")
async def trigger_sync(program_id: str, background_tasks: BackgroundTasks):
    """Trigger sync for a specific program."""
    # Verify program exists
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM programs WHERE program_id = ?", (program_id,))
        program = row_to_dict(cursor.fetchone())

    if not program:
        raise HTTPException(status_code=404, detail=f"Program {program_id} not found")

    if not program.get('feed_url'):
        raise HTTPException(status_code=400, detail=f"Program {program_id} has no feed URL")

    # Run sync in background
    def run_sync():
        try:
            service = AdtractionSyncService()
            service.sync_program(program_id)
        except Exception as e:
            logger.error(f"Background sync failed for {program_id}: {e}")

    background_tasks.add_task(run_sync)

    return SyncTriggerResponse(
        message=f"Sync started for {program['program_name']}",
        program_id=program_id,
        status="started"
    )


@router.post("/trigger-all")
async def trigger_sync_all(background_tasks: BackgroundTasks):
    """Trigger sync for all programs with feeds (for cron job)."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) as cnt FROM programs
            WHERE feed_url IS NOT NULL AND feed_url != ''
            AND status = 'active'
        """)
        count = cursor.fetchone()['cnt']

    if count == 0:
        raise HTTPException(status_code=400, detail="No programs with feeds found")

    # Run full sync in background
    def run_full_sync():
        try:
            service = AdtractionSyncService()
            result = service.sync_all_programs()
            logger.info(f"Full sync completed: {result['completed']}/{result['total']} programs")
        except Exception as e:
            logger.error(f"Full sync failed: {e}")

    background_tasks.add_task(run_full_sync)

    return {
        "message": f"Sync started for {count} programs",
        "programs_count": count,
        "status": "started"
    }


@router.get("/status/{program_id}")
async def get_sync_status(program_id: str, limit: int = 5):
    """Get recent sync logs for a program."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM sync_logs
            WHERE program_id = ?
            ORDER BY started_at DESC
            LIMIT ?
        """, (program_id, limit))
        logs = rows_to_dicts(cursor.fetchall())

    return {"logs": logs}


@router.get("/logs")
async def get_sync_logs(program_id: Optional[str] = None, limit: int = 50):
    """Get recent sync logs, optionally filtered by program."""
    with get_db() as conn:
        cursor = conn.cursor()
        if program_id:
            cursor.execute("""
                SELECT sl.*, p.program_name
                FROM sync_logs sl
                JOIN programs p ON sl.program_id = p.program_id
                WHERE sl.program_id = ?
                ORDER BY sl.started_at DESC
                LIMIT ?
            """, (program_id, limit))
        else:
            cursor.execute("""
                SELECT sl.*, p.program_name
                FROM sync_logs sl
                JOIN programs p ON sl.program_id = p.program_id
                ORDER BY sl.started_at DESC
                LIMIT ?
            """, (limit,))
        logs = rows_to_dicts(cursor.fetchall())

    return {"logs": logs}


@router.get("/stats")
async def get_sync_stats():
    """Get overall sync statistics."""
    with get_db() as conn:
        cursor = conn.cursor()

        # Total products
        cursor.execute("SELECT COUNT(*) as cnt FROM products")
        total_products = cursor.fetchone()['cnt']

        # Products by program
        cursor.execute("""
            SELECT p.program_name, p.products_count, p.last_sync_at
            FROM programs p
            WHERE p.products_count > 0
            ORDER BY p.products_count DESC
        """)
        programs = rows_to_dicts(cursor.fetchall())

        # Recent syncs
        cursor.execute("""
            SELECT status, COUNT(*) as cnt
            FROM sync_logs
            WHERE started_at > datetime('now', '-24 hours')
            GROUP BY status
        """)
        recent_syncs = {row['status']: row['cnt'] for row in cursor.fetchall()}

    return {
        "total_products": total_products,
        "programs_with_products": len(programs),
        "top_programs": programs[:10],
        "syncs_last_24h": recent_syncs
    }
