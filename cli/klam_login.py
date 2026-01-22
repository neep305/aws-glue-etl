"""
KLAM Login CLI Tool
Interactive command-line interface for KLAM authentication and AWS credential verification

Usage:
    python -m cli.klam_login --id YOUR_ID --key YOUR_KEY
    python -m cli.klam_login --id YOUR_ID --key YOUR_KEY --verify
    python -m cli.klam_login  # Interactive mode
"""
import sys
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

from utils.klam_client import fetch_credentials_sync, KlamAuthError
from utils.credential_writer import (
    write_credentials_file,
    set_environment_variables,
    CredentialWriterError,
)
from utils.aws_verifier import verify_credentials


console = Console()


@click.command()
@click.option(
    "--id",
    "pastebin_id",
    help="KLAM Pastebin ID",
    default=None,
)
@click.option(
    "--key",
    "auth_key",
    help="KLAM Authentication Key",
    default=None,
)
@click.option(
    "--curl",
    "curl_command",
    help="Full curl command from KLAM (alternative to --id/--key)",
    default=None,
)
@click.option(
    "--verify/--no-verify",
    default=True,
    help="Verify AWS service access after authentication (default: True)",
)
@click.option(
    "--profile",
    default="default",
    help="AWS profile name to save credentials (default: default)",
)
@click.option(
    "--region",
    default="ap-northeast-2",
    help="AWS region for verification (default: ap-northeast-2)",
)
@click.option(
    "--env-only",
    is_flag=True,
    default=False,
    help="Only set environment variables, don't write to file (useful in containers)",
)
@click.option(
    "--workspace",
    is_flag=True,
    default=False,
    help="Save credentials to /workspace/.aws instead of ~/.aws (persists across container restarts)",
)
def login(pastebin_id: str, auth_key: str, curl_command: str, verify: bool, profile: str, region: str, env_only: bool, workspace: bool):
    """
    Authenticate with Adobe KLAM and save AWS credentials
    
    Two authentication methods:
    1. Separate parameters: --id and --key
    2. Curl command: --curl
    """
    console.print("\n[bold cyan]🔐 Adobe KLAM Authentication[/bold cyan]\n")
    
    # Determine authentication method
    if curl_command:
        # Parse curl command
        from utils.curl_parser import parse_curl_command, CurlParseError
        try:
            pastebin_id, auth_key = parse_curl_command(curl_command)
            console.print("[dim]✓ Parsed credentials from curl command[/dim]\n")
        except CurlParseError as e:
            console.print(f"[red]✗[/red] Failed to parse curl command: {str(e)}")
            sys.exit(1)
    
    elif not pastebin_id or not auth_key:
        # Interactive mode - ask user for preference
        console.print("[bold]Choose authentication method:[/bold]")
        console.print("  1. Manual entry (Pastebin ID + Auth Key)")
        console.print("  2. Paste curl command\n")
        
        choice = click.prompt("Select option", type=click.Choice(['1', '2']), default='1')
        
        if choice == '2':
            curl_command = click.prompt("\nPaste your curl command", type=str)
            from utils.curl_parser import parse_curl_command, CurlParseError
            try:
                pastebin_id, auth_key = parse_curl_command(curl_command)
                console.print("[dim]✓ Parsed credentials from curl command[/dim]\n")
            except CurlParseError as e:
                console.print(f"[red]✗[/red] Failed to parse curl command: {str(e)}")
                sys.exit(1)
        else:
            # Manual entry
            pastebin_id = click.prompt("\nKLAM Pastebin ID", type=str)
            auth_key = click.prompt("KLAM Auth Key", type=str, hide_input=True)
    
    # Step 1: Fetch credentials from KLAM
    try:
        with console.status("[bold yellow]Fetching credentials from KLAM...", spinner="dots"):
            credentials = fetch_credentials_sync(pastebin_id, auth_key)
        
        console.print("[green]✓[/green] Successfully retrieved credentials from KLAM")
        
        if credentials.get("klam_request_id"):
            console.print(f"  Request ID: {credentials['klam_request_id']}")
    
    except KlamAuthError as e:
        console.print(f"[red]✗[/red] KLAM authentication failed: {str(e)}")
        sys.exit(1)
    
    # Step 2: Write credentials to file (unless --env-only)
    if not env_only:
        try:
            # Determine target directory
            if workspace:
                from pathlib import Path
                aws_dir = Path("/workspace/.aws")
                creds_file = write_credentials_file(credentials, profile=profile, aws_dir=aws_dir)
                console.print(f"[green]✓[/green] Credentials saved to: {creds_file}")
                console.print(f"  Profile: [bold]{profile}[/bold] (workspace)")
            else:
                # Try default location first, fallback to workspace if read-only
                try:
                    creds_file = write_credentials_file(credentials, profile=profile)
                    console.print(f"[green]✓[/green] Credentials saved to: {creds_file}")
                    console.print(f"  Profile: [bold]{profile}[/bold]")
                except CredentialWriterError as e:
                    if "Read-only file system" in str(e):
                        # Fallback to workspace
                        from pathlib import Path
                        aws_dir = Path("/workspace/.aws")
                        creds_file = write_credentials_file(credentials, profile=profile, aws_dir=aws_dir)
                        console.print(f"[yellow]⚠[/yellow] ~/.aws is read-only, saved to: {creds_file}")
                        console.print(f"  Profile: [bold]{profile}[/bold] (workspace)")
                    else:
                        raise
        
        except CredentialWriterError as e:
            console.print(f"[red]✗[/red] Failed to write credentials: {str(e)}")
            sys.exit(1)
    else:
        console.print("[dim]⊘[/dim] Skipping file write (--env-only mode)")
    
    # Step 3: Set environment variables
    set_environment_variables(credentials)
    console.print("[green]✓[/green] Environment variables updated")
    
    # Step 4: Verify AWS access (if enabled)
    if verify:
        console.print(f"\n[bold cyan]🔍 Verifying AWS Service Access (Region: {region})[/bold cyan]\n")
        
        try:
            with console.status("[bold yellow]Checking AWS services...", spinner="dots"):
                result = verify_credentials(region=region)
            
            # Display identity information
            if result.identity:
                identity_table = Table(show_header=False, box=None, padding=(0, 2))
                identity_table.add_column("Key", style="cyan")
                identity_table.add_column("Value", style="white")
                
                identity_table.add_row("Account ID", result.identity["account"])
                identity_table.add_row("User ARN", result.identity["arn"])
                identity_table.add_row("User ID", result.identity["user_id"])
                
                console.print(Panel(identity_table, title="[bold]AWS Identity[/bold]", border_style="green"))
            
            # Display service access table
            service_table = Table(title="AWS Service Access", show_header=True, header_style="bold magenta")
            service_table.add_column("Service", style="cyan", width=15)
            service_table.add_column("Status", width=15)
            service_table.add_column("Details", width=40)
            
            # Glue
            if result.glue_accessible:
                service_table.add_row(
                    "AWS Glue",
                    "[green]✓ Accessible[/green]",
                    f"{result.glue_jobs_count} jobs found"
                )
            else:
                error_msg = result.errors.get("glue", "Unknown error")
                service_table.add_row(
                    "AWS Glue",
                    "[red]✗ Not Accessible[/red]",
                    f"[dim]{error_msg}[/dim]"
                )
            
            # S3
            if result.s3_accessible:
                service_table.add_row(
                    "Amazon S3",
                    "[green]✓ Accessible[/green]",
                    f"{result.s3_buckets_count} buckets found"
                )
            else:
                error_msg = result.errors.get("s3", "Unknown error")
                service_table.add_row(
                    "Amazon S3",
                    "[red]✗ Not Accessible[/red]",
                    f"[dim]{error_msg}[/dim]"
                )
            
            # Redshift
            if result.redshift_accessible:
                service_table.add_row(
                    "Amazon Redshift",
                    "[green]✓ Accessible[/green]",
                    f"{result.redshift_clusters_count} clusters found"
                )
            else:
                error_msg = result.errors.get("redshift", "Unknown error")
                service_table.add_row(
                    "Amazon Redshift",
                    "[red]✗ Not Accessible[/red]",
                    f"[dim]{error_msg}[/dim]"
                )
            
            console.print("\n")
            console.print(service_table)
            
        except Exception as e:
            console.print(f"[yellow]⚠[/yellow] Verification failed: {str(e)}")
    
    console.print("\n[bold green]✓ Authentication complete![/bold green]\n")


if __name__ == "__main__":
    login()
