"""
AWS Service Access Verifier
Validates AWS credentials and checks access to various AWS services
"""
import boto3
from typing import Dict, Any, Optional
from botocore.exceptions import ClientError, NoCredentialsError


class AWSVerificationResult:
    """Container for AWS service verification results"""
    
    def __init__(self):
        self.identity: Optional[Dict[str, str]] = None
        self.glue_accessible: bool = False
        self.glue_jobs_count: int = 0
        self.s3_accessible: bool = False
        self.s3_buckets_count: int = 0
        self.redshift_accessible: bool = False
        self.redshift_clusters_count: int = 0
        self.errors: Dict[str, str] = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation"""
        return {
            "identity": self.identity,
            "glue": {
                "accessible": self.glue_accessible,
                "jobs_count": self.glue_jobs_count,
            },
            "s3": {
                "accessible": self.s3_accessible,
                "buckets_count": self.s3_buckets_count,
            },
            "redshift": {
                "accessible": self.redshift_accessible,
                "clusters_count": self.redshift_clusters_count,
            },
            "errors": self.errors,
        }


def verify_credentials(region: str = "ap-northeast-2") -> AWSVerificationResult:
    """
    Verify AWS credentials and check access to multiple services
    
    Args:
        region: AWS region to use for verification
    
    Returns:
        AWSVerificationResult with all verification data
    """
    result = AWSVerificationResult()
    
    # 1. Verify credentials using STS
    try:
        sts = boto3.client("sts", region_name=region)
        identity = sts.get_caller_identity()
        result.identity = {
            "account": identity["Account"],
            "user_id": identity["UserId"],
            "arn": identity["Arn"],
        }
    except NoCredentialsError:
        result.errors["credentials"] = "No AWS credentials found"
        return result
    except ClientError as e:
        result.errors["sts"] = f"STS error: {e.response['Error']['Message']}"
        return result
    except Exception as e:
        result.errors["sts"] = f"Unexpected error: {str(e)}"
        return result
    
    # 2. Check Glue access
    try:
        glue = boto3.client("glue", region_name=region)
        response = glue.list_jobs(MaxResults=100)
        result.glue_accessible = True
        result.glue_jobs_count = len(response.get("JobNames", []))
    except ClientError as e:
        error_code = e.response["Error"]["Code"]
        if error_code == "AccessDeniedException":
            result.errors["glue"] = "Access denied - check IAM permissions"
        else:
            result.errors["glue"] = f"Error: {e.response['Error']['Message']}"
    except Exception as e:
        result.errors["glue"] = f"Unexpected error: {str(e)}"
    
    # 3. Check S3 access
    try:
        s3 = boto3.client("s3", region_name=region)
        response = s3.list_buckets()
        result.s3_accessible = True
        result.s3_buckets_count = len(response.get("Buckets", []))
    except ClientError as e:
        error_code = e.response["Error"]["Code"]
        if error_code == "AccessDenied":
            result.errors["s3"] = "Access denied - check IAM permissions"
        else:
            result.errors["s3"] = f"Error: {e.response['Error']['Message']}"
    except Exception as e:
        result.errors["s3"] = f"Unexpected error: {str(e)}"
    
    # 4. Check Redshift access
    try:
        redshift = boto3.client("redshift", region_name=region)
        response = redshift.describe_clusters(MaxRecords=100)
        result.redshift_accessible = True
        result.redshift_clusters_count = len(response.get("Clusters", []))
    except ClientError as e:
        error_code = e.response["Error"]["Code"]
        if error_code == "AccessDenied" or error_code == "UnauthorizedOperation":
            result.errors["redshift"] = "Access denied - check IAM permissions"
        else:
            result.errors["redshift"] = f"Error: {e.response['Error']['Message']}"
    except Exception as e:
        result.errors["redshift"] = f"Unexpected error: {str(e)}"
    
    return result


def verify_specific_service(service_name: str, region: str = "ap-northeast-2") -> Dict[str, Any]:
    """
    Verify access to a specific AWS service
    
    Args:
        service_name: Name of the service (glue, s3, redshift)
        region: AWS region
    
    Returns:
        Dict with verification results
    """
    try:
        if service_name == "glue":
            glue = boto3.client("glue", region_name=region)
            response = glue.list_jobs(MaxResults=100)
            return {
                "accessible": True,
                "jobs_count": len(response.get("JobNames", [])),
                "error": None,
            }
        elif service_name == "s3":
            s3 = boto3.client("s3", region_name=region)
            response = s3.list_buckets()
            return {
                "accessible": True,
                "buckets_count": len(response.get("Buckets", [])),
                "error": None,
            }
        elif service_name == "redshift":
            redshift = boto3.client("redshift", region_name=region)
            response = redshift.describe_clusters(MaxRecords=100)
            return {
                "accessible": True,
                "clusters_count": len(response.get("Clusters", [])),
                "error": None,
            }
        else:
            return {
                "accessible": False,
                "error": f"Unknown service: {service_name}",
            }
    except ClientError as e:
        return {
            "accessible": False,
            "error": f"{e.response['Error']['Code']}: {e.response['Error']['Message']}",
        }
    except Exception as e:
        return {
            "accessible": False,
            "error": f"Unexpected error: {str(e)}",
        }
