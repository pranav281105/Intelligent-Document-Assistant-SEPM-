"""
doc_generator.py - Word Document Generation Module

This module creates professional Microsoft Word documents from
structured content using python-docx.

Features:
- Academic formatting with proper styles
- Image embedding with captions (Strategy A - no regeneration)
- Code block formatting with monospace font
- Proper page layout and spacing
"""

from io import BytesIO
from typing import Optional
import tempfile
import os

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn

from parser import DocumentStructure, Section, SectionType
from extractor import ContentNode, ContentType
from utils import setup_logger, download_image

# Initialize logger
logger = setup_logger(__name__)


# ============================================
# Document Styles Configuration
# ============================================

class DocumentStyles:
    """Configuration for document formatting styles."""
    
    # Page margins (in inches)
    MARGIN_TOP = 1.0
    MARGIN_BOTTOM = 1.0
    MARGIN_LEFT = 1.25
    MARGIN_RIGHT = 1.25
    
    # Font settings
    TITLE_FONT = "Arial"
    TITLE_SIZE = Pt(24)
    
    HEADING_FONT = "Arial"
    HEADING1_SIZE = Pt(18)
    HEADING2_SIZE = Pt(14)
    HEADING3_SIZE = Pt(12)
    
    BODY_FONT = "Times New Roman"
    BODY_SIZE = Pt(12)
    
    CODE_FONT = "Courier New"
    CODE_SIZE = Pt(10)
    
    CAPTION_FONT = "Arial"
    CAPTION_SIZE = Pt(10)
    
    # Spacing
    LINE_SPACING = 1.15
    PARAGRAPH_AFTER = Pt(10)
    
    # Image settings
    MAX_IMAGE_WIDTH = Inches(5.5)  # Leave margins


# ============================================
# Document Generator Class
# ============================================

class DocumentGenerator:
    """
    Generates Word documents from structured content.
    
    This class handles:
    1. Document creation and styling
    2. Section rendering with proper formatting
    3. Image embedding with captions
    4. Code block formatting
    """
    
    def __init__(self, document_structure: DocumentStructure):
        """
        Initialize the generator with structured content.
        
        Args:
            document_structure: Organized document content
        """
        self.structure = document_structure
        self.doc = Document()
        self.image_counter = 0
        
        # Track temporary files for cleanup
        self.temp_files = []
        
        logger.info(f"Generator initialized for: {document_structure.document_title}")
    
    def generate(self) -> BytesIO:
        """
        Generate the complete Word document.
        
        Returns:
            BytesIO object containing the document
        """
        try:
            # Set up document formatting
            self._setup_document()
            
            # Add document title
            self._add_title()
            
            # Add each section
            for section in self.structure.sections:
                self._add_section(section)
            
            # Save to BytesIO
            output = BytesIO()
            self.doc.save(output)
            output.seek(0)
            
            logger.info("Document generated successfully")
            return output
            
        finally:
            # Clean up any temporary files
            self._cleanup_temp_files()
    
    def _setup_document(self) -> None:
        """Configure document-wide settings and styles."""
        
        # Set page margins
        sections = self.doc.sections
        for section in sections:
            section.top_margin = Inches(DocumentStyles.MARGIN_TOP)
            section.bottom_margin = Inches(DocumentStyles.MARGIN_BOTTOM)
            section.left_margin = Inches(DocumentStyles.MARGIN_LEFT)
            section.right_margin = Inches(DocumentStyles.MARGIN_RIGHT)
        
        # Configure default styles
        self._setup_styles()
        
        logger.info("Document setup complete")
    
    def _setup_styles(self) -> None:
        """Set up custom paragraph and character styles."""
        styles = self.doc.styles
        
        # Configure Normal style (body text)
        normal_style = styles['Normal']
        normal_font = normal_style.font
        normal_font.name = DocumentStyles.BODY_FONT
        normal_font.size = DocumentStyles.BODY_SIZE
        
        # Configure heading styles
        for level in [1, 2, 3]:
            heading_style = styles[f'Heading {level}']
            heading_font = heading_style.font
            heading_font.name = DocumentStyles.HEADING_FONT
            heading_font.bold = True
            heading_font.color.rgb = RGBColor(0x2E, 0x4A, 0x62)  # Dark blue
            
            if level == 1:
                heading_font.size = DocumentStyles.HEADING1_SIZE
            elif level == 2:
                heading_font.size = DocumentStyles.HEADING2_SIZE
            else:
                heading_font.size = DocumentStyles.HEADING3_SIZE
    
    def _add_title(self) -> None:
        """Add the document main title."""
        title = self.structure.document_title
        
        title_para = self.doc.add_paragraph()
        title_run = title_para.add_run(title)
        
        # Style the title
        title_run.font.name = DocumentStyles.TITLE_FONT
        title_run.font.size = DocumentStyles.TITLE_SIZE
        title_run.font.bold = True
        title_run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x2E)  # Dark navy
        
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_para.space_after = Pt(24)
        
        # Add a horizontal line
        self.doc.add_paragraph("_" * 80)
        
        logger.info(f"Title added: {title}")
    
    def _add_section(self, section: Section) -> None:
        """
        Add a complete section to the document.
        
        Args:
            section: Section object with title and content
        """
        # Add section heading
        self._add_heading(section.title, level=2)
        
        # Add each content item
        for node in section.content:
            self._add_content_node(node)
        
        # Add spacing after section
        self.doc.add_paragraph()
    
    def _add_heading(self, text: str, level: int = 2) -> None:
        """
        Add a heading to the document.
        
        Args:
            text: Heading text
            level: Heading level (1-6)
        """
        # Clamp level to valid range
        level = max(1, min(level, 4))
        
        heading = self.doc.add_heading(text, level=level)
        heading.paragraph_format.space_before = Pt(18)
        heading.paragraph_format.space_after = Pt(12)
    
    def _add_content_node(self, node: ContentNode) -> None:
        """
        Add a content node to the document.
        
        Args:
            node: ContentNode to render
        """
        if node.content_type == ContentType.HEADING:
            # Sub-headings within sections
            self._add_heading(node.text, level=node.level)
        
        elif node.content_type == ContentType.PARAGRAPH:
            self._add_paragraph(node.text)
        
        elif node.content_type == ContentType.LIST:
            self._add_list(node.items)
        
        elif node.content_type == ContentType.CODE_BLOCK:
            self._add_code_block(node.text, node.language)
        
        elif node.content_type == ContentType.IMAGE:
            self._add_image(node.image_url, node.alt_text)
    
    def _add_paragraph(self, text: str) -> None:
        """
        Add a paragraph of text.
        
        Args:
            text: Paragraph text content
        """
        para = self.doc.add_paragraph(text)
        para.paragraph_format.space_after = DocumentStyles.PARAGRAPH_AFTER
        para.paragraph_format.line_spacing = DocumentStyles.LINE_SPACING
    
    def _add_list(self, items: list) -> None:
        """
        Add a bullet list.
        
        Args:
            items: List of strings
        """
        for item in items:
            para = self.doc.add_paragraph(item, style='List Bullet')
            para.paragraph_format.space_after = Pt(6)
    
    def _add_code_block(self, code: str, language: str = "") -> None:
        """
        Add a formatted code block.
        
        Args:
            code: Code text content
            language: Programming language (optional)
        """
        # Add language label if provided
        if language:
            lang_para = self.doc.add_paragraph()
            lang_run = lang_para.add_run(f"[{language.upper()}]")
            lang_run.font.size = Pt(9)
            lang_run.font.bold = True
            lang_run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
        
        # Add code content
        code_para = self.doc.add_paragraph()
        code_run = code_para.add_run(code)
        
        # Apply monospace formatting
        code_run.font.name = DocumentStyles.CODE_FONT
        code_run.font.size = DocumentStyles.CODE_SIZE
        
        # Add light gray background using XML
        self._set_paragraph_shading(code_para, "E8E8E8")
        
        code_para.paragraph_format.left_indent = Inches(0.25)
        code_para.paragraph_format.space_before = Pt(6)
        code_para.paragraph_format.space_after = Pt(12)
    
    def _set_paragraph_shading(self, paragraph, color: str) -> None:
        """
        Set background color/shading for a paragraph.
        
        Args:
            paragraph: Document paragraph object
            color: Hex color string (without #)
        """
        try:
            shading = paragraph.paragraph_format._element.get_or_add_pPr()
            shd = shading.get_or_add_shd()
            shd.set(qn('w:fill'), color)
        except Exception as e:
            logger.warning(f"Could not set paragraph shading: {e}")
    
    def _add_image(self, image_url: str, alt_text: str) -> None:
        """
        Add an image to the document.
        
        IMPORTANT: This downloads and embeds the ORIGINAL image
        without any modification (Strategy A compliance).
        
        Args:
            image_url: URL of the image
            alt_text: Caption text for the image
        """
        self.image_counter += 1
        caption = f"Figure {self.image_counter}: {alt_text}"
        
        try:
            # Download the image
            image_data = download_image(image_url)
            
            if not image_data:
                # If download fails, add placeholder text
                self._add_image_placeholder(caption, image_url)
                return
            
            # Save to temporary file (required by python-docx)
            temp_file = self._save_temp_image(image_data)
            
            if not temp_file:
                self._add_image_placeholder(caption, image_url)
                return
            
            # Add image to document
            self.doc.add_picture(temp_file, width=DocumentStyles.MAX_IMAGE_WIDTH)
            
            # Center the image
            last_paragraph = self.doc.paragraphs[-1]
            last_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # Add caption
            self._add_image_caption(caption)
            
            logger.info(f"Image added: {caption}")
            
        except Exception as e:
            logger.error(f"Error adding image: {e}")
            self._add_image_placeholder(caption, image_url)
    
    def _save_temp_image(self, image_data: BytesIO) -> Optional[str]:
        """
        Save image data to a temporary file.
        
        Args:
            image_data: BytesIO containing image bytes
        
        Returns:
            Path to temporary file, or None if failed
        """
        try:
            # Create temporary file
            fd, temp_path = tempfile.mkstemp(suffix='.png')
            
            # Write image data
            with os.fdopen(fd, 'wb') as f:
                f.write(image_data.read())
            
            # Track for cleanup
            self.temp_files.append(temp_path)
            
            return temp_path
            
        except Exception as e:
            logger.error(f"Error saving temp image: {e}")
            return None
    
    def _add_image_caption(self, caption: str) -> None:
        """
        Add a caption below an image.
        
        Args:
            caption: Caption text
        """
        caption_para = self.doc.add_paragraph()
        caption_run = caption_para.add_run(caption)
        
        caption_run.font.name = DocumentStyles.CAPTION_FONT
        caption_run.font.size = DocumentStyles.CAPTION_SIZE
        caption_run.font.italic = True
        caption_run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
        
        caption_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption_para.paragraph_format.space_after = Pt(18)
    
    def _add_image_placeholder(self, caption: str, url: str) -> None:
        """
        Add a placeholder when image cannot be loaded.
        
        Args:
            caption: Image caption
            url: Original image URL
        """
        placeholder = self.doc.add_paragraph()
        placeholder_run = placeholder.add_run(f"[Image could not be loaded: {caption}]")
        
        placeholder_run.font.italic = True
        placeholder_run.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
        
        placeholder.alignment = WD_ALIGN_PARAGRAPH.CENTER
        placeholder.paragraph_format.space_after = Pt(12)
        
        logger.warning(f"Image placeholder added for: {url[:60]}...")
    
    def _cleanup_temp_files(self) -> None:
        """Remove all temporary files created during generation."""
        for temp_path in self.temp_files:
            try:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            except Exception as e:
                logger.warning(f"Could not delete temp file {temp_path}: {e}")
        
        self.temp_files.clear()


def generate_document(document_structure: DocumentStructure) -> BytesIO:
    """
    Convenience function to generate a document.
    
    Args:
        document_structure: Organized document content
    
    Returns:
        BytesIO containing the Word document
    """
    generator = DocumentGenerator(document_structure)
    return generator.generate()
