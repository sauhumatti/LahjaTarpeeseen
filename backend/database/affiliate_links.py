"""
Affiliate Links Management for Gift Shop

This module manages affiliate links for the Gift Shop application.
It converts regular product URLs to affiliate URLs for various partner programs,
including Adtraction.
"""

import os
import re
import urllib.parse

# Adtraction partner ID - should be set in environment variables for security
ADTRACTION_ID = os.getenv("ADTRACTION_ID", "")

# Mapping of domains to their Adtraction program IDs
# These values are examples and should be replaced with actual program IDs
ADTRACTION_PROGRAMS = {
    # Format: "domain.com": "program_id"
    "vepsalainen.com": "123456",
    "finnishdesignshop.fi": "789012",
    "stockmann.com": "345678",
    "ikea.com": "901234",
    "scandinaviandesigncenter.com": "567890",
    # Add more stores as needed
}

# Other affiliate programs can be added here
OTHER_AFFILIATE_PROGRAMS = {
    # Format: "domain.com": {"type": "program_type", "id": "program_id"}
    # e.g., "amazon.com": {"type": "amazon", "id": "your-amazon-id"}
}

def get_affiliate_link(domain, original_url):
    """
    Convert a regular product URL to an affiliate URL
    
    Args:
        domain (str): The domain name without www (e.g., "vepsalainen.com")
        original_url (str): The original product URL
        
    Returns:
        str: Affiliate URL if available, otherwise the original URL
    """
    if not domain:
        return original_url
    
    # Check if we have an Adtraction program for this domain
    if domain in ADTRACTION_PROGRAMS and ADTRACTION_ID:
        program_id = ADTRACTION_PROGRAMS[domain]
        return create_adtraction_url(program_id, original_url)
    
    # Check other affiliate programs
    if domain in OTHER_AFFILIATE_PROGRAMS:
        program = OTHER_AFFILIATE_PROGRAMS[domain]
        if program["type"] == "amazon":
            return create_amazon_url(program["id"], original_url)
        # Add more program types as needed
    
    # If no matching program, return the original URL
    return original_url

def create_adtraction_url(program_id, original_url):
    """
    Create an Adtraction affiliate URL
    
    Args:
        program_id (str): The Adtraction program ID for the store
        original_url (str): The original product URL
        
    Returns:
        str: Adtraction affiliate URL
    """
    # Format the Adtraction tracking URL
    # Example format - replace with actual Adtraction link structure
    encoded_url = urllib.parse.quote(original_url)
    adtraction_url = f"https://track.adtraction.com/t/t?a={ADTRACTION_ID}&p={program_id}&url={encoded_url}"
    return adtraction_url

def create_amazon_url(affiliate_id, original_url):
    """
    Create an Amazon affiliate URL
    
    Args:
        affiliate_id (str): Amazon Associate ID
        original_url (str): The original Amazon product URL
        
    Returns:
        str: Amazon affiliate URL
    """
    # Extract the ASIN if possible
    asin_match = re.search(r'/dp/([A-Z0-9]{10})', original_url)
    if asin_match:
        asin = asin_match.group(1)
        return f"https://www.amazon.com/dp/{asin}?tag={affiliate_id}"
    
    # If we can't extract the ASIN, just append the tag
    if "?" in original_url:
        return f"{original_url}&tag={affiliate_id}"
    else:
        return f"{original_url}?tag={affiliate_id}"

# Example of how to use
if __name__ == "__main__":
    # Test with a few URLs
    test_urls = [
        "https://www.vepsalainen.com/fi/tuote/gazzda-muna-tuoli",
        "https://www.finnishdesignshop.fi/huonekalut-tuolit-artek-tuoli-69-musta-p-29054.html",
        "https://www.amazon.com/dp/B08N5KWB9H"
    ]
    
    for url in test_urls:
        domain = urllib.parse.urlparse(url).netloc.replace('www.', '')
        affiliate_url = get_affiliate_link(domain, url)
        print(f"Original: {url}")
        print(f"Affiliate: {affiliate_url}")
        print()