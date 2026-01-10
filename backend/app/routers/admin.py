"""
Admin API endpoints.
Authentication, curation, and admin operations.
"""
import os
import secrets
from datetime import datetime, timedelta
from typing import Optional
import logging
import hashlib
import hmac
import base64
import json

from fastapi import APIRouter, HTTPException, Depends, Response, Cookie
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from database.sqlite_db import get_db, row_to_dict, rows_to_dicts

router = APIRouter(prefix="/api/admin", tags=["admin"])
logger = logging.getLogger(__name__)

# JWT-like token configuration
JWT_SECRET = os.getenv("JWT_SECRET", secrets.token_hex(32))
TOKEN_EXPIRY_HOURS = 24 * 7  # 7 days

security = HTTPBearer(auto_error=False)


# ============ Models ============

class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    success: bool
    username: str
    display_name: str
    token: str


class CurateRequest(BaseModel):
    local_product_id: int
    curator_notes: Optional[str] = None
    tags: list[str] = []


class UserInfo(BaseModel):
    username: str
    display_name: str


# ============ Auth Helpers ============

def hash_password(password: str) -> str:
    """Hash password with SHA256 + salt."""
    salt = "lahjatarpeeseen_salt_2024"
    return hashlib.sha256(f"{password}{salt}".encode()).hexdigest()


def create_token(username: str) -> str:
    """Create a simple signed token."""
    payload = {
        "username": username,
        "exp": (datetime.utcnow() + timedelta(hours=TOKEN_EXPIRY_HOURS)).isoformat()
    }
    payload_json = json.dumps(payload)
    payload_b64 = base64.urlsafe_b64encode(payload_json.encode()).decode()

    signature = hmac.new(
        JWT_SECRET.encode(),
        payload_b64.encode(),
        hashlib.sha256
    ).hexdigest()

    return f"{payload_b64}.{signature}"


def verify_token(token: str) -> Optional[dict]:
    """Verify token and return payload if valid."""
    try:
        parts = token.split(".")
        if len(parts) != 2:
            return None

        payload_b64, signature = parts

        # Verify signature
        expected_sig = hmac.new(
            JWT_SECRET.encode(),
            payload_b64.encode(),
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(signature, expected_sig):
            return None

        # Decode payload
        payload_json = base64.urlsafe_b64decode(payload_b64).decode()
        payload = json.loads(payload_json)

        # Check expiry
        exp = datetime.fromisoformat(payload["exp"])
        if datetime.utcnow() > exp:
            return None

        return payload

    except Exception as e:
        logger.warning(f"Token verification failed: {e}")
        return None


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    auth_token: Optional[str] = Cookie(None)
) -> UserInfo:
    """Get current user from token (header or cookie)."""
    token = None

    # Try Authorization header first
    if credentials:
        token = credentials.credentials

    # Fall back to cookie
    if not token and auth_token:
        token = auth_token

    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    # Get user from database
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT username, display_name FROM users WHERE username = ?",
            (payload["username"],)
        )
        user = row_to_dict(cursor.fetchone())

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return UserInfo(username=user["username"], display_name=user["display_name"] or user["username"])


# ============ Auth Endpoints ============

@router.post("/login")
async def login(request: LoginRequest, response: Response):
    """Login and get auth token."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM users WHERE username = ?",
            (request.username,)
        )
        user = row_to_dict(cursor.fetchone())

    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    password_hash = hash_password(request.password)
    if user["password_hash"] != password_hash:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    # Update last login
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET last_login_at = CURRENT_TIMESTAMP WHERE username = ?",
            (request.username,)
        )
        conn.commit()

    token = create_token(request.username)

    # Set cookie for browser-based auth
    response.set_cookie(
        key="auth_token",
        value=token,
        httponly=True,
        max_age=TOKEN_EXPIRY_HOURS * 3600,
        samesite="lax"
    )

    return LoginResponse(
        success=True,
        username=user["username"],
        display_name=user["display_name"] or user["username"],
        token=token
    )


@router.post("/logout")
async def logout(response: Response):
    """Logout and clear auth cookie."""
    response.delete_cookie("auth_token")
    return {"success": True, "message": "Logged out"}


@router.get("/me")
async def get_me(user: UserInfo = Depends(get_current_user)):
    """Get current user info."""
    return user


# ============ Curation Endpoints ============

@router.post("/curate")
async def curate_product(
    request: CurateRequest,
    user: UserInfo = Depends(get_current_user)
):
    """
    Curate a product: copy to Supabase with image.
    """
    # Get product from local database
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.*, prog.program_name
            FROM products p
            LEFT JOIN programs prog ON p.program_id = prog.program_id
            WHERE p.id = ?
        """, (request.local_product_id,))
        product = row_to_dict(cursor.fetchone())

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Check if already curated
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM curated_products WHERE local_product_id = ?",
            (request.local_product_id,)
        )
        existing = row_to_dict(cursor.fetchone())

    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Product already curated (Supabase ID: {existing['supabase_product_id']})"
        )

    # Import Supabase functions
    try:
        from database.supabase_api import get_client
        from database.storage import upload_image_from_url
    except ImportError as e:
        raise HTTPException(status_code=500, detail=f"Supabase modules not available: {e}")

    supabase = get_client(admin=True)

    # Upload image to Supabase storage
    image_path = None
    if product.get("image_url"):
        try:
            # Generate a temporary product ID for image naming
            temp_id = f"temp_{request.local_product_id}"
            image_result = upload_image_from_url(
                product["image_url"],
                "product-images",
                temp_id
            )
            if image_result:
                image_path = image_result.get("public_url")
                logger.info(f"Uploaded image: {image_path}")
        except Exception as e:
            logger.warning(f"Failed to upload image: {e}")
            # Continue without image


    # Insert into Supabase products table
    supabase_product = {
        "name": product["name"],
        "description": product.get("description"),
        "price": product.get("price"),
        "url": product.get("tracking_url") or product.get("product_url"),
        "image_path": image_path,
        "image_url": product.get("image_url"),  # Original image URL
        "domain": product.get("program_id"),
        "category": product.get("category"),
        "tags": request.tags if request.tags else [],
        "features": [f"Brand: {product['brand']}"] if product.get("brand") else [],
        "affiliate_url": product.get("tracking_url"),
    }

    try:
        result = supabase.table("products").insert(supabase_product).execute()
        supabase_id = result.data[0]["id"] if result.data else None
    except Exception as e:
        logger.error(f"Failed to insert into Supabase: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save to Supabase: {e}")

    # Update image path with correct product ID
    if image_path and supabase_id:
        try:
            # Re-upload with correct ID (optional, or just update the path)
            new_image_result = upload_image_from_url(
                product["image_url"],
                "product-images",
                str(supabase_id)
            )
            if new_image_result:
                new_image_path = new_image_result.get("public_url")
                supabase.table("products").update({
                    "image_path": new_image_path
                }).eq("id", supabase_id).execute()
                image_path = new_image_path
        except Exception as e:
            logger.warning(f"Failed to update image path: {e}")

    # Record curation in local database
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO curated_products (
                local_product_id, supabase_product_id, curator_notes, curated_by
            ) VALUES (?, ?, ?, ?)
        """, (
            request.local_product_id,
            supabase_id,
            request.curator_notes,
            user.username
        ))
        conn.commit()

    return {
        "success": True,
        "supabase_product_id": supabase_id,
        "image_uploaded": bool(image_path),
        "image_path": image_path,
        "curated_by": user.username
    }


@router.delete("/curate/{supabase_product_id}")
async def uncurate_product(
    supabase_product_id: int,
    user: UserInfo = Depends(get_current_user)
):
    """Remove a product from curation (delete from Supabase)."""
    # Get curation record
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM curated_products WHERE supabase_product_id = ?",
            (supabase_product_id,)
        )
        curation = row_to_dict(cursor.fetchone())

    if not curation:
        raise HTTPException(status_code=404, detail="Curated product not found")

    # Delete from Supabase
    try:
        from database.supabase_api import get_client
        supabase = get_client(admin=True)
        supabase.table("products").delete().eq("id", supabase_product_id).execute()
    except Exception as e:
        logger.error(f"Failed to delete from Supabase: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete from Supabase: {e}")

    # Delete local curation record
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM curated_products WHERE supabase_product_id = ?",
            (supabase_product_id,)
        )
        conn.commit()

    return {"success": True, "message": f"Product {supabase_product_id} removed from curation"}


@router.get("/curated")
async def list_curated_products(
    limit: int = 50,
    offset: int = 0,
    user: UserInfo = Depends(get_current_user)
):
    """List all curated products."""
    with get_db() as conn:
        cursor = conn.cursor()

        # Count total
        cursor.execute("SELECT COUNT(*) as cnt FROM curated_products")
        total = cursor.fetchone()['cnt']

        # Get curated products with local product info
        cursor.execute("""
            SELECT cp.*, p.name, p.price, p.image_url, p.brand, p.category,
                   prog.program_name
            FROM curated_products cp
            JOIN products p ON cp.local_product_id = p.id
            LEFT JOIN programs prog ON p.program_id = prog.program_id
            ORDER BY cp.curated_at DESC
            LIMIT ? OFFSET ?
        """, (limit, offset))
        products = rows_to_dicts(cursor.fetchall())

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "products": products
    }


# ============ User Management ============

def initialize_users():
    """Initialize default admin users."""
    users = [
        {"username": "saku", "password": "Lahja2024!Saku", "display_name": "Saku"},
        {"username": "milla", "password": "Lahja2024!Milla", "display_name": "Milla"},
    ]

    with get_db() as conn:
        cursor = conn.cursor()
        for user in users:
            password_hash = hash_password(user["password"])
            cursor.execute("""
                INSERT INTO users (username, password_hash, display_name)
                VALUES (?, ?, ?)
                ON CONFLICT(username) DO UPDATE SET
                    password_hash = excluded.password_hash,
                    display_name = excluded.display_name
            """, (user["username"], password_hash, user["display_name"]))
        conn.commit()
        logger.info(f"Initialized {len(users)} admin users")


# Initialize users on module load
try:
    initialize_users()
except Exception as e:
    logger.warning(f"Could not initialize users: {e}")
