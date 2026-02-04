"""
extractor.py - Content Extraction Module

This module handles fetching and parsing HTML content from DeepWiki URLs.
It extracts:
- Headings (h1-h6)
- Paragraphs
- Lists (ordered and unordered)
- Code blocks
- Images

IMPORTANT: Images are extracted as URLs only. No modification or regeneration.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum

import requests
from bs4 import BeautifulSoup, Tag

from utils import setup_logger, clean_text

# Initialize logger
logger = setup_logger(__name__)


# ============================================
# Data Models
# ============================================

class ContentType(Enum):
    """Enumeration of content types that can be extracted."""
    HEADING = "heading"
    PARAGRAPH = "paragraph"
    LIST = "list"
    CODE_BLOCK = "code_block"
    IMAGE = "image"
    UNKNOWN = "unknown"


@dataclass
class ContentNode:
    """
    Represents a single piece of extracted content.
    
    Attributes:
        content_type: Type of content (heading, paragraph, etc.)
        text: Text content (for text-based nodes)
        level: Heading level (1-6) if applicable
        items: List items if content_type is LIST
        image_url: URL of image if content_type is IMAGE
        alt_text: Alternative text for images
        language: Programming language for code blocks
        raw_html: Original HTML for reference
    """
    content_type: ContentType
    text: str = ""
    level: int = 0
    items: List[str] = field(default_factory=list)
    image_url: str = ""
    alt_text: str = ""
    language: str = ""
    raw_html: str = ""


# ============================================
# DeepWiki Extractor Class
# ============================================

class DeepWikiExtractor:
    """
    Extracts content from DeepWiki project pages.
    
    This class handles:
    1. Fetching HTML from the provided URL
    2. Parsing the DOM to find the main content area
    3. Extracting individual content nodes in order
    """
    
    # Common selectors for main content area (adjust based on DeepWiki structure)
    CONTENT_SELECTORS = [
        'main',
        'article',
        '.content',
        '.main-content',
        '#content',
        '.markdown-body',
        '.documentation',
        '[role="main"]'
    ]
    
    # Elements to skip during extraction
    SKIP_ELEMENTS = [
        'nav', 'header', 'footer', 'aside', 'script', 'style',
        'noscript', 'iframe', 'form', 'button', '.sidebar',
        '.navigation', '.menu', '.advertisement'
    ]
    
    def __init__(self, url: str):
        """
        Initialize the extractor with a URL.
        
        Args:
            url: DeepWiki project URL to extract content from
        """
        self.url = url
        self.html_content: str = ""
        self.soup: Optional[BeautifulSoup] = None
        self.nodes: List[ContentNode] = []
        self.base_url: str = ""
        
        logger.info(f"Extractor initialized for URL: {url}")
    
    def fetch_html(self, timeout: int = 30) -> bool:
        """
        Fetch HTML content from the URL.
        
        Args:
            timeout: Request timeout in seconds
        
        Returns:
            True if fetch successful, False otherwise
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
            }
            
            logger.info(f"Fetching HTML from: {self.url}")
            
            response = requests.get(
                self.url,
                headers=headers,
                timeout=timeout
            )
            response.raise_for_status()
            
            self.html_content = response.text
            
            # Extract base URL for resolving relative image paths
            from urllib.parse import urlparse
            parsed = urlparse(self.url)
            self.base_url = f"{parsed.scheme}://{parsed.netloc}"
            
            logger.info(f"HTML fetched successfully: {len(self.html_content)} characters")
            return True
            
        except requests.exceptions.Timeout:
            logger.error(f"Request timeout: {self.url}")
            return False
        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP error: {e}")
            return False
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            return False
    
    def parse(self) -> List[ContentNode]:
        """
        Parse the fetched HTML and extract content nodes.
        
        Returns:
            List of ContentNode objects in document order
        """
        if not self.html_content:
            logger.warning("No HTML content to parse. Call fetch_html() first.")
            return []
        
        # Parse HTML with BeautifulSoup
        self.soup = BeautifulSoup(self.html_content, 'lxml')
        
        # Find the main content container
        content_container = self._find_main_content()
        
        if not content_container:
            logger.warning("Could not find main content container. Using body.")
            content_container = self.soup.body or self.soup
        
        # Extract nodes from the content container
        self._extract_nodes(content_container)
        
        logger.info(f"Extracted {len(self.nodes)} content nodes")
        return self.nodes
    
    def _find_main_content(self) -> Optional[Tag]:
        """
        Find the main content container in the HTML.
        
        Tries multiple common selectors to locate the primary content area.
        
        Returns:
            BeautifulSoup Tag object or None
        """
        for selector in self.CONTENT_SELECTORS:
            container = self.soup.select_one(selector)
            if container:
                logger.info(f"Found main content using selector: {selector}")
                return container
        
        return None
    
    def _extract_nodes(self, container: Tag) -> None:
        """
        Recursively extract content nodes from a container.
        
        Args:
            container: BeautifulSoup Tag to extract content from
        """
        # Process all direct children and nested elements
        for element in container.find_all(True, recursive=True):
            # Skip unwanted elements
            if self._should_skip(element):
                continue
            
            node = self._process_element(element)
            if node:
                self.nodes.append(node)
    
    def _should_skip(self, element: Tag) -> bool:
        """
        Check if an element should be skipped.
        
        Args:
            element: BeautifulSoup Tag to check
        
        Returns:
            True if element should be skipped
        """
        # Skip based on tag name
        if element.name in ['nav', 'header', 'footer', 'aside', 'script', 
                            'style', 'noscript', 'iframe', 'form', 'button']:
            return True
        
        # Skip based on class
        element_classes = element.get('class', [])
        skip_classes = ['sidebar', 'navigation', 'menu', 'nav', 'footer', 
                        'header', 'advertisement', 'ad', 'cookie']
        
        for cls in element_classes:
            if any(skip in cls.lower() for skip in skip_classes):
                return True
        
        return False
    
    def _process_element(self, element: Tag) -> Optional[ContentNode]:
        """
        Process a single HTML element into a ContentNode.
        
        Args:
            element: BeautifulSoup Tag to process
        
        Returns:
            ContentNode or None if element should be ignored
        """
        tag_name = element.name.lower()
        
        # Handle headings
        if tag_name in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
            return self._extract_heading(element)
        
        # Handle paragraphs
        elif tag_name == 'p':
            return self._extract_paragraph(element)
        
        # Handle lists
        elif tag_name in ['ul', 'ol']:
            return self._extract_list(element)
        
        # Handle code blocks
        elif tag_name == 'pre':
            return self._extract_code_block(element)
        
        # Handle images
        elif tag_name == 'img':
            return self._extract_image(element)
        
        return None
    
    def _extract_heading(self, element: Tag) -> ContentNode:
        """Extract heading content."""
        level = int(element.name[1])  # h1 -> 1, h2 -> 2, etc.
        text = clean_text(element.get_text())
        
        return ContentNode(
            content_type=ContentType.HEADING,
            text=text,
            level=level,
            raw_html=str(element)
        )
    
    def _extract_paragraph(self, element: Tag) -> Optional[ContentNode]:
        """Extract paragraph content."""
        text = clean_text(element.get_text())
        
        # Skip empty paragraphs
        if not text:
            return None
        
        return ContentNode(
            content_type=ContentType.PARAGRAPH,
            text=text,
            raw_html=str(element)
        )
    
    def _extract_list(self, element: Tag) -> Optional[ContentNode]:
        """Extract list content."""
        items = []
        
        for li in element.find_all('li', recursive=False):
            item_text = clean_text(li.get_text())
            if item_text:
                items.append(item_text)
        
        # Skip empty lists
        if not items:
            return None
        
        return ContentNode(
            content_type=ContentType.LIST,
            items=items,
            raw_html=str(element)
        )
    
    def _extract_code_block(self, element: Tag) -> Optional[ContentNode]:
        """Extract code block content."""
        # Get the code text
        code_element = element.find('code')
        if code_element:
            code_text = code_element.get_text()
            
            # Try to determine the language from class
            classes = code_element.get('class', [])
            language = ""
            for cls in classes:
                if cls.startswith('language-'):
                    language = cls.replace('language-', '')
                    break
        else:
            code_text = element.get_text()
            language = ""
        
        # Skip empty code blocks
        if not code_text.strip():
            return None
        
        return ContentNode(
            content_type=ContentType.CODE_BLOCK,
            text=code_text,
            language=language,
            raw_html=str(element)
        )
    
    def _extract_image(self, element: Tag) -> Optional[ContentNode]:
        """
        Extract image information.
        
        IMPORTANT: Only extracts the URL and alt text.
        Does NOT modify or regenerate the image.
        """
        src = element.get('src', '')
        alt = element.get('alt', '')
        
        # Skip if no source
        if not src:
            return None
        
        # Skip base64 encoded images (usually small icons)
        if src.startswith('data:'):
            return None
        
        # Resolve relative URLs
        if not src.startswith(('http://', 'https://')):
            if src.startswith('//'):
                src = 'https:' + src
            elif src.startswith('/'):
                src = self.base_url + src
            else:
                src = self.base_url + '/' + src
        
        logger.info(f"Extracted image: {src[:80]}...")
        
        return ContentNode(
            content_type=ContentType.IMAGE,
            image_url=src,
            alt_text=alt or "Figure",
            raw_html=str(element)
        )
    
    def get_extracted_content(self) -> Dict[str, Any]:
        """
        Get all extracted content as a dictionary.
        
        Returns:
            Dictionary containing all extracted nodes
        """
        return {
            "url": self.url,
            "node_count": len(self.nodes),
            "nodes": [
                {
                    "type": node.content_type.value,
                    "text": node.text,
                    "level": node.level,
                    "items": node.items,
                    "image_url": node.image_url,
                    "alt_text": node.alt_text,
                    "language": node.language
                }
                for node in self.nodes
            ]
        }
