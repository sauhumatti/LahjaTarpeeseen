#!/usr/bin/env python3
"""
Test script for uploading images to Supabase storage.
Prompts for an image URL and attempts to upload it.
"""

import sys
import os
import logging
from dotenv import load_dotenv
import requests
from io import BytesIO

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add parent directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

# Load environment variables
load_dotenv()

# Import database modules
try:
    from database.supabase_api import get_client
    from database.storage import upload_image_from_url
except ImportError as e:
    logger.error(f"Import error: {e}")
    sys.exit(1)

def test_image():
    """Interactive test for image upload functionality"""
    print("\n===== Image Upload Test Tool =====\n")
    
    
    # Ask for image URL
    print("\nEnter an image URL to upload (or 'q' to quit):")
    url = input("> ")
    
    if url.lower() == 'q':
        print("Exiting...")
        return
    
    # Validate URL
    if not url.startswith(('http://', 'https://')):
        logger.error("Invalid URL. Please enter a valid HTTP or HTTPS URL.")
        return
    
    # Check if image is accessible
    try:
        logger.info(f"Checking if image URL is accessible: {url}")
        response = requests.head(url, timeout=10)
        if response.status_code != 200:
            logger.warning(f"Warning: URL returned status code {response.status_code}")
            print(f"Warning: URL may not be accessible (status code: {response.status_code})")
            proceed = input("Continue anyway? (y/n): ")
            if proceed.lower() != 'y':
                return
    except Exception as e:
        logger.warning(f"Could not check URL accessibility: {e}")
        print(f"Warning: Could not verify if URL is accessible: {e}")
        proceed = input("Continue anyway? (y/n): ")
        if proceed.lower() != 'y':
            return
    
    # Try to download and show image info
    try:
        logger.info("Downloading image to check validity...")
        img_response = requests.get(url, stream=True, timeout=10)
        img_response.raise_for_status()
        content_type = img_response.headers.get('Content-Type', '')
        content_length = img_response.headers.get('Content-Length', 'unknown')
        
        if 'image' not in content_type.lower():
            logger.warning(f"Warning: URL does not appear to be an image (Content-Type: {content_type})")
            print(f"Warning: URL does not appear to be an image (Content-Type: {content_type})")
            proceed = input("Continue anyway? (y/n): ")
            if proceed.lower() != 'y':
                return
        
        logger.info(f"Image info - Type: {content_type}, Size: {content_length} bytes")
        print(f"Image info - Type: {content_type}, Size: {content_length} bytes")
    except Exception as e:
        logger.warning(f"Could not download image: {e}")
        print(f"Warning: Could not download image: {e}")
        proceed = input("Continue anyway? (y/n): ")
        if proceed.lower() != 'y':
            return
    
    # Upload the image
    print("\nUploading image...")
    result = upload_image_from_url(url)
    
    if result:
        print("\n✅ Success! Image uploaded successfully.")
        print(f"Public URL: {result}")
        logger.info(f"Image upload successful: {result}")
        
        # Verify the uploaded image is accessible
        try:
            # Extract the public URL from the result dictionary
            public_url = result['public_url'] if isinstance(result, dict) and 'public_url' in result else result
            
            verify_response = requests.head(public_url, timeout=10)
            if verify_response.status_code == 200:
                print("✓ Verified: Uploaded image is accessible")
                logger.info("Uploaded image verified as accessible")
            else:
                print(f"⚠️ Warning: Uploaded image returned status code {verify_response.status_code}")
                logger.warning(f"Uploaded image verification failed: {verify_response.status_code}")
        except Exception as e:
            print(f"⚠️ Warning: Could not verify uploaded image: {e}")
            logger.warning(f"Could not verify uploaded image: {e}")

if __name__ == "__main__":
    try:
        test_image()
    except KeyboardInterrupt:
        print("\nProcess interrupted by user. Exiting...")
    except Exception as e:
        logger.exception(f"Unhandled error: {e}")
        print(f"\nAn error occurred: {e}")
    finally:
        print("\nTest completed.")