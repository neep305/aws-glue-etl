"""
Adobe KLAM Authentication Client
Fetches AWS credentials from KLAM pastebin service
"""
import httpx
from typing import Dict, Optional


class KlamAuthError(Exception):
    """Custom exception for KLAM authentication errors"""
    pass


async def fetch_credentials_async(
    pastebin_id: str, 
    auth_key: str,
    base_url: str = "https://klam.corp.adobe.com"
) -> Dict[str, str]:
    """
    Fetch AWS credentials from KLAM service (async)
    
    Args:
        pastebin_id: KLAM pastebin ID
        auth_key: KLAM authentication key
        base_url: KLAM service base URL
    
    Returns:
        Dict with AWS credentials (uppercase keys)
    
    Raises:
        KlamAuthError: If authentication fails or response is invalid
    """
    url = f"{base_url}/pastebin/"
    params = {
        "id": pastebin_id,
        "k": auth_key,
        "f": "json"
    }
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            
            # Check if response is JSON
            try:
                data = response.json()
            except ValueError as json_err:
                # Response is not valid JSON - likely an error message
                error_text = response.text.strip()
                if "expired" in error_text.lower():
                    raise KlamAuthError(f"KLAM credentials expired: {error_text}")
                elif "invalid" in error_text.lower():
                    raise KlamAuthError(f"Invalid KLAM credentials: {error_text}")
                else:
                    raise KlamAuthError(f"Invalid KLAM response (not JSON): {error_text[:200]}")
            
            # Extract credentials (support uppercase keys from KLAM response)
            access_key = data.get("AWS_ACCESS_KEY_ID")
            secret_key = data.get("AWS_SECRET_ACCESS_KEY")
            session_token = data.get("AWS_SESSION_TOKEN") or data.get("AWS_SECURITY_TOKEN")
            
            if not access_key or not secret_key:
                raise KlamAuthError(
                    f"Invalid KLAM response: missing required credentials. "
                    f"Keys found: {list(data.keys())}"
                )
            
            return {
                "AWS_ACCESS_KEY_ID": access_key,
                "AWS_SECRET_ACCESS_KEY": secret_key,
                "AWS_SESSION_TOKEN": session_token,
                "klam_request_id": data.get("klam_request_id", ""),
            }
            
    except httpx.HTTPStatusError as e:
        raise KlamAuthError(f"KLAM API error: {e.response.status_code} - {e.response.text}")
    except httpx.RequestError as e:
        raise KlamAuthError(f"Network error connecting to KLAM: {str(e)}")
    except KlamAuthError:
        raise
    except Exception as e:
        raise KlamAuthError(f"Unexpected error: {str(e)}")


def fetch_credentials_sync(
    pastebin_id: str,
    auth_key: str,
    base_url: str = "https://klam.corp.adobe.com"
) -> Dict[str, str]:
    """
    Fetch AWS credentials from KLAM service (synchronous)
    
    Args:
        pastebin_id: KLAM pastebin ID
        auth_key: KLAM authentication key
        base_url: KLAM service base URL
    
    Returns:
        Dict with AWS credentials (uppercase keys)
    
    Raises:
        KlamAuthError: If authentication fails or response is invalid
    """
    url = f"{base_url}/pastebin/"
    params = {
        "id": pastebin_id,
        "k": auth_key,
        "f": "json"
    }
    
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            
            # Check if response is JSON
            try:
                data = response.json()
            except ValueError as json_err:
                # Response is not valid JSON - likely an error message
                error_text = response.text.strip()
                if "expired" in error_text.lower():
                    raise KlamAuthError(f"KLAM credentials expired: {error_text}")
                elif "invalid" in error_text.lower():
                    raise KlamAuthError(f"Invalid KLAM credentials: {error_text}")
                else:
                    raise KlamAuthError(f"Invalid KLAM response (not JSON): {error_text[:200]}")
            
            # Extract credentials (support uppercase keys from KLAM response)
            access_key = data.get("AWS_ACCESS_KEY_ID")
            secret_key = data.get("AWS_SECRET_ACCESS_KEY")
            session_token = data.get("AWS_SESSION_TOKEN") or data.get("AWS_SECURITY_TOKEN")
            
            if not access_key or not secret_key:
                raise KlamAuthError(
                    f"Invalid KLAM response: missing required credentials. "
                    f"Keys found: {list(data.keys())}"
                )
            
            return {
                "AWS_ACCESS_KEY_ID": access_key,
                "AWS_SECRET_ACCESS_KEY": secret_key,
                "AWS_SESSION_TOKEN": session_token,
                "klam_request_id": data.get("klam_request_id", ""),
            }
            
    except httpx.HTTPStatusError as e:
        raise KlamAuthError(f"KLAM API error: {e.response.status_code} - {e.response.text}")
    except httpx.RequestError as e:
        raise KlamAuthError(f"Network error connecting to KLAM: {str(e)}")
    except KlamAuthError:
        raise
    except Exception as e:
        raise KlamAuthError(f"Unexpected error: {str(e)}")
