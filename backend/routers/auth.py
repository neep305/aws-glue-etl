"""
Authentication router for KLAM and AWS credentials
"""
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt

from backend.models.schemas import (
    KlamLoginRequest,
    KlamLoginResponse,
    SaveCredentialsRequest,
    SaveCredentialsResponse,
    VerifyResponse,
)
from backend.services.aws_service import save_aws_credentials, verify_aws_access
from utils.klam_client import fetch_credentials_async, KlamAuthError


router = APIRouter(prefix="/api/auth", tags=["Authentication"])
security = HTTPBearer()

# JWT Configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# In-memory credential storage (for demo - use Redis/DB in production)
credentials_store: Dict[str, Dict[str, str]] = {}


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """Verify JWT token and return user_id"""
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
            )
        
        return user_id
    
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )


@router.post("/login", response_model=KlamLoginResponse)
async def login(request: KlamLoginRequest):
    """
    Authenticate and get JWT token
    
    Supports three authentication methods:
    1. KLAM (separate): pastebin_id + auth_key
    2. KLAM (curl): curl_command (automatically parsed)
    3. Direct: credentials (AWS keys directly)
    """
    try:
        # Mode 1 & 2: KLAM Authentication
        if request.curl_command or request.pastebin_id:
            # Extract credentials from either format
            pastebin_id, auth_key = request.get_credentials_params()
            
            # Fetch credentials from KLAM
            credentials = await fetch_credentials_async(
                pastebin_id,
                auth_key,
                base_url=os.getenv("KLAM_BASE_URL", "https://klam.corp.adobe.com"),
            )
        
        # Mode 3: Direct Credentials
        elif request.credentials:
            # Convert DirectCredentials to dict format
            credentials = {
                "AWS_ACCESS_KEY_ID": request.credentials.aws_access_key_id,
                "AWS_SECRET_ACCESS_KEY": request.credentials.aws_secret_access_key,
            }
            if request.credentials.aws_session_token:
                credentials["AWS_SESSION_TOKEN"] = request.credentials.aws_session_token
        
        else:
            raise ValueError("No authentication method provided")
        
        # Generate user_id from credentials (use access key as identifier)
        user_id = credentials["AWS_ACCESS_KEY_ID"][:20]  # Use first 20 chars
        
        # Store credentials temporarily (indexed by user_id)
        credentials_store[user_id] = credentials
        
        # Create JWT token
        access_token = create_access_token(data={"sub": user_id})
        
        return KlamLoginResponse(access_token=access_token, token_type="bearer")
    
    except ValueError as e:
        # Catch validation errors from get_credentials_params()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except KlamAuthError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"KLAM authentication failed: {str(e)}",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error: {str(e)}",
        )


@router.post("/save-credentials", response_model=SaveCredentialsResponse)
async def save_credentials(
    request: SaveCredentialsRequest,
    user_id: str = Depends(verify_token)
):
    """
    Save AWS credentials to file (requires JWT token)
    """
    # Retrieve credentials from store
    credentials = credentials_store.get(user_id)
    
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Credentials not found. Please login first.",
        )
    
    # Save credentials
    result = await save_aws_credentials(credentials, profile=request.profile)
    
    return SaveCredentialsResponse(**result)


@router.get("/verify", response_model=VerifyResponse)
async def verify(
    region: Optional[str] = None,
    user_id: str = Depends(verify_token)
):
    """
    Verify AWS service access (requires JWT token)
    Uses KLAM-authenticated credentials from in-memory store
    """
    # Check if credentials are saved
    credentials = credentials_store.get(user_id)
    
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Credentials not found. Please login first.",
        )
    
    # Verify access
    result = await verify_aws_access(region=region)
    result["credential_source"] = "klam"
    
    return VerifyResponse(**result)


@router.get("/verify-current", response_model=VerifyResponse)
async def verify_current(region: Optional[str] = None):
    """
    Verify AWS service access using current credentials
    Does NOT require JWT token - uses environment variables, ~/.aws/credentials, or IAM role
    
    This endpoint allows the Web UI to check AWS status even when credentials
    were set via CLI (--env-only or --workspace modes) rather than KLAM login.
    """
    try:
        # Verify access using boto3's automatic credential discovery
        # Order: env vars → ~/.aws/credentials → IAM role
        result = await verify_aws_access(region=region)
        
        # Determine credential source
        import boto3
        import os
        
        credential_source = "unknown"
        if os.getenv("AWS_ACCESS_KEY_ID"):
            credential_source = "environment"
        else:
            try:
                session = boto3.Session()
                creds = session.get_credentials()
                if creds:
                    # Check if from IAM role or file
                    if hasattr(creds, 'method'):
                        if 'iam-role' in creds.method.lower():
                            credential_source = "iam"
                        else:
                            credential_source = "file"
                    else:
                        credential_source = "file"
            except Exception:
                credential_source = "unknown"
        
        result["credential_source"] = credential_source
        return VerifyResponse(**result)
    
    except Exception as e:
        # If no credentials found, return error response
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"No AWS credentials found. Please configure credentials via CLI or login. Error: {str(e)}",
        )


@router.get("/status")
async def check_status(user_id: str = Depends(verify_token)):
    """
    Check authentication status (requires JWT token)
    """
    has_credentials = user_id in credentials_store
    
    return {
        "authenticated": True,
        "user_id": user_id,
        "has_credentials": has_credentials,
    }


@router.delete("/logout")
async def logout(user_id: str = Depends(verify_token)):
    """
    Logout and clear stored credentials (requires JWT token)
    """
    if user_id in credentials_store:
        del credentials_store[user_id]
    
    return {"message": "Logged out successfully"}
