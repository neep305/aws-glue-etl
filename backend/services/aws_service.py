"""
AWS service verification business logic
"""
import os
from typing import Dict, Any
from utils.credential_writer import write_credentials_file, set_environment_variables, CredentialWriterError
from utils.aws_verifier import verify_credentials, AWSVerificationResult


async def save_aws_credentials(credentials: Dict[str, str], profile: str = "default") -> Dict[str, Any]:
    """
    Save AWS credentials to file and environment variables
    
    Args:
        credentials: Dict with AWS credentials
        profile: AWS profile name
    
    Returns:
        Dict with success status and message
    """
    try:
        # Write to file
        creds_file = write_credentials_file(credentials, profile=profile)
        
        # Set environment variables
        set_environment_variables(credentials)
        
        return {
            "success": True,
            "message": f"Credentials saved to {creds_file}",
            "credentials_file": str(creds_file),
        }
    
    except CredentialWriterError as e:
        return {
            "success": False,
            "message": f"Failed to save credentials: {str(e)}",
            "credentials_file": None,
        }


async def verify_aws_access(region: str = None) -> Dict[str, Any]:
    """
    Verify AWS service access
    
    Args:
        region: AWS region (defaults to environment variable or ap-northeast-2)
    
    Returns:
        Dict with verification results
    """
    if region is None:
        region = os.getenv("AWS_REGION", "ap-northeast-2")
    
    result = verify_credentials(region=region)
    
    return {
        "identity": result.identity,
        "glue": {
            "accessible": result.glue_accessible,
            "count": result.glue_jobs_count if result.glue_accessible else None,
            "error": result.errors.get("glue"),
        },
        "s3": {
            "accessible": result.s3_accessible,
            "count": result.s3_buckets_count if result.s3_accessible else None,
            "error": result.errors.get("s3"),
        },
        "redshift": {
            "accessible": result.redshift_accessible,
            "count": result.redshift_clusters_count if result.redshift_accessible else None,
            "error": result.errors.get("redshift"),
        },
        "errors": result.errors,
    }
