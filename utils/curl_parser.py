"""
Curl command parser for KLAM authentication
Extracts pastebin_id and auth_key from curl commands
"""
import re
from typing import Tuple, Optional
from urllib.parse import urlparse, parse_qs, unquote


class CurlParseError(Exception):
    """Exception raised when curl command parsing fails"""
    pass


def parse_curl_command(curl_command: str) -> Tuple[str, str]:
    """
    Parse curl command and extract KLAM pastebin_id and auth_key
    
    Args:
        curl_command: Full curl command string
        
    Returns:
        Tuple of (pastebin_id, auth_key)
        
    Raises:
        CurlParseError: If parsing fails or required parameters missing
        
    Examples:
        >>> parse_curl_command("curl -s 'https://klam.corp.adobe.com/pastebin/?id=ABC&k=DEF&f=json'")
        ('ABC', 'DEF')
    """
    # Remove line breaks and normalize whitespace
    normalized = re.sub(r'\\\s*\n\s*', ' ', curl_command)
    normalized = re.sub(r'\s+', ' ', normalized).strip()
    
    # Extract URL using regex (handle quotes, no quotes)
    url_patterns = [
        r"'(https?://[^']+)'",  # Single quotes
        r'"(https?://[^"]+)"',  # Double quotes
        r'(https?://[^\s]+)',   # No quotes
    ]
    
    url = None
    for pattern in url_patterns:
        match = re.search(pattern, normalized)
        if match:
            url = match.group(1)
            break
    
    if not url:
        raise CurlParseError("No valid URL found in curl command")
    
    # Validate domain
    parsed_url = urlparse(url)
    if 'klam.corp.adobe.com' not in parsed_url.netloc:
        raise CurlParseError(
            f"Invalid KLAM URL. Expected 'klam.corp.adobe.com', got '{parsed_url.netloc}'"
        )
    
    # Extract query parameters
    query_params = parse_qs(parsed_url.query)
    
    pastebin_id = query_params.get('id', [None])[0]
    auth_key = query_params.get('k', [None])[0]
    
    if not pastebin_id:
        raise CurlParseError("Missing 'id' parameter in URL")
    if not auth_key:
        raise CurlParseError("Missing 'k' parameter in URL")
    
    # Decode if URL-encoded
    pastebin_id = unquote(pastebin_id)
    auth_key = unquote(auth_key)
    
    return pastebin_id, auth_key


def extract_url_from_curl(curl_command: str) -> Optional[str]:
    """
    Extract just the URL from a curl command (utility function)
    
    Args:
        curl_command: Full curl command string
        
    Returns:
        Extracted URL or None if not found
    """
    normalized = re.sub(r'\\\s*\n\s*', ' ', curl_command)
    normalized = re.sub(r'\s+', ' ', normalized).strip()
    
    url_patterns = [
        r"'(https?://[^']+)'",
        r'"(https?://[^"]+)"',
        r'(https?://[^\s]+)',
    ]
    
    for pattern in url_patterns:
        match = re.search(pattern, normalized)
        if match:
            return match.group(1)
    
    return None
