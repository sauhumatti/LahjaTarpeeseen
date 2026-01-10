import logging
import json
from typing import List, Dict, Tuple, Optional, Any
from postgrest import APIError
from supabase import create_client, Client
from datetime import datetime
from .config import SUPABASE_URL, SUPABASE_KEY, SUPABASE_SERVICE_KEY

logger = logging.getLogger(__name__)

# Verify Supabase configuration
if not all([SUPABASE_URL, SUPABASE_KEY, SUPABASE_SERVICE_KEY]):
    error_msg = "Missing required Supabase environment variables. Please check your .env file."
    logger.error(error_msg)
    raise ValueError(error_msg)

def get_client(admin: bool = False) -> Client:
    """Get Supabase client with appropriate key."""
    key = SUPABASE_SERVICE_KEY if admin else SUPABASE_KEY
    return create_client(SUPABASE_URL, key)

def get_managed_gift_tags() -> List[Dict[str, Any]]:
    """Fetch all managed gift tags with details from the database."""
    try:
        client = get_client()  # Use regular client for reads
        # Select all necessary columns
        response = client.table('managed_gift_tags').select(
            'id, tag_name, image_path, active_tag'
        ).order('tag_name', desc=False).execute()

        if response.data:
            # Return the list of dictionaries directly
            return response.data
        return []
    except Exception as e:
        logger.error(f"Error fetching managed gift tags: {e}")
        return []

def update_managed_tag_details(tag_name: str, image_path: Optional[str] = None, 
                             active_tag: Optional[bool] = None) -> Tuple[bool, str]:
    """Updates image_path or active_tag for a given managed tag."""
    if image_path is None and active_tag is None:
        logger.warning(f"Update called for tag '{tag_name}' with no changes.")
        return False, "No update data provided."

    update_data = {}
    if image_path is not None:  # Allow setting path to empty string or NULL
        update_data['image_path'] = image_path if image_path else None
    if active_tag is not None:
        # Ensure it's a boolean
        if isinstance(active_tag, str):
            active_tag = active_tag.lower() == 'true'
        elif not isinstance(active_tag, bool):
            logger.error(f"Invalid type for active_tag: {type(active_tag)}")
            return False, "active_tag must be a boolean."
        update_data['active_tag'] = active_tag

    try:
        client = get_client(admin=True)  # Use admin for writes
        response = client.table('managed_gift_tags').update(
            update_data
        ).eq('tag_name', tag_name).execute()

        # Check if the update was successful (usually returns the updated data)
        if response.data:
            logger.info(f"Successfully updated details for tag '{tag_name}'.")
            return True, "Tag details updated."
        else:
            # Check if tag exists to differentiate
            exists_check = client.table('managed_gift_tags').select('id').eq('tag_name', tag_name).maybe_single().execute()
            if not exists_check.data:
                logger.error(f"Failed to update tag '{tag_name}': Tag not found.")
                return False, "Tag not found."
            else:
                logger.warning(f"Update for tag '{tag_name}' executed but returned no data (possibly no change or other issue).")
                # Consider this success if no error, but log warning
                return True, "Tag update executed (check logs if no change expected)."

    except Exception as e:
        logger.exception(f"Error updating details for tag '{tag_name}':")
        return False, f"Server error updating tag: {str(e)}"

def add_managed_gift_tag(tag_name: str) -> Tuple[bool, str, Optional[int]]:
    """Add a new managed gift tag."""
    try:
        client = get_client(admin=True)
        response = client.table('managed_gift_tags').insert({
            'tag_name': tag_name,
            'active_tag': True  # Default to active
        }).execute()

        if response.data:
            tag_id = response.data[0].get('id')
            return True, f"Successfully added tag: {tag_name}", tag_id
        return False, "Failed to add tag", None

    except APIError as e:
        if e.code == '23505':  # Postgres unique violation
            return False, f"Tag '{tag_name}' already exists", None
        logger.exception(f"API error adding tag '{tag_name}':")
        return False, str(e), None
    except Exception as e:
        logger.exception(f"Error adding tag '{tag_name}':")
        return False, str(e), None

def delete_managed_gift_tag(tag_name: str) -> Tuple[bool, str]:
    """Delete a managed gift tag."""
    try:
        client = get_client(admin=True)
        response = client.table('managed_gift_tags').delete().eq('tag_name', tag_name).execute()

        if response.data:
            return True, f"Successfully deleted tag: {tag_name}"
        return False, f"Tag '{tag_name}' not found"

    except Exception as e:
        logger.exception(f"Error deleting tag '{tag_name}':")
        return False, str(e)