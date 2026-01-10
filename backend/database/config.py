"""Configuration module for the gift shop application."""
import os
import logging
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Load environment variables from parent directory
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path)
    logger.info(f"Loaded environment variables from: {dotenv_path}")
else:
    logger.warning(f"Warning: .env file not found at {dotenv_path}. Relying on system environment variables.")
# Supabase configuration
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')
# Check both possible service key environment variables
SUPABASE_SERVICE_KEY = os.getenv('SUPABASE_SERVICE_KEY') or os.getenv('SUPABASE_SERVICE_ROLE_KEY')

if not all([SUPABASE_URL, SUPABASE_KEY]):
    logger.error("Missing required Supabase URL or API key")
if not SUPABASE_SERVICE_KEY:
    logger.error("Missing required Supabase service key (checked both SUPABASE_SERVICE_KEY and SUPABASE_SERVICE_ROLE_KEY)")
SUPABASE_SERVICE_KEY = os.getenv('SUPABASE_SERVICE_KEY')

# Other configuration variables can be added here
API_URL = os.getenv("API_URL", "http://localhost:8000")
API_PORT = int(os.getenv("API_PORT", 8000))
MANAGER_PORT = int(os.getenv("MANAGER_PORT", 5000))