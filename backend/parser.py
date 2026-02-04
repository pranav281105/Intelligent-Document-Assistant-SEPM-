"""
parser.py - Content Organization Module

This module organizes raw extracted content into structured sections
suitable for academic documentation.

Sections:
- Introduction / Overview
- Problem Statement
- Architecture
- Workflow / Implementation
- Tech Stack
- Conclusion

The parser intelligently groups content based on heading keywords.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum

from extractor import ContentNode, ContentType
from utils import setup_logger, clean_text

# Initialize logger
logger = setup_logger(__name__)


# ============================================
# Section Definitions
# ============================================

class SectionType(Enum):
    """Predefined academic document sections."""
    TITLE = "title"
    INTRODUCTION = "introduction"
    PROBLEM_STATEMENT = "problem_statement"
    OBJECTIVES = "objectives"
    ARCHITECTURE = "architecture"
    WORKFLOW = "workflow"
    TECH_STACK = "tech_stack"
    IMPLEMENTATION = "implementation"
    FEATURES = "features"
    CONCLUSION = "conclusion"
    REFERENCES = "references"
    MISCELLANEOUS = "miscellaneous"


# Keywords that map to each section type
SECTION_KEYWORDS: Dict[SectionType, List[str]] = {
    SectionType.INTRODUCTION: [
        'introduction', 'overview', 'about', 'summary', 'what is',
        'getting started', 'welcome'
    ],
    SectionType.PROBLEM_STATEMENT: [
        'problem', 'challenge', 'issue', 'motivation', 'why',
        'background', 'context'
    ],
    SectionType.OBJECTIVES: [
        'objective', 'goal', 'aim', 'purpose', 'scope'
    ],
    SectionType.ARCHITECTURE: [
        'architecture', 'design', 'structure', 'system design',
        'component', 'diagram', 'overview diagram', 'high-level'
    ],
    SectionType.WORKFLOW: [
        'workflow', 'flow', 'process', 'pipeline', 'sequence',
        'how it works', 'data flow'
    ],
    SectionType.TECH_STACK: [
        'technology', 'tech stack', 'stack', 'tools', 'framework',
        'dependencies', 'requirements', 'built with'
    ],
    SectionType.IMPLEMENTATION: [
        'implementation', 'code', 'development', 'setup', 'installation',
        'configuration', 'usage', 'api', 'endpoint'
    ],
    SectionType.FEATURES: [
        'feature', 'functionality', 'capability', 'what it does',
        'key features', 'highlights'
    ],
    SectionType.CONCLUSION: [
        'conclusion', 'summary', 'final', 'future', 'next steps',
        'roadmap', 'closing'
    ],
    SectionType.REFERENCES: [
        'reference', 'source', 'link', 'resource', 'citation',
        'bibliography', 'credit'
    ]
}


@dataclass
class Section:
    """
    Represents a document section with its content.
    
    Attributes:
        section_type: Type of section
        title: Section heading
        content: List of content nodes belonging to this section
    """
    section_type: SectionType
    title: str
    content: List[ContentNode] = field(default_factory=list)


@dataclass
class DocumentStructure:
    """
    Represents the complete organized document.
    
    Attributes:
        document_title: Main title of the document
        sections: List of organized sections
        image_count: Total number of images in the document
    """
    document_title: str = "Untitled Document"
    sections: List[Section] = field(default_factory=list)
    image_count: int = 0


# ============================================
# Content Parser Class
# ============================================

class ContentParser:
    """
    Organizes extracted content nodes into structured sections.
    
    The parser works by:
    1. Identifying the document title (first H1)
    2. Creating sections based on H2/H3 headings
    3. Grouping content under appropriate sections
    4. Tracking image positions for captioning
    """
    
    def __init__(self, nodes: List[ContentNode]):
        """
        Initialize the parser with extracted content nodes.
        
        Args:
            nodes: List of ContentNode objects from the extractor
        """
        self.nodes = nodes
        self.document = DocumentStructure()
        self.current_section: Optional[Section] = None
        
        logger.info(f"Parser initialized with {len(nodes)} nodes")
    
    def organize_content(self) -> DocumentStructure:
        """
        Organize all content nodes into structured sections.
        
        Returns:
            DocumentStructure with organized content
        """
        if not self.nodes:
            logger.warning("No nodes to organize")
            return self.document
        
        # Initialize with a default section for content before first heading
        self.current_section = Section(
            section_type=SectionType.INTRODUCTION,
            title="Introduction"
        )
        
        image_counter = 0
        
        for node in self.nodes:
            # Handle headings - they may start new sections
            if node.content_type == ContentType.HEADING:
                self._handle_heading(node)
            
            # Handle all other content types
            else:
                if node.content_type == ContentType.IMAGE:
                    image_counter += 1
                    # Add image number for caption generation
                    node.alt_text = node.alt_text or f"Figure {image_counter}"
                
                # Add to current section
                if self.current_section:
                    self.current_section.content.append(node)
        
        # Don't forget the last section
        if self.current_section and self.current_section.content:
            self.document.sections.append(self.current_section)
        
        self.document.image_count = image_counter
        
        # Post-process to remove empty sections
        self._remove_empty_sections()
        
        logger.info(f"Organized into {len(self.document.sections)} sections with {image_counter} images")
        return self.document
    
    def _handle_heading(self, node: ContentNode) -> None:
        """
        Process a heading node.
        
        H1: Sets document title
        H2/H3: Starts a new section
        H4-H6: Added as content within current section
        
        Args:
            node: Heading ContentNode
        """
        heading_text = node.text
        heading_level = node.level
        
        # H1 is typically the document title
        if heading_level == 1:
            self.document.document_title = heading_text
            logger.info(f"Document title set: {heading_text}")
        
        # H2 and H3 start new sections
        elif heading_level in [2, 3]:
            # Save current section if it has content
            if self.current_section and self.current_section.content:
                self.document.sections.append(self.current_section)
            
            # Determine section type based on heading text
            section_type = self._classify_section(heading_text)
            
            # Create new section
            self.current_section = Section(
                section_type=section_type,
                title=heading_text
            )
            
            logger.info(f"New section: {heading_text} -> {section_type.value}")
        
        # H4-H6 are sub-headings, add as content
        else:
            if self.current_section:
                self.current_section.content.append(node)
    
    def _classify_section(self, heading_text: str) -> SectionType:
        """
        Classify a section based on its heading text.
        
        Uses keyword matching to determine the appropriate section type.
        
        Args:
            heading_text: The heading text to classify
        
        Returns:
            Appropriate SectionType
        """
        heading_lower = heading_text.lower()
        
        for section_type, keywords in SECTION_KEYWORDS.items():
            for keyword in keywords:
                if keyword in heading_lower:
                    return section_type
        
        # Default to miscellaneous if no match
        return SectionType.MISCELLANEOUS
    
    def _remove_empty_sections(self) -> None:
        """Remove sections that have no content."""
        self.document.sections = [
            section for section in self.document.sections
            if section.content
        ]
    
    def get_section_summary(self) -> Dict[str, int]:
        """
        Get a summary of content distribution across sections.
        
        Returns:
            Dictionary with section names and content counts
        """
        summary = {}
        for section in self.document.sections:
            summary[section.title] = len(section.content)
        return summary
    
    def get_document_dict(self) -> Dict:
        """
        Convert DocumentStructure to a dictionary.
        
        Returns:
            Dictionary representation of the document
        """
        return {
            "title": self.document.document_title,
            "image_count": self.document.image_count,
            "section_count": len(self.document.sections),
            "sections": [
                {
                    "type": section.section_type.value,
                    "title": section.title,
                    "content_count": len(section.content),
                    "content": [
                        {
                            "type": node.content_type.value,
                            "text": node.text[:100] if node.text else "",
                            "has_items": bool(node.items),
                            "has_image": bool(node.image_url)
                        }
                        for node in section.content
                    ]
                }
                for section in self.document.sections
            ]
        }


def parse_content(nodes: List[ContentNode]) -> DocumentStructure:
    """
    Convenience function to parse content nodes into a document structure.
    
    Args:
        nodes: List of extracted ContentNode objects
    
    Returns:
        Organized DocumentStructure
    """
    parser = ContentParser(nodes)
    return parser.organize_content()
