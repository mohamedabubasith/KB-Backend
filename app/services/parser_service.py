import asyncio
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from docling.document_converter import DocumentConverter
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.database import ParseJob, JobStatus
from app.models.schemas import ParseJobResponse, ParseJobList


class ParserService:
    def __init__(self):
        self.storage_path = Path(settings.parsed_docs_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # Configure Docling with OCR
        pipeline_options = PdfPipelineOptions()
        pipeline_options.do_ocr = True
        pipeline_options.ocr_options.use_gpu = False  # CPU-friendly
        
        self.converter = DocumentConverter(
            pipeline_options=pipeline_options,
            allowed_formats=[
                InputFormat.PDF,
                InputFormat.DOCX,
                InputFormat.PPTX,
                InputFormat.XLSX,
                InputFormat.IMAGE,
                InputFormat.HTML,
                InputFormat.TXT
            ]
        )
    
    async def create_parse_job(self, filename: str, original_filename: str, db: Session) -> ParseJob:
        """Create a new parse job in the database."""
        job = ParseJob(
            filename=filename,
            original_filename=original_filename
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        return job
    
    async def process_document(self, job_id: int, file_path: str, db: Session) -> None:
        """Process a document in the background."""
        job = db.query(ParseJob).filter(ParseJob.id == job_id).first()
        if not job:
            return
        
        try:
            # Update status to processing
            job.status = JobStatus.PROCESSING
            db.commit()
            
            # Convert document
            result = self.converter.convert(file_path)
            
            # Generate unique filename for MD output
            unique_filename = f"{uuid.uuid4().hex}_{Path(job.original_filename).stem}.md"
            output_path = self.storage_path / unique_filename
            
            # Save as markdown
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(result.document.export_to_markdown())
            
            # Update job with results
            job.status = JobStatus.COMPLETED
            job.parsed_filename = unique_filename
            job.parsed_path = str(output_path)
            job.completed_at = datetime.utcnow()
            
        except Exception as e:
            job.status = JobStatus.FAILED
            job.error_message = str(e)
        
        finally:
            db.commit()
    
    async def get_job_status(self, job_id: int, db: Session) -> Optional[ParseJobResponse]:
        """Get job status by ID."""
        job = db.query(ParseJob).filter(ParseJob.id == job_id).first()
        if job:
            return ParseJobResponse.model_validate(job)
        return None
    
    async def get_all_jobs(self, db: Session, skip: int = 0, limit: int = 100) -> ParseJobList:
        """Get all parse jobs with pagination."""
        query = db.query(ParseJob)
        total = query.count()
        jobs = query.offset(skip).limit(limit).all()
        
        return ParseJobList(
            jobs=[ParseJobResponse.model_validate(job) for job in jobs],
            total=total
        )
    
    def get_parsed_file_path(self, filename: str) -> Optional[Path]:
        """Get the full path to a parsed file."""
        file_path = self.storage_path / filename
        if file_path.exists():
            return file_path
        return None


# Global parser service instance
parser_service = ParserService()