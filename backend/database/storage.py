import os
import re
import time
import logging
import httpx
from typing import Optional, Dict, Any
from urllib.parse import urlparse
import requests  # for downloading images from URLs
from io import BytesIO
from PIL import Image
from .supabase_api import get_client

logger = logging.getLogger(__name__)

# Constants
CATEGORY_IMAGE_BUCKET = "category-images"
BUCKET_NAME = "product-images"  # Default bucket for product images
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 2
JPEG_QUALITY = 85  # Adjust JPEG quality (0-100)

def sanitize_filename(filename: str) -> str:
    """Sanitize filename to be safe for Supabase storage keys."""
    # Convert to lowercase and replace non-ASCII-alphanumeric/_/- with _
    sanitized = re.sub(r'[^a-z0-9_\-\.]+', '_', filename.lower())
    # Clean up multiple consecutive underscores
    sanitized = re.sub(r'_+', '_', sanitized)
    # Clean up leading/trailing underscores but preserve extension
    base, ext = os.path.splitext(sanitized)
    return f"{base.strip('_')}{ext}"

def upload_category_image(file_storage, tag_name):
    """Uploads an image for a specific gift tag to the category-images bucket with retries."""
    if not file_storage:
        logger.error("No file_storage object provided for category image upload.")
        return None

    try:
        # --- Prepare filename and content type ---
        # Sanitize tag name for filename
        sanitized_tag = re.sub(r'[^a-z0-9_\-]+', '_', tag_name.lower())
        sanitized_tag = re.sub(r'_+', '_', sanitized_tag).strip('_')
        if not sanitized_tag:
            sanitized_tag = "invalid_tag_name"
            logger.warning(f"Tag name '{tag_name}' sanitized to fallback value")

        # Get file extension
        filename, file_extension = os.path.splitext(file_storage.filename)
        if not file_extension:
            content_type_from_obj = getattr(file_storage, 'content_type', '') or ''
            if 'jpeg' in content_type_from_obj or 'jpg' in content_type_from_obj:
                file_extension = '.jpg'
            elif 'png' in content_type_from_obj:
                file_extension = '.png'
            elif 'webp' in content_type_from_obj:
                file_extension = '.webp'
            elif 'gif' in content_type_from_obj:
                file_extension = '.gif'
            else:
                file_extension = '.jpg'  # Default
            logger.info(f"Determined file extension '{file_extension}' from content type '{content_type_from_obj}'")

        # Create unique filename
        timestamp = int(time.time())
        unique_filename = f"tag_{sanitized_tag}_{timestamp}{file_extension}"
        content_type = getattr(file_storage, 'content_type', None) or 'application/octet-stream'

        # Read file content once before retries
        file_content = file_storage.stream.read()
        file_size = len(file_content)
        logger.info(f"Prepared category image upload: filename='{unique_filename}', size={file_size} bytes")

        # --- Ensure bucket exists ---
        supabase = get_client(admin=True)
        try:
            buckets = supabase.storage.list_buckets()
            if not any(b.name == CATEGORY_IMAGE_BUCKET for b in buckets):
                logger.info(f"Creating category image bucket: {CATEGORY_IMAGE_BUCKET}")
                supabase.storage.create_bucket(CATEGORY_IMAGE_BUCKET, {'public': True})
        except Exception as bucket_err:
            logger.error(f"Error checking/creating bucket '{CATEGORY_IMAGE_BUCKET}': {bucket_err}")
            return None

        # --- Upload with Retries ---
        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                logger.info(f"Attempt {attempt + 1}/{MAX_RETRIES}: Uploading '{unique_filename}'")
                
                storage_client = supabase.storage.from_(CATEGORY_IMAGE_BUCKET)
                storage_client.upload(
                    path=unique_filename,
                    file=file_content,
                    file_options={
                        "contentType": content_type,
                        "cacheControl": "3600",
                        "upsert": "true"
                    }
                )

                # Get public URL after successful upload
                public_url = storage_client.get_public_url(unique_filename)
                logger.info(f"Successfully uploaded category image on attempt {attempt + 1}")

                return {
                    "filename": unique_filename,
                    "public_url": public_url,
                    "content_type": content_type,
                    "size": file_size
                }

            except httpx.WriteError as e:
                last_error = e
                logger.warning(f"Attempt {attempt + 1} failed with WriteError: {e}")
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_DELAY_SECONDS)
            except Exception as e:
                last_error = e
                logger.error(f"Attempt {attempt + 1} failed with unexpected error: {e}")
                break  # Don't retry on unexpected errors

        logger.error(f"All attempts failed to upload category image. Last error: {last_error}")
        return None

    except Exception as e:
        logger.exception(f"Error during category image upload preparation: {e}")
        return None

def upload_image_from_url(url: str, bucket_name: str = BUCKET_NAME, product_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
    """
    Download an image from a URL, convert it to JPEG,
    and upload it to Supabase storage with retries.
    """
    logger.info(f"Starting image processing from URL: {url}")

    try:
        # 1. Download image
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            original_image_content = response.content
            original_content_type = response.headers.get('content-type', 'application/octet-stream')
            logger.info(f"Downloaded original image. Size: {len(original_image_content)} bytes, Type: {original_content_type}")
        except requests.RequestException as e:
            logger.error(f"Failed to download image from URL: {e}")
            return None

        # 2. Convert image to JPEG using Pillow
        try:
            img = Image.open(BytesIO(original_image_content))

            # Handle transparency for PNG/GIF before converting to JPEG
            if img.mode in ('RGBA', 'LA', 'P'):
                # Create a white background image
                bg = Image.new("RGB", img.size, (255, 255, 255))
                # Paste the image onto the background using the alpha channel as a mask
                bg.paste(img, (0, 0), img.getchannel('A') if 'A' in img.mode else img)
                img = bg
                logger.info(f"Converted image from {img.mode} to RGB to handle transparency.")
            elif img.mode != 'RGB':
                img = img.convert('RGB')
                logger.info(f"Converted image from {img.mode} to RGB.")

            output_buffer = BytesIO()
            img.save(output_buffer, format='JPEG', quality=JPEG_QUALITY)
            jpeg_image_content = output_buffer.getvalue()
            file_size = len(jpeg_image_content)
            content_type = 'image/jpeg'  # Force content type
            logger.info(f"Converted image to JPEG. New Size: {file_size} bytes")

        except Exception as conversion_err:
            logger.error(f"Failed to convert image to JPEG: {conversion_err}")
            return None

        # 3. Prepare filename (forcing .jpg extension)
        parsed_url = urlparse(url)
        base_filename = os.path.basename(parsed_url.path) or f"image_{int(time.time())}"
        sanitized_base = sanitize_filename(os.path.splitext(base_filename)[0])  # Sanitize base name only

        if product_id:
            sanitized_base = f"product_{product_id}_{sanitized_base}"

        timestamp = int(time.time())
        # Force .jpg extension
        unique_filename = f"{sanitized_base}_{timestamp}.jpg"
        logger.info(f"Generated unique filename: {unique_filename}")

        # Ensure bucket exists
        supabase = get_client(admin=True)
        try:
            buckets = supabase.storage.list_buckets()
            if not any(b.name == bucket_name for b in buckets):
                logger.info(f"Creating bucket: {bucket_name}")
                supabase.storage.create_bucket(bucket_name, {'public': True})
        except Exception as bucket_err:
            logger.error(f"Error checking/creating bucket '{bucket_name}': {bucket_err}")
            return None

        # Upload with retries
        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                logger.info(f"Attempt {attempt + 1}/{MAX_RETRIES}: Uploading '{unique_filename}'")
                
                storage_client = supabase.storage.from_(bucket_name)
                storage_client.upload(
                    path=unique_filename,
                    file=jpeg_image_content,  # Use converted content
                    file_options={
                        "contentType": content_type,  # Force JPEG type
                        "cacheControl": "3600",
                        "upsert": "true"
                    }
                )

                # Get public URL after successful upload
                public_url = storage_client.get_public_url(unique_filename)
                logger.info(f"Successfully uploaded image from URL on attempt {attempt + 1}")

                return {
                    "filename": unique_filename,
                    "public_url": public_url,
                    "content_type": content_type,
                    "size": file_size
                }

            except httpx.WriteError as e:
                last_error = e
                logger.warning(f"Attempt {attempt + 1} failed with WriteError: {e}")
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_DELAY_SECONDS)
            except Exception as e:
                last_error = e
                logger.error(f"Attempt {attempt + 1} failed with unexpected error: {e}")
                break

        logger.error(f"All attempts failed to upload image from URL. Last error: {last_error}")
        return None

    except Exception as e:
        logger.exception(f"Error during URL image upload preparation: {e}")
        return None

def delete_image(image_path: str, bucket_name: str = BUCKET_NAME) -> bool:
    """Delete an image from Supabase storage."""
    if not image_path:
        logger.warning("No image path provided for deletion")
        return False

    try:
        # Extract file path from URL or use as-is
        if 'supabase.co/storage/v1/object/public/' in image_path:
            parsed_url = urlparse(image_path)
            path_parts = parsed_url.path.split('/')
            try:
                if 'public' in path_parts:
                    bucket_index = path_parts.index(bucket_name, path_parts.index('public'))
                else:
                    bucket_index = path_parts.index(bucket_name)
                file_path = '/'.join(path_parts[bucket_index + 1:])
            except ValueError:
                logger.error(f"Could not find bucket '{bucket_name}' in path: {image_path}")
                return False
        else:
            # Assume image_path is just the file key
            file_path = image_path

        if not file_path:
            logger.error(f"Could not extract file path from: {image_path}")
            return False

        # Delete with retry
        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                logger.info(f"Attempt {attempt + 1}/{MAX_RETRIES}: Deleting '{file_path}'")
                
                supabase = get_client(admin=True)
                storage_client = supabase.storage.from_(bucket_name)
                storage_client.remove([file_path])
                
                logger.info(f"Successfully deleted image on attempt {attempt + 1}")
                return True

            except httpx.WriteError as e:
                last_error = e
                logger.warning(f"Attempt {attempt + 1} failed with WriteError: {e}")
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_DELAY_SECONDS)
            except Exception as e:
                last_error = e
                logger.error(f"Attempt {attempt + 1} failed with unexpected error: {e}")
                break

        logger.error(f"All attempts failed to delete image. Last error: {last_error}")
        return False

    except Exception as e:
        logger.exception(f"Error preparing image deletion: {e}")
        return False