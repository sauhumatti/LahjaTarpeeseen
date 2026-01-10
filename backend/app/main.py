#!/usr/bin/env python3
"""
GiftShop API Server - Product management API using Adtraction feed data
"""
import sys
import os

# Add the parent directory to the Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import logging
from logging.handlers import RotatingFileHandler
from dotenv import load_dotenv
from typing import Optional

# Create logs directory if it doesn't exist
logs_dir = os.path.join(parent_dir, "logs")
os.makedirs(logs_dir, exist_ok=True)

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s:%(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add a file handler
log_file_path = os.path.join(logs_dir, "api_server.log")
file_handler = RotatingFileHandler(
    log_file_path,
    maxBytes=10485760,  # 10MB
    backupCount=5,
    encoding='utf-8'
)
file_handler.setFormatter(logging.Formatter('%(asctime)s:%(levelname)s - %(message)s'))
logger.addHandler(file_handler)
logger.propagate = False

logger.info(f"API Server starting. Log file: {log_file_path}")

# Import database modules
try:
    from database.supabase_api import (
        get_client, get_managed_gift_tags,
        add_managed_gift_tag, delete_managed_gift_tag
    )
    from database.storage import upload_image_from_url, delete_image
    logger.info("Successfully imported database modules")
except ImportError as e:
    logger.error(f"Error importing database modules: {e}", exc_info=True)
    raise

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(title="Gift Shop API")

# Add CORS middleware for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3007",
        "https://lahja.dev.sakualy.ai",
        "https://lahjatarpeeseen.fi",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import and include routers
try:
    from app.routers import sync, local_products, admin
    app.include_router(sync.router)
    app.include_router(local_products.router)
    app.include_router(admin.router)
    logger.info("Successfully imported routers (sync, local_products, admin)")
except ImportError as e:
    logger.warning(f"Could not import routers: {e}")

# Initialize SQLite database
try:
    from database.sqlite_db import init_database
    init_database()
    logger.info("SQLite database initialized")
except Exception as e:
    logger.warning(f"Could not initialize SQLite: {e}")

# Test Supabase connection
try:
    client = get_client()
    client.table('products').select('count', count='exact').execute()
    logger.info("Successfully verified Supabase connection")
except Exception as e:
    logger.error(f"Failed to connect to Supabase: {e}", exc_info=True)
    raise


@app.get("/products")
async def get_products(category: Optional[str] = None, domain: Optional[str] = None, limit: int = 50):
    """Get products with optional filters"""
    try:
        client = get_client()
        query = client.table('products').select('*')

        if category:
            query = query.eq('category', category)
        if domain:
            query = query.eq('domain', domain)

        query = query.limit(limit)
        response = query.execute()
        return {"products": response.data}
    except Exception as e:
        logger.error(f"Error fetching products: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/product/{product_id}")
async def get_product(product_id: int):
    """Get a single product by ID"""
    try:
        client = get_client()
        response = client.table('products').select('*').eq('id', product_id).execute()

        if not response.data:
            raise HTTPException(status_code=404, detail="Product not found")

        return {"product": response.data[0]}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching product {product_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/search")
async def search_products(query: str, limit: int = 10):
    """Search products by name/description (basic text search)"""
    try:
        client = get_client()
        # Use ilike for case-insensitive search
        response = client.table('products').select('*').ilike('name', f'%{query}%').limit(limit).execute()
        return {"results": response.data}
    except Exception as e:
        logger.error(f"Error searching products: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/categories")
async def get_categories():
    """Get all unique categories"""
    try:
        client = get_client()
        response = client.table('products').select('category').execute()
        categories = list(set(p['category'] for p in response.data if p.get('category')))
        return {"categories": sorted(categories)}
    except Exception as e:
        logger.error(f"Error fetching categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/tags")
async def get_tags():
    """Get all managed gift tags"""
    try:
        tags = get_managed_gift_tags()
        return {"tags": tags}
    except Exception as e:
        logger.error(f"Error fetching tags: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


@app.on_event("startup")
async def startup():
    """Verify database connections on startup"""
    try:
        client = get_client()
        client.table('products').select('count', count='exact').execute()
        logger.info("Startup: Supabase connection verified")
    except Exception as e:
        logger.error(f"Startup: Failed to connect to Supabase: {e}")
        raise


if __name__ == "__main__":
    import uvicorn
    import socket

    def check_port_available(port):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind(('0.0.0.0', port))
            return True
        except socket.error:
            return False
        finally:
            sock.close()

    port = 8000
    while not check_port_available(port) and port < 8020:
        logger.warning(f"Port {port} is in use, trying port {port + 1}")
        port += 1

    if port >= 8020:
        logger.error("No available ports found between 8000-8019")
        sys.exit(1)

    logger.info(f"Starting server on port {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)
