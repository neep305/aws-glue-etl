"""
Jobs router - Execute AWS Glue jobs
"""
import os
import subprocess
import asyncio
from typing import Dict, List, Optional
from fastapi import APIRouter, HTTPException, Depends, status
from backend.routers.auth import verify_token
from backend.models.schemas import RunJobRequest, RunJobResponse, ListJobsResponse, JobInfo


router = APIRouter(prefix="/jobs", tags=["jobs"])


def get_job_files() -> List[str]:
    """Get list of available job files"""
    jobs_dir = "/workspace/jobs" if os.path.exists("/workspace/jobs") else "jobs"
    
    if not os.path.exists(jobs_dir):
        return []
    
    job_files = [
        f.replace('.py', '') 
        for f in os.listdir(jobs_dir) 
        if f.endswith('.py') and not f.startswith('__')
    ]
    return sorted(job_files)


@router.get("", response_model=ListJobsResponse)
async def list_jobs(user_id: str = Depends(verify_token)):
    """
    List available Glue jobs
    
    Returns list of .py files in jobs/ directory
    """
    try:
        job_names = get_job_files()
        jobs = [
            JobInfo(
                job_name=name,
                file_path=f"jobs/{name}.py",
                description=f"Glue ETL job: {name}"
            )
            for name in job_names
        ]
        
        return ListJobsResponse(jobs=jobs, total=len(jobs))
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list jobs: {str(e)}"
        )


@router.post("/run", response_model=RunJobResponse)
async def run_job(
    request: RunJobRequest,
    user_id: str = Depends(verify_token)
):
    """
    Execute a Glue job in glue-dev container
    
    - **job_name**: Name of the job file (without .py extension)
    - **job_args**: Additional job arguments (optional)
    """
    try:
        # Validate job exists
        available_jobs = get_job_files()
        if request.job_name not in available_jobs:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Job '{request.job_name}' not found. Available: {available_jobs}"
            )
        
        # Build spark-submit command
        job_file = f"jobs/{request.job_name}.py"
        
        # Base command
        cmd = [
            "docker", "exec", "aws-glue-dev",
            "spark-submit",
            "--master", "local[*]",
            f"/workspace/{job_file}",
            "--JOB_NAME", request.job_name
        ]
        
        # Add custom job arguments
        if request.job_args:
            for key, value in request.job_args.items():
                cmd.extend([f"--{key}", str(value)])
        
        # Execute job
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300  # 5 minutes timeout
        )
        
        success = result.returncode == 0
        
        return RunJobResponse(
            success=success,
            job_name=request.job_name,
            exit_code=result.returncode,
            stdout=result.stdout,
            stderr=result.stderr,
            message="Job completed successfully" if success else "Job failed"
        )
    
    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=status.HTTP_408_REQUEST_TIMEOUT,
            detail="Job execution timeout (5 minutes)"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to execute job: {str(e)}"
        )


@router.get("/{job_name}/logs")
async def get_job_logs(
    job_name: str,
    lines: int = 100,
    user_id: str = Depends(verify_token)
):
    """
    Get recent Spark logs for a job
    
    Returns last N lines from Spark event logs
    """
    try:
        # Check if job exists
        available_jobs = get_job_files()
        if job_name not in available_jobs:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Job '{job_name}' not found"
            )
        
        # Get Spark logs from container
        cmd = [
            "docker", "exec", "aws-glue-dev",
            "bash", "-c",
            f"tail -n {lines} /tmp/spark-events/*.log 2>/dev/null || echo 'No logs found'"
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        
        return {
            "job_name": job_name,
            "logs": result.stdout,
            "lines_requested": lines
        }
    
    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=status.HTTP_408_REQUEST_TIMEOUT,
            detail="Log retrieval timeout"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get logs: {str(e)}"
        )
