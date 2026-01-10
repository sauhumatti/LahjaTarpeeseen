#!/usr/bin/env python3
"""FastAPI server for Paju 🐱 chatbot API."""

import os
import uuid
import shutil
from typing import Optional
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from chatbot import PajuChatbot, ProductSearch, get_embedding

# Uploads directory
UPLOADS_DIR = os.path.join(os.path.dirname(__file__), '..', 'uploads')
os.makedirs(UPLOADS_DIR, exist_ok=True)

# Initialize FastAPI app
app = FastAPI(
    title="Paju 🐱 Gift Recommendation API",
    description="AI-powered gift recommendation chatbot for lahjatarpeeseen.fi",
    version="1.0.0"
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store chatbot sessions
sessions: dict[str, PajuChatbot] = {}

# Mount uploads directory for static file serving
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


class ProductResponse(BaseModel):
    id: int
    name: str
    brand: str
    price: float
    image_url: str
    product_url: str
    gift_category: str
    similarity: float


class ChatResponse(BaseModel):
    message: str
    products: list[ProductResponse]
    session_id: str


class HealthResponse(BaseModel):
    status: str
    vectors_count: int
    embeddings_count: int


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Check API health and database status."""
    import sqlite3
    import requests as req

    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')
    qdrant_url = "http://localhost:6333"

    try:
        # Check Qdrant
        resp = req.get(f"{qdrant_url}/collections/products", timeout=5)
        if resp.status_code == 200:
            vectors_count = resp.json()['result']['points_count']
        else:
            vectors_count = 0

        # Check SQLite embeddings
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM product_embeddings")
        embeddings_count = cur.fetchone()[0]
        conn.close()

        return HealthResponse(
            status="healthy",
            vectors_count=vectors_count,
            embeddings_count=embeddings_count
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/admin/upload")
async def upload_image(file: UploadFile = File(...)):
    """Upload an image file and return the URL."""
    # Validate file type
    allowed_types = {'image/jpeg', 'image/png', 'image/gif', 'image/webp'}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail=f"File type {file.content_type} not allowed. Use JPEG, PNG, GIF, or WebP.")

    # Generate unique filename
    ext = os.path.splitext(file.filename)[1] if file.filename else '.jpg'
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join(UPLOADS_DIR, filename)

    try:
        # Save file
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Return the URL path
        return {"url": f"/uploads/{filename}", "filename": filename}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Send a message to Paju and get gift recommendations."""
    # Get or create session
    session_id = request.session_id or str(uuid.uuid4())

    if session_id not in sessions:
        sessions[session_id] = PajuChatbot()

    chatbot = sessions[session_id]

    try:
        result = chatbot.chat(request.message)

        return ChatResponse(
            message=result["message"],
            products=[
                ProductResponse(
                    id=p["id"],
                    name=p["name"],
                    brand=p["brand"],
                    price=p["price"],
                    image_url=p["image_url"],
                    product_url=p["product_url"],
                    gift_category=p["gift_category"],
                    similarity=p["similarity"]
                )
                for p in result["products"]
            ],
            session_id=session_id
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat/reset")
async def reset_chat(session_id: Optional[str] = None):
    """Reset a chat session."""
    if session_id and session_id in sessions:
        sessions[session_id].reset()
        return {"status": "reset", "session_id": session_id}
    elif session_id:
        return {"status": "session_not_found", "session_id": session_id}
    else:
        # Clear all sessions
        sessions.clear()
        return {"status": "all_sessions_cleared"}


@app.get("/categories")
async def get_categories():
    """Get all gift categories."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("""
            SELECT DISTINCT gift_category, COUNT(*) as product_count
            FROM category_mappings cm
            JOIN products p ON p.category = cm.original_category
            WHERE p.in_stock = 1
            GROUP BY gift_category
            ORDER BY gift_category
        """)
        categories = [
            {"name": row[0], "product_count": row[1]}
            for row in cur.fetchall()
        ]
        conn.close()
        return {"categories": categories}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/categories/{category_slug}/products")
async def get_products_by_category(category_slug: str, limit: int = 50, offset: int = 0):
    """Get products by gift category slug."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    # Convert slug to category name (e.g., "beauty-fragrances" -> "Beauty & Fragrances")
    slug_to_category = {
        "beauty-fragrances": "Beauty & Fragrances",
        "books-media": "Books & Media",
        "electronics-gadgets": "Electronics & Gadgets",
        "fashion-clothing": "Fashion & Clothing",
        "food-drinks": "Food & Drinks",
        "home-decor": "Home & Decor",
        "jewelry-accessories": "Jewelry & Accessories",
        "kids-baby": "Kids & Baby",
        "pets": "Pets",
        "sports-outdoors": "Sports & Outdoors",
        "toys-games": "Toys & Games"
    }

    category_name = slug_to_category.get(category_slug)
    if not category_name:
        raise HTTPException(status_code=404, detail=f"Category '{category_slug}' not found")

    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("""
            SELECT p.id, p.name, p.brand, p.category, cm.gift_category,
                   p.price, p.image_url, p.product_url, p.tracking_url, p.description
            FROM products p
            JOIN category_mappings cm ON p.category = cm.original_category
            WHERE cm.gift_category = ? AND p.in_stock = 1
            ORDER BY p.price DESC
            LIMIT ? OFFSET ?
        """, (category_name, limit, offset))

        products = []
        for row in cur.fetchall():
            products.append({
                "id": row[0],
                "name": row[1],
                "brand": row[2] or "",
                "category": row[3] or "",
                "gift_category": row[4] or "",
                "price": row[5] or 0.0,
                "image_url": row[6] or "",
                "product_url": row[8] or row[7] or "",  # tracking_url or product_url
                "description": row[9] or ""
            })

        # Get total count
        cur.execute("""
            SELECT COUNT(*)
            FROM products p
            JOIN category_mappings cm ON p.category = cm.original_category
            WHERE cm.gift_category = ? AND p.in_stock = 1
        """, (category_name,))
        total = cur.fetchone()[0]

        conn.close()
        return {
            "category": category_name,
            "products": products,
            "total": total,
            "limit": limit,
            "offset": offset
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/products/popular")
async def get_popular_products(limit: int = 8):
    """Get popular products across categories."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        # Get some products from different categories to show variety
        cur.execute("""
            SELECT p.id, p.name, p.brand, p.category, cm.gift_category,
                   p.price, p.image_url, p.product_url, p.tracking_url, p.description
            FROM products p
            JOIN category_mappings cm ON p.category = cm.original_category
            WHERE p.in_stock = 1
            GROUP BY cm.gift_category
            ORDER BY RANDOM()
            LIMIT ?
        """, (limit,))

        products = []
        for row in cur.fetchall():
            products.append({
                "id": row[0],
                "name": row[1],
                "brand": row[2] or "",
                "category": row[3] or "",
                "gift_category": row[4] or "",
                "price": row[5] or 0.0,
                "image_url": row[6] or "",
                "product_url": row[8] or row[7] or "",
                "description": row[9] or ""
            })

        conn.close()
        return {"products": products}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/products/{product_id}")
async def get_product(product_id: int):
    """Get a single product by ID."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("""
            SELECT p.id, p.name, p.brand, p.category, cm.gift_category,
                   p.price, p.image_url, p.product_url, p.tracking_url, p.description
            FROM products p
            JOIN category_mappings cm ON p.category = cm.original_category
            WHERE p.id = ?
        """, (product_id,))

        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Product {product_id} not found")

        product = {
            "id": row[0],
            "name": row[1],
            "brand": row[2] or "",
            "category": row[3] or "",
            "gift_category": row[4] or "",
            "price": row[5] or 0.0,
            "image_url": row[6] or "",
            "product_url": row[8] or row[7] or "",
            "description": row[9] or ""
        }

        conn.close()
        return {"product": product}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def root():
    """API root - welcome message."""
    return {
        "name": "Paju 🐱 Gift Recommendation API",
        "version": "1.0.0",
        "endpoints": {
            "POST /chat": "Send a message and get recommendations",
            "POST /chat/reset": "Reset chat session",
            "GET /health": "Check API health",
            "GET /categories": "Get all gift categories",
            "GET /categories/{slug}/products": "Get products by category",
            "GET /products/popular": "Get popular products",
            "GET /products/{id}": "Get a single product"
        }
    }


# ============ ADMIN ENDPOINTS ============

@app.get("/admin/stats")
async def admin_stats():
    """Get admin dashboard stats."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM products")
        products_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM products WHERE in_stock = 1")
        in_stock_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM programs")
        programs_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM collections")
        collections_count = cur.fetchone()[0]

        conn.close()
        return {
            "products_count": products_count,
            "in_stock_count": in_stock_count,
            "programs_count": programs_count,
            "collections_count": collections_count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/admin/products")
async def admin_products(
    page: int = 1,
    per_page: int = 50,
    search: str = "",
    brand: str = "",
    in_stock: str = "",
    min_price: str = "",
    max_price: str = ""
):
    """Get products with filtering for admin."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        where_clauses = []
        params = []

        if search:
            where_clauses.append("(name LIKE ? OR brand LIKE ? OR description LIKE ?)")
            params.extend([f'%{search}%'] * 3)
        if brand:
            where_clauses.append("brand LIKE ?")
            params.append(f'%{brand}%')
        if in_stock:
            where_clauses.append("in_stock = ?")
            params.append(int(in_stock))
        if min_price:
            where_clauses.append("price >= ?")
            params.append(float(min_price))
        if max_price:
            where_clauses.append("price <= ?")
            params.append(float(max_price))

        where_sql = " WHERE " + " AND ".join(where_clauses) if where_clauses else ""

        cur.execute(f"SELECT COUNT(*) FROM products{where_sql}", params)
        total = cur.fetchone()[0]

        offset = (page - 1) * per_page
        cur.execute(
            f"SELECT id, name, brand, price, image_url, product_url, in_stock, category FROM products{where_sql} ORDER BY updated_at DESC LIMIT ? OFFSET ?",
            params + [per_page, offset]
        )

        items = [dict(row) for row in cur.fetchall()]
        conn.close()

        return {"items": items, "total": total, "page": page, "per_page": per_page}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Initialize ProductSearch for hybrid search
_product_search = None

def get_product_search():
    global _product_search
    if _product_search is None:
        _product_search = ProductSearch()
    return _product_search


@app.get("/admin/products/hybrid-search")
async def admin_hybrid_search(
    query: str = "",
    page: int = 1,
    per_page: int = 50,
    in_stock: str = "1",
    min_price: str = "",
    max_price: str = ""
):
    """Hybrid vector + SQL search for admin products."""
    import sqlite3

    if not query or len(query.strip()) < 2:
        # Fall back to regular search if no query
        return await admin_products(page, per_page, "", "", in_stock, min_price, max_price)

    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        # Get query embedding
        query_embedding = get_embedding(query)

        # Get ProductSearch instance
        search = get_product_search()

        # Build ChromaDB where filter for price
        where_filter = None
        price_conditions = []

        if min_price:
            price_conditions.append({"price": {"$gte": float(min_price)}})
        if max_price:
            price_conditions.append({"price": {"$lte": float(max_price)}})

        if len(price_conditions) == 2:
            where_filter = {"$and": price_conditions}
        elif len(price_conditions) == 1:
            where_filter = price_conditions[0]

        # Query ChromaDB for semantic matches - get extra results for filtering
        results = search.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(500, per_page * 10),
            where=where_filter,
            include=["distances", "metadatas"]
        )

        product_ids = []
        distances = []
        if results['ids'] and results['ids'][0]:
            product_ids = [int(pid) for pid in results['ids'][0]]
            distances = results['distances'][0]

        # Create distance lookup
        distance_map = {pid: dist for pid, dist in zip(product_ids, distances)}

        # ALSO get exact title matches from SQL (these might not be in vector results)
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        # Build SQL filters for title match query
        title_where = ["name LIKE ?"]
        title_params = [f'%{query}%']

        if in_stock:
            title_where.append("in_stock = ?")
            title_params.append(int(in_stock))
        if min_price:
            title_where.append("price >= ?")
            title_params.append(float(min_price))
        if max_price:
            title_where.append("price <= ?")
            title_params.append(float(max_price))

        title_sql = " WHERE " + " AND ".join(title_where)
        cur.execute(
            f"SELECT id FROM products{title_sql} LIMIT 100",
            title_params
        )
        title_match_ids = set(row[0] for row in cur.fetchall())

        # Merge title matches with vector results (title matches get priority)
        all_product_ids = list(title_match_ids) + [pid for pid in product_ids if pid not in title_match_ids]

        if not all_product_ids:
            conn.close()
            return {"items": [], "total": 0, "page": page, "per_page": per_page, "search_type": "hybrid"}

        # Get full product details
        placeholders = ','.join('?' * len(all_product_ids))
        where_clauses = [f"id IN ({placeholders})"]
        params = list(all_product_ids)

        if in_stock:
            where_clauses.append("in_stock = ?")
            params.append(int(in_stock))

        where_sql = " WHERE " + " AND ".join(where_clauses)

        # Get total count
        cur.execute(f"SELECT COUNT(*) FROM products{where_sql}", params)
        total = cur.fetchone()[0]

        # Get results with program name
        cur.execute(
            f"""SELECT p.id, p.name, p.brand, p.price, p.image_url, p.product_url, p.in_stock, p.category, pr.program_name
                FROM products p
                LEFT JOIN programs pr ON p.program_id = pr.program_id
                {where_sql.replace('id IN', 'p.id IN').replace('in_stock', 'p.in_stock')}""",
            params
        )

        rows = cur.fetchall()
        conn.close()

        # Prepare query terms for title matching
        query_lower = query.lower().strip()
        query_words = set(query_lower.split())

        # Sort by similarity with title match boost
        items = []
        for row in rows:
            item = dict(row)

            # Base similarity from vector search (or 0.5 if not in vector results)
            if item['id'] in distance_map:
                base_similarity = 1 - distance_map[item['id']]
            else:
                # Product found via SQL title match but not in vector results
                base_similarity = 0.5

            # Calculate title match boost
            name_lower = (item.get('name') or '').lower()
            title_boost = 0.0

            # Exact query in title (highest boost)
            if query_lower in name_lower:
                title_boost = 0.5
            else:
                # Partial word matches in title
                name_words = set(name_lower.split())
                matching_words = query_words & name_words
                if matching_words:
                    title_boost = 0.3 * (len(matching_words) / len(query_words))

            # Combined score: base similarity + title boost (capped at 1.0)
            item['similarity'] = round(min(1.0, base_similarity + title_boost), 3)
            item['title_match'] = title_boost > 0
            items.append(item)

        # Sort by: 1) title_match first, 2) then by similarity score
        items.sort(key=lambda x: (x.get('title_match', False), x.get('similarity', 0)), reverse=True)

        # Paginate
        offset = (page - 1) * per_page
        paginated_items = items[offset:offset + per_page]

        return {
            "items": paginated_items,
            "total": total,
            "page": page,
            "per_page": per_page,
            "search_type": "hybrid"
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/collections")
async def get_public_collections(
    frontpage: bool = False,
    lahjaideat: bool = False
):
    """Get public collections for frontend display."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        # Build query based on filters
        if frontpage:
            cur.execute("""
                SELECT c.id, c.slug, c.name, c.description, c.image_url,
                       c.frontpage_priority, c.lahjaideat_priority,
                       COUNT(cp.product_id) as product_count
                FROM collections c
                LEFT JOIN collection_products cp ON c.id = cp.collection_id
                WHERE c.is_active = 1 AND c.show_on_frontpage = 1
                GROUP BY c.id
                ORDER BY c.frontpage_priority ASC, c.name ASC
            """)
        elif lahjaideat:
            cur.execute("""
                SELECT c.id, c.slug, c.name, c.description, c.image_url,
                       c.frontpage_priority, c.lahjaideat_priority,
                       COUNT(cp.product_id) as product_count
                FROM collections c
                LEFT JOIN collection_products cp ON c.id = cp.collection_id
                WHERE c.is_active = 1
                GROUP BY c.id
                ORDER BY c.lahjaideat_priority ASC, c.name ASC
            """)
        else:
            cur.execute("""
                SELECT c.id, c.slug, c.name, c.description, c.image_url,
                       c.frontpage_priority, c.lahjaideat_priority,
                       COUNT(cp.product_id) as product_count
                FROM collections c
                LEFT JOIN collection_products cp ON c.id = cp.collection_id
                WHERE c.is_active = 1
                GROUP BY c.id
                ORDER BY c.name ASC
            """)

        collections = [dict(row) for row in cur.fetchall()]
        conn.close()

        return collections
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/collections/{slug}")
async def get_collection_by_slug(slug: str):
    """Get a single collection with its products by slug."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        # Get collection
        cur.execute("""
            SELECT c.id, c.slug, c.name, c.description, c.image_url
            FROM collections c
            WHERE c.slug = ? AND c.is_active = 1
        """, [slug])

        row = cur.fetchone()
        if not row:
            conn.close()
            raise HTTPException(status_code=404, detail="Collection not found")

        collection = dict(row)

        # Get products in collection
        cur.execute("""
            SELECT p.id, p.name, p.brand, p.description, p.price, p.original_price,
                   p.image_url, p.product_url, p.tracking_url, p.in_stock,
                   cp.sort_order as priority, cp.comment as recommendation
            FROM products p
            JOIN collection_products cp ON p.id = cp.product_id
            WHERE cp.collection_id = ? AND p.in_stock = 1
            ORDER BY cp.sort_order ASC, p.name
        """, [collection['id']])

        collection['products'] = [dict(row) for row in cur.fetchall()]
        conn.close()

        return collection
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/admin/collections")
async def admin_collections():
    """Get all collections for admin."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        cur.execute("""
            SELECT c.*, COUNT(cp.product_id) as product_count
            FROM collections c
            LEFT JOIN collection_products cp ON c.id = cp.collection_id
            GROUP BY c.id
            ORDER BY c.sort_order, c.name
        """)
        collections = [dict(row) for row in cur.fetchall()]
        conn.close()

        return collections
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class CollectionCreate(BaseModel):
    name: str
    slug: str
    description: str = ""
    image_url: str = ""
    is_active: bool = True
    show_on_frontpage: bool = False
    frontpage_priority: int = 0
    lahjaideat_priority: int = 0


@app.post("/admin/collections")
async def create_collection(data: CollectionCreate):
    """Create a new collection."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO collections (name, slug, description, image_url, is_active, show_on_frontpage, frontpage_priority, lahjaideat_priority)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, [data.name, data.slug, data.description, data.image_url,
              1 if data.is_active else 0, 1 if data.show_on_frontpage else 0,
              data.frontpage_priority, data.lahjaideat_priority])
        conn.commit()
        collection_id = cur.lastrowid
        conn.close()

        return {"id": collection_id, "success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/admin/collections/{collection_id}")
async def update_collection(collection_id: int, data: CollectionCreate):
    """Update a collection."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("""
            UPDATE collections SET name=?, slug=?, description=?, image_url=?,
                   is_active=?, show_on_frontpage=?, frontpage_priority=?, lahjaideat_priority=?,
                   updated_at=CURRENT_TIMESTAMP
            WHERE id=?
        """, [data.name, data.slug, data.description, data.image_url,
              1 if data.is_active else 0, 1 if data.show_on_frontpage else 0,
              data.frontpage_priority, data.lahjaideat_priority, collection_id])
        conn.commit()
        conn.close()

        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/admin/collections/{collection_id}")
async def delete_collection(collection_id: int):
    """Delete a collection."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("DELETE FROM collection_products WHERE collection_id=?", [collection_id])
        cur.execute("DELETE FROM collections WHERE id=?", [collection_id])
        conn.commit()
        conn.close()

        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/admin/collections/{collection_id}/products")
async def get_collection_products(collection_id: int):
    """Get products in a collection."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        cur.execute("""
            SELECT p.id, p.name, p.brand, p.price, p.image_url,
                   p.product_url, pr.program_name,
                   cp.sort_order as priority, cp.comment
            FROM products p
            JOIN collection_products cp ON p.id = cp.product_id
            LEFT JOIN programs pr ON p.program_id = pr.program_id
            WHERE cp.collection_id = ?
            ORDER BY cp.sort_order ASC, cp.added_at DESC
        """, [collection_id])

        products = [dict(row) for row in cur.fetchall()]
        conn.close()

        return products
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class ProductAdd(BaseModel):
    product_id: int
    priority: int = 0
    comment: str = None


class ProductUpdate(BaseModel):
    priority: int = None
    comment: str = None


@app.post("/admin/collections/{collection_id}/products")
async def add_product_to_collection(collection_id: int, data: ProductAdd):
    """Add a product to a collection."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("""
            INSERT OR IGNORE INTO collection_products (collection_id, product_id, sort_order, comment)
            VALUES (?, ?, ?, ?)
        """, [collection_id, data.product_id, data.priority, data.comment])
        conn.commit()
        conn.close()

        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/admin/collections/{collection_id}/products/{product_id}")
async def update_collection_product(collection_id: int, product_id: int, data: ProductUpdate):
    """Update a product's priority and comment in a collection."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()

        updates = []
        params = []
        if data.priority is not None:
            updates.append("sort_order = ?")
            params.append(data.priority)
        if data.comment is not None:
            updates.append("comment = ?")
            params.append(data.comment)

        if updates:
            params.extend([collection_id, product_id])
            cur.execute(f"""
                UPDATE collection_products
                SET {', '.join(updates)}
                WHERE collection_id = ? AND product_id = ?
            """, params)
            conn.commit()

        conn.close()
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/admin/collections/{collection_id}/products/{product_id}")
async def remove_product_from_collection(collection_id: int, product_id: int):
    """Remove a product from a collection."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("DELETE FROM collection_products WHERE collection_id=? AND product_id=?",
                    [collection_id, product_id])
        conn.commit()
        conn.close()

        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/admin/export")
async def export_to_frontend():
    """Export collections to frontend JSON."""
    import sqlite3
    import json
    from datetime import datetime

    db_path = os.path.join(os.path.dirname(__file__), 'data', 'products.db')
    frontend_data_path = os.path.join(os.path.dirname(__file__), '..', 'frontend', 'public', 'data')

    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()

        cur.execute("""
            SELECT id, slug, name, description, image_url
            FROM collections
            WHERE is_active = 1
            ORDER BY sort_order, name
        """)

        collections = []
        total_products = 0

        for row in cur.fetchall():
            collection = {
                "id": row[0],
                "slug": row[1],
                "name": row[2],
                "description": row[3],
                "image_url": row[4],
                "products": []
            }

            cur.execute("""
                SELECT p.id, p.name, p.brand, p.description, p.price, p.original_price,
                       p.currency, p.image_url, p.product_url, p.tracking_url, p.category, p.in_stock
                FROM products p
                JOIN collection_products cp ON p.id = cp.product_id
                WHERE cp.collection_id = ? AND p.in_stock = 1
                ORDER BY cp.sort_order, cp.added_at DESC
            """, [row[0]])

            for prod in cur.fetchall():
                collection["products"].append({
                    "id": prod[0],
                    "name": prod[1],
                    "brand": prod[2],
                    "description": prod[3],
                    "price": prod[4],
                    "original_price": prod[5],
                    "currency": prod[6] or "EUR",
                    "image_url": prod[7],
                    "product_url": prod[8],
                    "tracking_url": prod[9],
                    "category": prod[10],
                    "in_stock": bool(prod[11])
                })
                total_products += 1

            collections.append(collection)

        conn.close()

        os.makedirs(frontend_data_path, exist_ok=True)

        output = {
            "generated_at": datetime.now().isoformat(),
            "collections": collections
        }

        with open(os.path.join(frontend_data_path, 'collections.json'), 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)

        return {"success": True, "collections": len(collections), "products": total_products}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
