#!/usr/bin/env python3
"""
Storage Cleanup Script for Gift Shop

This script removes orphaned images from storage that are no longer 
associated with any products in the database.
"""

import os
import sys
import logging
from dotenv import load_dotenv

# Add parent directory to path for proper imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

def main():
    """Main function to clean up storage"""
    try:
        # Import here after sys.path is updated
        from database.supabase_api import get_client, init_supabase
        from database.storage import cleanup_orphaned_images
        
        # Initialize Supabase
        init_supabase()
        
        # Run the cleanup process
        logger.info("Starting storage cleanup process...")
        deleted_count = cleanup_orphaned_images(auto_delete=True)
        
        if deleted_count > 0:
            logger.info(f"Successfully removed {deleted_count} orphaned images")
        else:
            logger.info("No orphaned images found to delete")
            
        return 0
            
    except Exception as e:
        logger.error(f"Error in cleanup process: {str(e)}")
        print(f"\n❌ Error: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())