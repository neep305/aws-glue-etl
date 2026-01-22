"""
AWS service layer
"""
from .aws_service import save_aws_credentials, verify_aws_access

__all__ = ["save_aws_credentials", "verify_aws_access"]
