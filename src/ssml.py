"""
SSML generation module for speech synthesis.
"""

import logging
import re
from typing import List, Optional

from lxml import etree

logger = logging.getLogger(__name__)


class SSMLGenerator:
    """Generate SSML markup for speech synthesis."""
    
    def __init__(
        self,
        paragraph_break: str = "400ms",
        section_break: str = "800ms",
        emphasis_limit: int = 5,
        default_rate: str = "medium",
        default_pitch: str = "medium"
    ):
        """
        Initialize SSML generator.
        
        Args:
            paragraph_break: Break time between paragraphs
            section_break: Break time between sections
            emphasis_limit: Maximum emphasis tags per section
            default_rate: Default speech rate
            default_pitch: Default speech pitch
        """
        self.paragraph_break = paragraph_break
        self.section_break = section_break
        self.emphasis_limit = emphasis_limit
        self.default_rate = default_rate
        self.default_pitch = default_pitch
    
    def generate_ssml(self, text: str) -> str:
        """
        Convert narration text to SSML.
        
        Args:
            text: Narration text
            
        Returns:
            SSML markup string
        """
        logger.info(f"Generating SSML from {len(text):,} chars")
        
        # Detect sections
        sections = self._split_into_sections(text)
        logger.info(f"Found {len(sections)} sections")
        
        # Generate SSML for each section
        ssml_sections = []
        for i, section in enumerate(sections):
            ssml_section = self._process_section(section, i)
            ssml_sections.append(ssml_section)
        
        # Combine sections
        ssml_body = f'<break time="{self.section_break}"/>'.join(ssml_sections)
        
        # Wrap in speak tag
        ssml = f'<speak>{ssml_body}</speak>'
        
        # Validate SSML
        self._validate_ssml(ssml)
        
        logger.info("SSML generation complete")
        return ssml
    
    def _split_into_sections(self, text: str) -> List[str]:
        """Split text into sections based on headers or takeaways."""
        # Look for section patterns
        section_patterns = [
            r'\n\s*(?:##?\s+[^\n]+)\n',  # Markdown headers
            r'\n\s*(?:[A-Z][^.!?]*:)\s*\n',  # Title-like lines
            r'\n\s*(?:Takeaway:.*?)\n',  # Takeaway markers
        ]
        
        # Try to find natural section breaks
        sections = []
        current_section = []
        
        paragraphs = re.split(r'\n\s*\n', text)
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            # Check if this paragraph starts a new section
            is_section_break = (
                # Starts with what looks like a title
                (len(para.split('\n')[0]) < 80 and 
                 not para.split('\n')[0].endswith('.')) or
                # Contains "Takeaway:" from previous section
                'Takeaway:' in para
            )
            
            if is_section_break and current_section:
                # End current section
                sections.append('\n\n'.join(current_section))
                current_section = [para]
            else:
                current_section.append(para)
        
        # Add final section
        if current_section:
            sections.append('\n\n'.join(current_section))
        
        # If no natural sections found, split by length
        if len(sections) <= 1:
            sections = self._split_by_length(text)
        
        return sections
    
    def _split_by_length(self, text: str, target_length: int = 2000) -> List[str]:
        """Split text by length when no natural sections found."""
        paragraphs = re.split(r'\n\s*\n', text)
        
        sections = []
        current_section = []
        current_length = 0
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            para_length = len(para)
            
            if current_length + para_length > target_length and current_section:
                sections.append('\n\n'.join(current_section))
                current_section = [para]
                current_length = para_length
            else:
                current_section.append(para)
                current_length += para_length + 2
        
        if current_section:
            sections.append('\n\n'.join(current_section))
        
        return sections
    
    def _process_section(self, section: str, section_index: int) -> str:
        """Process a single section into SSML."""
        # Split into paragraphs
        paragraphs = re.split(r'\n\s*\n', section)
        
        ssml_paragraphs = []
        emphasis_count = 0
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            # Process paragraph
            ssml_para, emphasis_used = self._process_paragraph(
                para, 
                emphasis_count, 
                self.emphasis_limit
            )
            emphasis_count += emphasis_used
            
            ssml_paragraphs.append(ssml_para)
        
        # Join paragraphs with breaks
        section_ssml = f'<break time="{self.paragraph_break}"/>'.join(ssml_paragraphs)
        
        return section_ssml
    
    def _process_paragraph(self, paragraph: str, current_emphasis: int, max_emphasis: int) -> tuple[str, int]:
        """Process a single paragraph into SSML."""
        text = paragraph
        emphasis_used = 0
        
        # Clean up the text first
        text = self._clean_text_for_ssml(text)
        
        # Add emphasis to key phrases (if under limit)
        if current_emphasis < max_emphasis:
            text, emphasis_added = self._add_emphasis(text, max_emphasis - current_emphasis)
            emphasis_used += emphasis_added
        
        # Add prosody to special phrases
        text = self._add_prosody(text)
        
        # Wrap in paragraph tag
        ssml_para = f'<p>{text}</p>'
        
        return ssml_para, emphasis_used
    
    def _clean_text_for_ssml(self, text: str) -> str:
        """Clean text for SSML compatibility."""
        # Escape XML special characters
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        text = text.replace('"', '&quot;')
        text = text.replace("'", '&apos;')
        
        # Remove or replace problematic characters
        text = re.sub(r'[^\w\s.,!?;:()\-\'\"&]', '', text)
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()
    
    def _add_emphasis(self, text: str, max_emphasis: int) -> tuple[str, int]:
        """Add emphasis tags to key phrases."""
        if max_emphasis <= 0:
            return text, 0
        
        # Patterns for emphasis
        emphasis_patterns = [
            r'\b(?:important|crucial|essential|key|vital|critical)\b',
            r'\b(?:remember|note|consider|realize|understand)\b',
            r'\b(?:however|nevertheless|therefore|consequently)\b',
            r'\bTakeaway:\s*([^.!?]+[.!?])',  # Takeaway sentences
        ]
        
        emphasis_count = 0
        
        for pattern in emphasis_patterns:
            if emphasis_count >= max_emphasis:
                break
            
            matches = list(re.finditer(pattern, text, re.IGNORECASE))
            
            for match in matches[:max_emphasis - emphasis_count]:
                # Wrap match in emphasis tag
                original = match.group(0)
                emphasized = f'<emphasis level="moderate">{original}</emphasis>'
                text = text.replace(original, emphasized, 1)
                emphasis_count += 1
        
        return text, emphasis_count
    
    def _add_prosody(self, text: str) -> str:
        """Add prosody tags for reflective or important phrases."""
        # Patterns for slower, more thoughtful speech
        prosody_patterns = [
            r'(In conclusion[^.!?]*[.!?])',
            r'(This means[^.!?]*[.!?])',
            r'(Consider this[^.!?]*[.!?])',
            r'(Takeaway:[^.!?]*[.!?])',
        ]
        
        for pattern in prosody_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            
            for match in matches:
                original = match.group(1)
                with_prosody = f'<prosody rate="90%" pitch="+1st">{original}</prosody>'
                text = text.replace(original, with_prosody, 1)
        
        return text
    
    def _validate_ssml(self, ssml: str) -> None:
        """Validate SSML markup."""
        try:
            # Parse with lxml
            parser = etree.XMLParser(recover=False)
            etree.fromstring(ssml.encode('utf-8'), parser)
            logger.info("SSML validation passed")
            
        except etree.XMLSyntaxError as e:
            logger.error(f"SSML validation failed: {e}")
            raise ValueError(f"Invalid SSML markup: {e}")
    
    def save_ssml(self, ssml: str, filepath: str) -> None:
        """Save SSML to file with pretty formatting."""
        try:
            # Parse and reformat
            parser = etree.XMLParser(recover=False, strip_cdata=False)
            root = etree.fromstring(ssml.encode('utf-8'), parser)
            
            # Pretty print
            etree.indent(root, space="  ")
            formatted_ssml = etree.tostring(
                root, 
                encoding='unicode',
                pretty_print=True,
                xml_declaration=True
            )
            
            # Add SSML declaration
            if not formatted_ssml.startswith('<?xml'):
                formatted_ssml = '<?xml version="1.0" encoding="UTF-8"?>\n' + formatted_ssml
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(formatted_ssml)
            
            logger.info(f"Saved SSML to {filepath}")
            
        except Exception as e:
            # Fallback to simple save
            logger.warning(f"Pretty formatting failed ({e}), saving as-is")
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(ssml)
    
    def get_ssml_stats(self, ssml: str) -> dict:
        """Get statistics about the SSML."""
        try:
            root = etree.fromstring(ssml.encode('utf-8'))
            
            stats = {
                'total_chars': len(ssml),
                'paragraph_count': len(root.xpath('//p')),
                'emphasis_count': len(root.xpath('//emphasis')),
                'prosody_count': len(root.xpath('//prosody')),
                'break_count': len(root.xpath('//break')),
            }
            
            # Estimate speaking time (rough)
            text_content = etree.tostring(root, method='text', encoding='unicode')
            word_count = len(text_content.split())
            stats['estimated_duration_minutes'] = word_count / 140  # 140 WPM average
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to analyze SSML: {e}")
            return {'error': str(e)}
    
    def preview_ssml(self, ssml: str, max_length: int = 500) -> str:
        """Generate a preview of the SSML content."""
        try:
            root = etree.fromstring(ssml.encode('utf-8'))
            text_content = etree.tostring(root, method='text', encoding='unicode')
            
            if len(text_content) <= max_length:
                return text_content
            
            return text_content[:max_length-3] + "..."
            
        except Exception as e:
            return f"Preview error: {e}" 