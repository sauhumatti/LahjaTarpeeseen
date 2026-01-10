"""
Local product search API endpoints.
Search and browse products in the local SQLite database.
"""
from fastapi import APIRouter, Query
from pydantic import BaseModel
from typing import Optional
import logging

from database.sqlite_db import get_db, rows_to_dicts, row_to_dict

router = APIRouter(prefix="/api/local-products", tags=["local-products"])
logger = logging.getLogger(__name__)


class ProductSearchParams(BaseModel):
    q: Optional[str] = None
    program_id: Optional[str] = None
    category: Optional[str] = None
    brand: Optional[str] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    in_stock: Optional[bool] = None
    limit: int = 50
    offset: int = 0


@router.get("/search")
async def search_products(
    q: Optional[str] = Query(None, description="Search query"),
    program_id: Optional[str] = Query(None, description="Filter by program ID"),
    category: Optional[str] = Query(None, description="Filter by category"),
    brand: Optional[str] = Query(None, description="Filter by brand"),
    min_price: Optional[float] = Query(None, description="Minimum price"),
    max_price: Optional[float] = Query(None, description="Maximum price"),
    in_stock: Optional[bool] = Query(None, description="Filter by stock status"),
    limit: int = Query(50, le=100, description="Max results"),
    offset: int = Query(0, description="Offset for pagination")
):
    """
    Search local products with various filters.
    Uses full-text search when query is provided.
    """
    with get_db() as conn:
        cursor = conn.cursor()

        # Build query
        conditions = []
        params = []

        # Full-text search
        if q and len(q) >= 2:
            # Use FTS for search
            conditions.append("""
                p.id IN (
                    SELECT rowid FROM products_fts
                    WHERE products_fts MATCH ?
                )
            """)
            # Escape special FTS characters and add prefix matching
            search_term = q.replace('"', '""').replace("'", "''")
            params.append(f'"{search_term}"*')

        if program_id:
            conditions.append("p.program_id = ?")
            params.append(program_id)

        if category:
            conditions.append("p.category LIKE ?")
            params.append(f"%{category}%")

        if brand:
            conditions.append("p.brand LIKE ?")
            params.append(f"%{brand}%")

        if min_price is not None:
            conditions.append("p.price >= ?")
            params.append(min_price)

        if max_price is not None:
            conditions.append("p.price <= ?")
            params.append(max_price)

        if in_stock is not None:
            conditions.append("p.in_stock = ?")
            params.append(1 if in_stock else 0)

        where_clause = " AND ".join(conditions) if conditions else "1=1"

        # Count total
        count_sql = f"""
            SELECT COUNT(*) as cnt
            FROM products p
            WHERE {where_clause}
        """
        cursor.execute(count_sql, params)
        total = cursor.fetchone()['cnt']

        # Fetch products with program info
        sql = f"""
            SELECT p.*, prog.program_name, prog.logo_url as program_logo,
                   CASE WHEN cp.id IS NOT NULL THEN 1 ELSE 0 END as is_curated
            FROM products p
            LEFT JOIN programs prog ON p.program_id = prog.program_id
            LEFT JOIN curated_products cp ON p.id = cp.local_product_id
            WHERE {where_clause}
            ORDER BY p.updated_at DESC
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        cursor.execute(sql, params)
        products = rows_to_dicts(cursor.fetchall())

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "products": products
    }


@router.get("/categories")
async def get_categories(program_id: Optional[str] = None):
    """Get available product categories with counts."""
    with get_db() as conn:
        cursor = conn.cursor()

        if program_id:
            cursor.execute("""
                SELECT category, COUNT(*) as count
                FROM products
                WHERE program_id = ? AND category IS NOT NULL AND category != ''
                GROUP BY category
                ORDER BY count DESC
            """, (program_id,))
        else:
            cursor.execute("""
                SELECT category, COUNT(*) as count
                FROM products
                WHERE category IS NOT NULL AND category != ''
                GROUP BY category
                ORDER BY count DESC
                LIMIT 100
            """)

        categories = rows_to_dicts(cursor.fetchall())

    return {"categories": categories}


@router.get("/brands")
async def get_brands(
    program_id: Optional[str] = None,
    category: Optional[str] = None
):
    """Get available brands with counts."""
    with get_db() as conn:
        cursor = conn.cursor()

        conditions = ["brand IS NOT NULL", "brand != ''"]
        params = []

        if program_id:
            conditions.append("program_id = ?")
            params.append(program_id)

        if category:
            conditions.append("category LIKE ?")
            params.append(f"%{category}%")

        where_clause = " AND ".join(conditions)

        cursor.execute(f"""
            SELECT brand, COUNT(*) as count
            FROM products
            WHERE {where_clause}
            GROUP BY brand
            ORDER BY count DESC
            LIMIT 100
        """, params)

        brands = rows_to_dicts(cursor.fetchall())

    return {"brands": brands}


@router.get("/programs")
async def get_product_programs():
    """Get programs that have products in the database."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.program_id, p.program_name, p.logo_url, p.category_name,
                   p.products_count, p.last_sync_at
            FROM programs p
            WHERE p.products_count > 0
            ORDER BY p.products_count DESC
        """)
        programs = rows_to_dicts(cursor.fetchall())

    return {"programs": programs}


@router.get("/{product_id}")
async def get_product(product_id: int):
    """Get a single product by ID."""
    with get_db() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT p.*, prog.program_name, prog.program_url, prog.logo_url as program_logo,
                   prog.commission_rate,
                   CASE WHEN cp.id IS NOT NULL THEN 1 ELSE 0 END as is_curated,
                   cp.supabase_product_id, cp.curated_by, cp.curated_at
            FROM products p
            LEFT JOIN programs prog ON p.program_id = prog.program_id
            LEFT JOIN curated_products cp ON p.id = cp.local_product_id
            WHERE p.id = ?
        """, (product_id,))

        product = row_to_dict(cursor.fetchone())

    if not product:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Product not found")

    return {"product": product}


@router.get("/stats/overview")
async def get_product_stats():
    """Get product statistics overview."""
    with get_db() as conn:
        cursor = conn.cursor()

        # Total products
        cursor.execute("SELECT COUNT(*) as cnt FROM products")
        total = cursor.fetchone()['cnt']

        # In stock
        cursor.execute("SELECT COUNT(*) as cnt FROM products WHERE in_stock = 1")
        in_stock = cursor.fetchone()['cnt']

        # Curated
        cursor.execute("SELECT COUNT(*) as cnt FROM curated_products")
        curated = cursor.fetchone()['cnt']

        # By price range
        cursor.execute("""
            SELECT
                SUM(CASE WHEN price < 20 THEN 1 ELSE 0 END) as under_20,
                SUM(CASE WHEN price >= 20 AND price < 50 THEN 1 ELSE 0 END) as range_20_50,
                SUM(CASE WHEN price >= 50 AND price < 100 THEN 1 ELSE 0 END) as range_50_100,
                SUM(CASE WHEN price >= 100 THEN 1 ELSE 0 END) as over_100
            FROM products
        """)
        price_ranges = row_to_dict(cursor.fetchone())

        # Top categories
        cursor.execute("""
            SELECT category, COUNT(*) as count
            FROM products
            WHERE category IS NOT NULL AND category != ''
            GROUP BY category
            ORDER BY count DESC
            LIMIT 10
        """)
        top_categories = rows_to_dicts(cursor.fetchall())

    return {
        "total_products": total,
        "in_stock": in_stock,
        "curated": curated,
        "price_ranges": price_ranges,
        "top_categories": top_categories
    }
