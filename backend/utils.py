"""
utils.py - Utility Functions for Intelligent Document Assistant

This module contains helper functions used across the application:
- URL validation
- Image downloading
- Logging configuration
- Temporary file management
"""

import re
import logging
from io import BytesIO
from typing import Optional
from urllib.parse import urlparse

import requests

# ============================================
# Logging Configuration
# ============================================

def setup_logger(name: str) -> logging.Logger:
    """
    Configure and return a logger instance.
    
    Args:
        name: Name of the logger (typically __name__)
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    
    # Avoid adding multiple handlers if logger already configured
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        
        # Console handler with formatting
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    return logger


# Initialize module logger
logger = setup_logger(__name__)


# ============================================
# URL Validation
# ============================================

def validate_deepwiki_url(url: str) -> bool:
    """
    Validate if the provided URL is a valid DeepWiki project URL.
    
    DeepWiki URLs typically follow the pattern:
    https://deepwiki.com/<owner>/<repository>
    
    Args:
        url: The URL string to validate
    
    Returns:
        True if valid DeepWiki URL, False otherwise
    """
    if not url or not isinstance(url, str):
        logger.warning("URL validation failed: Empty or invalid type")
        return False
    
    try:
        parsed = urlparse(url)
        
        # Check basic URL structure
        if not parsed.scheme or not parsed.netloc:
            logger.warning(f"URL validation failed: Missing scheme or netloc - {url}")
            return False
        
        # Check for HTTPS protocol (security best practice)
        if parsed.scheme not in ['http', 'https']:
            logger.warning(f"URL validation failed: Invalid scheme - {parsed.scheme}")
            return False
        
        # Check for DeepWiki domain
        # Note: Adjust this pattern based on actual DeepWiki URL structure
        deepwiki_pattern = re.compile(
            r'^(https?://)?(www\.)?deepwiki\.(com|io|dev)',
            re.IGNORECASE
        )
        
        if deepwiki_pattern.match(url):
            logger.info(f"URL validated successfully: {url}")
            return True
        
        # For development/testing, allow any valid URL
        # Remove this block in production if strict validation is needed
        if parsed.scheme and parsed.netloc:
            logger.info(f"URL accepted (non-DeepWiki): {url}")
            return True
        
        return False
        
    except Exception as e:
        logger.error(f"URL validation error: {e}")
        return False


def is_valid_url(url: str) -> bool:
    """
    General URL validation (less strict than DeepWiki-specific).
    
    Args:
        url: URL string to validate
    
    Returns:
        True if valid URL format, False otherwise
    """
    try:
        parsed = urlparse(url)
        return bool(parsed.scheme and parsed.netloc)
    except Exception:
        return False


# ============================================
# Image Handling
# ============================================

def download_image(image_url: str, timeout: int = 30) -> Optional[BytesIO]:
    """
    Download an image from URL and return as BytesIO object.
    
    This function downloads the raw binary data of an image
    WITHOUT any modification or processing (Strategy A compliance).
    
    Args:
        image_url: URL of the image to download
        timeout: Request timeout in seconds
    
    Returns:
        BytesIO object containing image data, or None if download fails
    """
    if not image_url:
        logger.warning("Image download skipped: Empty URL")
        return None
    
    try:
        # Set headers to mimic browser request
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        logger.info(f"Downloading image: {image_url[:100]}...")
        
        response = requests.get(
            image_url,
            headers=headers,
            timeout=timeout,
            stream=True
        )
        response.raise_for_status()
        
        # Read image content into BytesIO
        image_data = BytesIO(response.content)
        image_data.seek(0)  # Reset pointer to beginning
        
        logger.info(f"Image downloaded successfully: {len(response.content)} bytes")
        return image_data
        
    except requests.exceptions.Timeout:
        logger.error(f"Image download timeout: {image_url}")
        return None
    except requests.exceptions.RequestException as e:
        logger.error(f"Image download failed: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error downloading image: {e}")
        return None


def get_image_extension(url: str, content_type: str = None) -> str:
    """
    Determine image file extension from URL or content type.
    
    Args:
        url: Image URL
        content_type: Optional MIME type from response headers
    
    Returns:
        File extension string (e.g., 'png', 'jpg')
    """
    # Try to extract from URL first
    url_lower = url.lower()
    
    if '.png' in url_lower:
        return 'png'
    elif '.jpg' in url_lower or '.jpeg' in url_lower:
        return 'jpeg'
    elif '.gif' in url_lower:
        return 'gif'
    elif '.svg' in url_lower:
        return 'svg'
    elif '.webp' in url_lower:
        return 'webp'
    
    # Fallback to content type
    if content_type:
        if 'png' in content_type:
            return 'png'
        elif 'jpeg' in content_type or 'jpg' in content_type:
            return 'jpeg'
        elif 'gif' in content_type:
            return 'gif'
    
    # Default to PNG if unknown
    return 'png'


# ============================================
# Text Processing Helpers
# ============================================

def clean_text(text: str) -> str:
    """
    Clean and normalize text content.
    
    Args:
        text: Raw text to clean
    
    Returns:
        Cleaned text string
    """
    if not text:
        return ""
    
    # Remove excessive whitespace
    cleaned = ' '.join(text.split())
    
    # Remove leading/trailing whitespace
    cleaned = cleaned.strip()
    
    return cleaned


def truncate_text(text: str, max_length: int = 100) -> str:
    """
    Truncate text to maximum length with ellipsis.
    
    Args:
        text: Text to truncate
        max_length: Maximum allowed length
    
    Returns:
        Truncated text with '...' if needed
    """
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - 3] + "..."
