from typing import List
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from pathlib import Path
import shutil
import uuid

from app.core.dependencies import get_api_key
from app.models.database import get_db
from app.models.schemas import ParseJobResponse, ParseJobList, FileUploadResponse
from app.services.parser_service import parser_service

router = APIRouter(prefix="/parser", tags=["parser"])


@router.post("/upload", response_model=List[FileUploadResponse])
async def upload_documents(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(..., description="Documents to parse"),
    api_key: str = Depends(get_api_key),
    db: Session = Depends(get_db)
):
    """
    Upload multiple documents for parsing.
    
    Supports PDF, DOCX, PPTX, XLSX, images, HTML, and TXT files.
    """
    responses = []
    
    for file in files:
        if not file.filename:
            continue
            
        # Validate file extension
        allowed_extensions = {'.pdf', '.docx', '.pptx', '.xlsx', '.jpg', '.jpeg', '.png', '.html', '.txt'}
        file_ext = Path(file.filename).suffix.lower()
        
        if file_ext not in allowed_extensions:
            responses.append(FileUploadResponse(
                job_id=-1,
                filename=file.filename,
                status="rejected",
                message=f"Unsupported file type: {file_ext}"
            ))
            continue
        
        try:
            # Save uploaded file
            unique_filename = f"{uuid.uuid4().hex}{file_ext}"
            file_path = Path("storage/uploads") / unique_filename
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            # Create parse job
            job = await parser_service.create_parse_job(
                filename=unique_filename,
                original_filename=file.filename,
                db=db
            )
            
            # Process in background
            def process_job():
                import asyncio
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(parser_service.process_document(
                    job_id=job.id,
                    file_path=str(file_path),
                    db=db
                ))
                loop.close()
            
            background_tasks.add_task(process_job)
            
            responses.append(FileUploadResponse(
                job_id=job.id,
                filename=file.filename,
                status=job.status,
                message=f"Document uploaded successfully. Job ID: {job.id}"
            ))
            
        except Exception as e:
            responses.append(FileUploadResponse(
                job_id=-1,
                filename=file.filename,
                status="error",
                message=f"Upload failed: {str(e)}"
            ))
    
    return responses


@router.get("/jobs", response_model=ParseJobList)
async def list_parse_jobs(
    skip: int = 0,
    limit: int = 100,
    api_key: str = Depends(get_api_key),
    db: Session = Depends(get_db)
):
    """List all parse jobs with pagination."""
    return await parser_service.get_all_jobs(db, skip=skip, limit=limit)


@router.get("/jobs/{job_id}", response_model=ParseJobResponse)
async def get_parse_job(
    job_id: int,
    api_key: str = Depends(get_api_key),
    db: Session = Depends(get_db)
):
    """Get a specific parse job by ID."""
    job = await parser_service.get_job_status(job_id, db)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Parse job {job_id} not found"
        )
    return job


@router.get("/jobs/{job_id}/download")
async def download_parsed_file(
    job_id: int,
    api_key: str = Depends(get_api_key),
    db: Session = Depends(get_db)
):
    """Download the parsed markdown file for a completed job."""
    job = await parser_service.get_job_status(job_id, db)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Parse job {job_id} not found"
        )
    
    if job.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Job {job_id} is not completed"
        )
    
    if not job.parsed_filename:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No parsed file available for job {job_id}"
        )
    
    file_path = parser_service.get_parsed_file_path(job.parsed_filename)
    if not file_path or not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Parsed file not found"
        )
    
    from fastapi.responses import FileResponse
    return FileResponse(
        path=str(file_path),
        filename=job.parsed_filename,
        media_type="text/markdown"
    )