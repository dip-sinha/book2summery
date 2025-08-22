"""
Text cleaning and normalization module.
"""

import logging
import re
from typing import List, Set

logger = logging.getLogger(__name__)


class TextCleaner:
    """Text cleaning and normalization."""
    
    def __init__(self):
        # Common header/footer patterns
        self.header_footer_patterns = [
            r'^\d+$',  # Page numbers
            r'^Page \d+',  # "Page N"
            r'^\d+\s*of\s*\d+$',  # "N of M"
            r'^Chapter \d+$',  # Standalone chapter numbers
            r'^©.*$',  # Copyright lines
            r'^All rights reserved.*$',
            r'^www\.[^\s]+$',  # URLs
            r'^https?://[^\s]+$',
            r'^[A-Z\s]{10,}$',  # ALL CAPS headers
        ]
        
        # Compile patterns for efficiency
        self.compiled_patterns = [re.compile(p, re.IGNORECASE) for p in self.header_footer_patterns]
    
    def clean(self, text: str, metadata: dict = None) -> str:
        """
        Clean and normalize text.
        
        Args:
            text: Raw extracted text
            metadata: Document metadata for format-specific cleaning
            
        Returns:
            Cleaned text
        """
        logger.info(f"Cleaning text ({len(text):,} chars)")
        
        # Apply cleaning steps in order
        text = self._fix_hyphenation(text)
        text = self._remove_headers_footers(text)
        text = self._normalize_whitespace(text)
        text = self._fix_paragraphs(text)
        text = self._remove_artifacts(text)
        
        logger.info(f"Cleaned text ({len(text):,} chars, {len(text.split()):,} words)")
        
        return text
    
    def _fix_hyphenation(self, text: str) -> str:
        """Fix line-break hyphenation."""
        # Fix hyphenated words split across lines
        # Pattern: word- \n word -> word word
        text = re.sub(r'(\w)-\s*\n\s*(\w)', r'\1\2', text)
        
        # Pattern: word-\nword -> wordword (when it's clearly one word)
        text = re.sub(r'(\w)-\n([a-z])', r'\1\2', text)
        
        return text
    
    def _remove_headers_footers(self, text: str) -> str:
        """Remove headers, footers, and page numbers."""
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            
            # Skip empty lines
            if not line:
                cleaned_lines.append('')
                continue
            
            # Check against header/footer patterns
            is_header_footer = False
            for pattern in self.compiled_patterns:
                if pattern.match(line):
                    is_header_footer = True
                    break
            
            # Additional heuristics
            if not is_header_footer:
                # Very short lines at start/end of pages (likely headers/footers)
                if len(line) < 5 and line.isdigit():
                    is_header_footer = True
                # Lines with only punctuation/symbols
                elif re.match(r'^[^\w\s]*$', line):
                    is_header_footer = True
                # Repeated characters (decorative lines)
                elif len(set(line.replace(' ', ''))) <= 2 and len(line) > 10:
                    is_header_footer = True
            
            if not is_header_footer:
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    def _normalize_whitespace(self, text: str) -> str:
        """Normalize whitespace and special characters."""
        # Replace multiple spaces with single space
        text = re.sub(r'[ \t]+', ' ', text)
        
        # Replace multiple newlines with double newline (paragraph break)
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
        
        # Fix common Unicode issues
        text = text.replace('\u00a0', ' ')  # Non-breaking space
        text = text.replace('\u2018', "'")  # Left single quote
        text = text.replace('\u2019', "'")  # Right single quote
        text = text.replace('\u201c', '"')  # Left double quote
        text = text.replace('\u201d', '"')  # Right double quote
        text = text.replace('\u2013', '-')  # En dash
        text = text.replace('\u2014', '--')  # Em dash
        text = text.replace('\u2026', '...')  # Ellipsis
        
        # Remove control characters except newlines and tabs
        text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\t')
        
        return text
    
    def _fix_paragraphs(self, text: str) -> str:
        """Improve paragraph structure."""
        lines = text.split('\n')
        paragraphs = []
        current_para = []
        
        for line in lines:
            line = line.strip()
            
            if not line:
                # Empty line - end current paragraph
                if current_para:
                    paragraphs.append(' '.join(current_para))
                    current_para = []
                continue
            
            # Check if this line starts a new paragraph
            starts_new_para = (
                # Starts with capital and previous line ended with sentence
                (line[0].isupper() and current_para and 
                 current_para[-1].rstrip()[-1:] in '.!?') or
                # Obvious paragraph starters
                line.startswith(('Chapter ', 'Section ', '1.', '2.', '3.', '4.', '5.',
                               'First,', 'Second,', 'Third,', 'Finally,', 'In conclusion,'))
            )
            
            if starts_new_para and current_para:
                paragraphs.append(' '.join(current_para))
                current_para = [line]
            else:
                current_para.append(line)
        
        # Add final paragraph
        if current_para:
            paragraphs.append(' '.join(current_para))
        
        # Join paragraphs with double newlines
        return '\n\n'.join(p for p in paragraphs if p.strip())
    
    def _remove_artifacts(self, text: str) -> str:
        """Remove common extraction artifacts."""
        # Remove isolated single characters on their own lines
        text = re.sub(r'\n\s*[a-zA-Z]\s*\n', '\n\n', text)
        
        # Remove lines with only numbers and spaces
        text = re.sub(r'\n\s*[\d\s]+\s*\n', '\n\n', text)
        
        # Remove repeated punctuation
        text = re.sub(r'[.]{4,}', '...', text)
        text = re.sub(r'[-]{3,}', '--', text)
        
        # Fix spacing around punctuation
        text = re.sub(r'\s+([,.;:!?])', r'\1', text)
        text = re.sub(r'([.!?])\s*([A-Z])', r'\1 \2', text)
        
        # Remove excessive newlines
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        return text.strip()
    
    def get_cleaning_stats(self, original: str, cleaned: str) -> dict:
        """Get statistics about the cleaning process."""
        original_lines = len(original.split('\n'))
        cleaned_lines = len(cleaned.split('\n'))
        
        original_words = len(original.split())
        cleaned_words = len(cleaned.split())
        
        return {
            'original_chars': len(original),
            'cleaned_chars': len(cleaned),
            'chars_removed': len(original) - len(cleaned),
            'chars_reduction_pct': ((len(original) - len(cleaned)) / len(original)) * 100,
            'original_lines': original_lines,
            'cleaned_lines': cleaned_lines,
            'lines_removed': original_lines - cleaned_lines,
            'original_words': original_words,
            'cleaned_words': cleaned_words,
            'words_removed': original_words - cleaned_words
        }
    
    def validate_cleaning(self, text: str) -> List[str]:
        """Validate cleaned text and return warnings."""
        warnings = []
        
        if len(text) < 1000:
            warnings.append("Text is very short after cleaning")
        
        words = text.split()
        if len(words) < 200:
            warnings.append("Very few words remaining after cleaning")
        
        # Check for excessive repetition
        unique_words = set(words)
        if len(unique_words) / len(words) < 0.3:
            warnings.append("High word repetition - possible extraction artifact")
        
        # Check for proper sentence structure
        sentences = re.split(r'[.!?]+', text)
        valid_sentences = [s for s in sentences if len(s.strip().split()) >= 3]
        
        if len(valid_sentences) / len(sentences) < 0.5:
            warnings.append("Many short/incomplete sentences - check extraction quality")
        
        return warnings 