"""
Pydantic models for API request/response schemas
"""
from typing import Optional, Dict, Any, Tuple, List
from pydantic import BaseModel, Field, field_validator, model_validator


class DirectCredentials(BaseModel):
    """Direct AWS credentials (Copy Credentials Mode)"""
    aws_access_key_id: str = Field(..., description="AWS Access Key ID")
    aws_secret_access_key: str = Field(..., description="AWS Secret Access Key")
    aws_session_token: Optional[str] = Field(None, description="AWS Session Token")


class KlamLoginRequest(BaseModel):
    """
    Request model for authentication
    Supports three modes:
    1. KLAM: pastebin_id + auth_key
    2. KLAM: curl_command (parsed automatically)
    3. Direct: credentials (AWS keys directly)
    """
    pastebin_id: Optional[str] = Field(None, description="KLAM Pastebin ID")
    auth_key: Optional[str] = Field(None, description="KLAM Authentication Key")
    curl_command: Optional[str] = Field(None, description="Full curl command from KLAM")
    credentials: Optional[DirectCredentials] = Field(None, description="Direct AWS credentials")
    
    @model_validator(mode='after')
    def validate_auth_method(self):
        """Ensure one and only one authentication method is provided"""
        has_separate = bool(self.pastebin_id and self.auth_key)
        has_curl = bool(self.curl_command)
        has_credentials = bool(self.credentials)
        
        methods_count = sum([has_separate, has_curl, has_credentials])
        
        if methods_count > 1:
            raise ValueError(
                "Provide only ONE of: (pastebin_id + auth_key) OR curl_command OR credentials"
            )
        
        if methods_count == 0:
            raise ValueError(
                "Must provide one of: (pastebin_id + auth_key) OR curl_command OR credentials"
            )
        
        return self
    
    def get_credentials_params(self) -> Tuple[str, str]:
        """
        Extract pastebin_id and auth_key from either format
        Only used for KLAM modes
        
        Returns:
            Tuple of (pastebin_id, auth_key)
        """
        if self.curl_command:
            from utils.curl_parser import parse_curl_command, CurlParseError
            try:
                return parse_curl_command(self.curl_command)
            except CurlParseError as e:
                raise ValueError(f"Invalid curl command: {str(e)}")
        else:
            return self.pastebin_id, self.auth_key


class KlamLoginResponse(BaseModel):
    """Response model for KLAM authentication"""
    access_token: str = Field(..., description="JWT access token")
    token_type: str = Field(default="bearer", description="Token type")


class SaveCredentialsRequest(BaseModel):
    """Request model for saving credentials"""
    profile: str = Field(default="default", description="AWS profile name")


class SaveCredentialsResponse(BaseModel):
    """Response model for saving credentials"""
    success: bool
    message: str
    credentials_file: Optional[str] = None


class AWSIdentity(BaseModel):
    """AWS identity information"""
    account: str
    user_id: str
    arn: str


class ServiceAccess(BaseModel):
    """Service access information"""
    accessible: bool
    count: Optional[int] = None
    error: Optional[str] = None


class VerifyResponse(BaseModel):
    """Response model for AWS service verification"""
    identity: Optional[AWSIdentity] = None
    glue: ServiceAccess
    s3: ServiceAccess
    redshift: ServiceAccess
    errors: Dict[str, str] = Field(default_factory=dict)
    credential_source: Optional[str] = Field(None, description="Source of credentials: klam, environment, file, or iam")


class ErrorResponse(BaseModel):
    """Standard error response"""
    detail: str


# ==================== Jobs Schemas ====================

class JobInfo(BaseModel):
    """Information about a Glue job"""
    job_name: str = Field(..., description="Job name")
    file_path: str = Field(..., description="Path to job file")
    description: Optional[str] = Field(None, description="Job description")


class ListJobsResponse(BaseModel):
    """Response model for listing jobs"""
    jobs: List[JobInfo] = Field(default_factory=list, description="List of available jobs")
    total: int = Field(..., description="Total number of jobs")


class RunJobRequest(BaseModel):
    """Request model for running a job"""
    job_name: str = Field(..., description="Name of the job to run")
    job_args: Dict[str, Any] = Field(default_factory=dict, description="Additional job arguments")


class RunJobResponse(BaseModel):
    """Response model for job execution"""
    success: bool = Field(..., description="Whether job completed successfully")
    job_name: str = Field(..., description="Name of the executed job")
    exit_code: int = Field(..., description="Process exit code")
    stdout: str = Field(..., description="Standard output")
    stderr: str = Field(..., description="Standard error")
    message: str = Field(..., description="Summary message")

