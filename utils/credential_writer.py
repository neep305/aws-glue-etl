"""
AWS Credentials Writer
Writes credentials to ~/.aws/credentials file and environment variables
"""
import os
from pathlib import Path
from typing import Dict, Optional


class CredentialWriterError(Exception):
    """Custom exception for credential writing errors"""
    pass


def write_credentials_file(
    credentials: Dict[str, str],
    profile: str = "default",
    aws_dir: Optional[Path] = None
) -> Path:
    """
    Write AWS credentials to ~/.aws/credentials file
    
    Args:
        credentials: Dict with AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_SESSION_TOKEN
        profile: AWS profile name (default: "default")
        aws_dir: Custom AWS directory path (default: ~/.aws)
    
    Returns:
        Path to the credentials file
    
    Raises:
        CredentialWriterError: If writing fails
    """
    if aws_dir is None:
        aws_dir = Path.home() / ".aws"
    
    try:
        # Create .aws directory if it doesn't exist
        aws_dir.mkdir(parents=True, exist_ok=True)
        
        credentials_file = aws_dir / "credentials"
        
        # Read existing credentials
        existing_content = ""
        if credentials_file.exists():
            existing_content = credentials_file.read_text()
        
        # Parse existing profiles
        profiles = {}
        current_profile = None
        for line in existing_content.split("\n"):
            line = line.strip()
            if line.startswith("[") and line.endswith("]"):
                current_profile = line[1:-1]
                profiles[current_profile] = []
            elif current_profile and line and not line.startswith("#"):
                profiles[current_profile].append(line)
        
        # Update or add the target profile
        profile_lines = [
            f"aws_access_key_id = {credentials['AWS_ACCESS_KEY_ID']}",
            f"aws_secret_access_key = {credentials['AWS_SECRET_ACCESS_KEY']}",
        ]
        
        if credentials.get("AWS_SESSION_TOKEN"):
            profile_lines.append(f"aws_session_token = {credentials['AWS_SESSION_TOKEN']}")
        
        profiles[profile] = profile_lines
        
        # Write back to file
        with open(credentials_file, "w") as f:
            for prof_name, prof_lines in profiles.items():
                f.write(f"[{prof_name}]\n")
                for line in prof_lines:
                    f.write(f"{line}\n")
                f.write("\n")
        
        # Set file permissions (readable only by owner)
        credentials_file.chmod(0o600)
        
        return credentials_file
        
    except Exception as e:
        raise CredentialWriterError(f"Failed to write credentials file: {str(e)}")


def set_environment_variables(credentials: Dict[str, str]) -> None:
    """
    Set AWS credentials as environment variables
    
    Args:
        credentials: Dict with AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_SESSION_TOKEN
    """
    os.environ["AWS_ACCESS_KEY_ID"] = credentials["AWS_ACCESS_KEY_ID"]
    os.environ["AWS_SECRET_ACCESS_KEY"] = credentials["AWS_SECRET_ACCESS_KEY"]
    
    if credentials.get("AWS_SESSION_TOKEN"):
        os.environ["AWS_SESSION_TOKEN"] = credentials["AWS_SESSION_TOKEN"]
        os.environ["AWS_SECURITY_TOKEN"] = credentials["AWS_SESSION_TOKEN"]


def clear_environment_variables() -> None:
    """Remove AWS credentials from environment variables"""
    for key in ["AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN", "AWS_SECURITY_TOKEN"]:
        os.environ.pop(key, None)
