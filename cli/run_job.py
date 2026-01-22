"""
CLI tool for running AWS Glue jobs locally
"""
import sys
import subprocess
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from pathlib import Path


console = Console()


def get_job_files() -> list:
    """Get list of available job files"""
    jobs_dir = Path("jobs")
    if not jobs_dir.exists():
        return []
    
    job_files = [
        f.stem 
        for f in jobs_dir.glob("*.py") 
        if not f.name.startswith('__')
    ]
    return sorted(job_files)


def run_spark_submit(job_name: str, job_args: dict = None) -> tuple:
    """
    Execute spark-submit in glue-dev container
    
    Returns:
        Tuple of (success: bool, stdout: str, stderr: str)
    """
    job_file = f"jobs/{job_name}.py"
    
    # Build command
    cmd = [
        "docker", "exec", "aws-glue-dev",
        "spark-submit",
        "--master", "local[*]",
        f"/workspace/{job_file}",
        "--JOB_NAME", job_name
    ]
    
    # Add custom arguments
    if job_args:
        for key, value in job_args.items():
            cmd.extend([f"--{key}", str(value)])
    
    console.print(f"[blue]Executing:[/blue] {' '.join(cmd[3:])}")
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600  # 10 minutes
        )
        
        return (result.returncode == 0, result.stdout, result.stderr)
    
    except subprocess.TimeoutExpired:
        return (False, "", "Job execution timeout (10 minutes)")
    except Exception as e:
        return (False, "", str(e))


@click.group()
def cli():
    """AWS Glue Job Runner CLI"""
    pass


@cli.command()
def list():
    """List available Glue jobs"""
    jobs = get_job_files()
    
    if not jobs:
        console.print("[yellow]No jobs found in jobs/ directory[/yellow]")
        return
    
    table = Table(title="Available Glue Jobs", show_header=True, header_style="bold magenta")
    table.add_column("Job Name", style="cyan")
    table.add_column("File Path", style="green")
    
    for job in jobs:
        table.add_row(job, f"jobs/{job}.py")
    
    console.print(table)


@cli.command()
@click.option('--job', '-j', required=True, help='Job name (without .py extension)')
@click.option('--arg', '-a', multiple=True, help='Additional job arguments (format: key=value)')
def run(job: str, arg: tuple):
    """
    Run a Glue job locally
    
    Example:
        python -m cli.run_job run --job sample_etl
        python -m cli.run_job run --job sample_etl --arg database=my_db --arg table=my_table
    """
    # Validate job exists
    available_jobs = get_job_files()
    if job not in available_jobs:
        console.print(f"[red]Error:[/red] Job '{job}' not found")
        console.print(f"[yellow]Available jobs:[/yellow] {', '.join(available_jobs)}")
        sys.exit(1)
    
    # Parse job arguments
    job_args = {}
    for a in arg:
        if '=' not in a:
            console.print(f"[red]Error:[/red] Invalid argument format: {a} (expected key=value)")
            sys.exit(1)
        key, value = a.split('=', 1)
        job_args[key] = value
    
    console.print(Panel(f"[bold]Running Job:[/bold] {job}", style="blue"))
    
    if job_args:
        console.print("[cyan]Arguments:[/cyan]")
        for key, value in job_args.items():
            console.print(f"  • {key} = {value}")
    
    # Execute job with progress spinner
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("[cyan]Executing Glue job...", total=None)
        
        success, stdout, stderr = run_spark_submit(job, job_args)
        
        progress.update(task, completed=True)
    
    # Display results
    if success:
        console.print(Panel("[bold green]✓ Job completed successfully[/bold green]", style="green"))
        
        if stdout:
            console.print("\n[bold]Output:[/bold]")
            console.print(stdout)
    else:
        console.print(Panel("[bold red]✗ Job failed[/bold red]", style="red"))
        
        if stderr:
            console.print("\n[bold red]Error:[/bold red]")
            console.print(stderr)
        
        if stdout:
            console.print("\n[bold]Output:[/bold]")
            console.print(stdout)
        
        sys.exit(1)


@cli.command()
@click.option('--job', '-j', required=True, help='Job name')
@click.option('--lines', '-n', default=100, help='Number of lines to show')
def logs(job: str, lines: int):
    """View Spark logs for a job"""
    cmd = [
        "docker", "exec", "aws-glue-dev",
        "bash", "-c",
        f"tail -n {lines} /tmp/spark-events/*.log 2>/dev/null || echo 'No logs found'"
    ]
    
    console.print(f"[blue]Fetching last {lines} lines of logs for job: {job}[/blue]")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        
        if result.stdout:
            console.print(Panel(result.stdout, title=f"Spark Logs - {job}", border_style="blue"))
        else:
            console.print("[yellow]No logs found[/yellow]")
    
    except Exception as e:
        console.print(f"[red]Error fetching logs:[/red] {str(e)}")
        sys.exit(1)


if __name__ == '__main__':
    cli()
