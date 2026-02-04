"""
main.py - FastAPI Application Entry Point

This module defines the REST API endpoints for the
Intelligent Document Assistant.

Endpoints:
- POST /api/generate: Generate Word document from DeepWiki URL
- GET /api/health: Health check endpoint
"""

import sys
import os
from io import BytesIO
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl, validator

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from extractor import DeepWikiExtractor
from parser import ContentParser, parse_content
from doc_generator import DocumentGenerator, generate_document
from utils import setup_logger, validate_deepwiki_url

# Initialize FastAPI app
app = FastAPI(
    title="Intelligent Document Assistant",
    description="Convert DeepWiki project pages into academic Word documents",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize logger
logger = setup_logger(__name__)


# ============================================
# Request/Response Models
# ============================================

class GenerateRequest(BaseModel):
    """Request model for document generation."""
    url: str
    
    @validator('url')
    def validate_url(cls, v):
        """Validate that the URL is properly formatted."""
        if not v:
            raise ValueError('URL is required')
        if not v.startswith(('http://', 'https://')):
            raise ValueError('URL must start with http:// or https://')
        return v


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    message: str
    version: str


class ErrorResponse(BaseModel):
    """Response model for errors."""
    error: str
    detail: Optional[str] = None


# ============================================
# API Endpoints
# ============================================

@app.get("/", response_model=HealthResponse)
async def root():
    """
    Root endpoint - basic information.
    
    Returns:
        Application information
    """
    return HealthResponse(
        status="online",
        message="Intelligent Document Assistant API",
        version="1.0.0"
    )


@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    
    Used by monitoring systems to verify the service is running.
    
    Returns:
        Health status
    """
    return HealthResponse(
        status="healthy",
        message="All systems operational",
        version="1.0.0"
    )


@app.post("/api/generate")
async def generate_document_endpoint(request: GenerateRequest):
    """
    Generate a Word document from a DeepWiki URL.
    
    This endpoint:
    1. Validates the URL
    2. Extracts content from the page
    3. Organizes content into sections
    4. Generates a Word document
    5. Returns the document as a downloadable file
    
    Args:
        request: GenerateRequest containing the URL
    
    Returns:
        StreamingResponse with the Word document
    
    Raises:
        HTTPException: If any step fails
    """
    url = request.url
    logger.info(f"Document generation requested for: {url}")
    
    try:
        # Step 1: Validate URL
        if not validate_deepwiki_url(url):
            logger.warning(f"URL validation failed: {url}")
            raise HTTPException(
                status_code=400,
                detail="Invalid URL. Please provide a valid web page URL."
            )
        
        # Step 2: Extract content
        logger.info("Starting content extraction...")
        extractor = DeepWikiExtractor(url)
        
        if not extractor.fetch_html():
            logger.error("Failed to fetch HTML content")
            raise HTTPException(
                status_code=502,
                detail="Could not fetch content from the provided URL. Please check if the URL is accessible."
            )
        
        nodes = extractor.parse()
        
        if not nodes:
            logger.warning("No content extracted from the page")
            raise HTTPException(
                status_code=422,
                detail="No extractable content found on the page."
            )
        
        logger.info(f"Extracted {len(nodes)} content nodes")
        
        # Step 3: Organize content
        logger.info("Organizing content into sections...")
        parser = ContentParser(nodes)
        document_structure = parser.organize_content()
        
        if not document_structure.sections:
            logger.warning("No sections created from content")
            raise HTTPException(
                status_code=422,
                detail="Could not organize content into document sections."
            )
        
        logger.info(f"Created {len(document_structure.sections)} sections")
        
        # Step 4: Generate document
        logger.info("Generating Word document...")
        generator = DocumentGenerator(document_structure)
        doc_bytes = generator.generate()
        
        if not doc_bytes:
            logger.error("Document generation failed")
            raise HTTPException(
                status_code=500,
                detail="Failed to generate the document. Please try again."
            )
        
        # Step 5: Prepare filename
        safe_title = "".join(
            c for c in document_structure.document_title 
            if c.isalnum() or c in (' ', '-', '_')
        )[:50]  # Limit filename length
        
        if not safe_title:
            safe_title = "document"
        
        filename = f"{safe_title}.docx"
        
        logger.info(f"Document generated successfully: {filename}")
        
        # Step 6: Return document as streaming response
        return StreamingResponse(
            doc_bytes,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            }
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
        
    except Exception as e:
        logger.error(f"Unexpected error during document generation: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"An unexpected error occurred: {str(e)}"
        )


@app.post("/api/preview")
async def preview_content(request: GenerateRequest):
    """
    Preview extracted content without generating document.
    
    Useful for debugging and verifying extraction works correctly.
    
    Args:
        request: GenerateRequest containing the URL
    
    Returns:
        JSON with extracted content structure
    """
    url = request.url
    logger.info(f"Content preview requested for: {url}")
    
    try:
        # Extract content
        extractor = DeepWikiExtractor(url)
        
        if not extractor.fetch_html():
            raise HTTPException(
                status_code=502,
                detail="Could not fetch content from the provided URL."
            )
        
        nodes = extractor.parse()
        
        # Organize content
        parser = ContentParser(nodes)
        document_structure = parser.organize_content()
        
        # Return structured summary
        return JSONResponse({
            "success": True,
            "url": url,
            "title": document_structure.document_title,
            "section_count": len(document_structure.sections),
            "image_count": document_structure.image_count,
            "sections": [
                {
                    "type": section.section_type.value,
                    "title": section.title,
                    "content_items": len(section.content)
                }
                for section in document_structure.sections
            ]
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Preview error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# Application Startup
# ============================================

if __name__ == "__main__":
    import uvicorn
    
    # Run the server
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # Enable hot reload for development
        log_level="info"
    )
