"""
Document ingestion module for PDF, EPUB, and TXT files.
"""

import logging
import re
from pathlib import Path
from typing import Optional, Tuple

import ebooklib
import fitz  # PyMuPDF
from ebooklib import epub
from pdfminer.high_level import extract_text as pdfminer_extract_text

logger = logging.getLogger(__name__)


class DocumentIngester:
    """Document ingestion for multiple formats."""
    
    def __init__(self):
        self.supported_formats = {'.pdf', '.epub', '.txt', '.md'}
    
    def ingest(self, filepath: Path) -> Tuple[str, dict]:
        """
        Ingest document and return text with metadata.
        
        Args:
            filepath: Path to document file
            
        Returns:
            Tuple of (extracted_text, metadata)
        """
        filepath = Path(filepath)
        
        if not filepath.exists():
            raise FileNotFoundError(f"File not found: {filepath}")
        
        suffix = filepath.suffix.lower()
        
        if suffix not in self.supported_formats:
            raise ValueError(f"Unsupported format: {suffix}")
        
        logger.info(f"Ingesting {suffix} file: {filepath.name}")
        
        if suffix == '.pdf':
            return self._ingest_pdf(filepath)
        elif suffix == '.epub':
            return self._ingest_epub(filepath)
        elif suffix in {'.txt', '.md'}:
            return self._ingest_text(filepath)
        else:
            raise ValueError(f"Handler not implemented for: {suffix}")
    
    def _ingest_pdf(self, filepath: Path) -> Tuple[str, dict]:
        """Extract text from PDF using PyMuPDF with fallback to pdfminer."""
        metadata = {
            'format': 'pdf',
            'filename': filepath.name,
            'file_size': filepath.stat().st_size
        }
        
        try:
            # Try PyMuPDF first (faster)
            doc = fitz.open(str(filepath))
            
            pages = []
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                text = page.get_text()
                
                # Skip pages with minimal text (likely images/covers)
                if len(text.strip()) > 50:
                    pages.append(text)
            
            doc.close()
            
            raw_text = '\n\n'.join(pages)
            metadata['pages'] = len(pages)
            metadata['extraction_method'] = 'pymupdf'
            
            logger.info(f"Extracted {len(raw_text):,} chars from {len(pages)} pages")
            
        except Exception as e:
            logger.warning(f"PyMuPDF failed ({e}), trying pdfminer...")
            
            try:
                # Fallback to pdfminer
                raw_text = pdfminer_extract_text(str(filepath))
                metadata['extraction_method'] = 'pdfminer'
                
                logger.info(f"Extracted {len(raw_text):,} chars with pdfminer")
                
            except Exception as e2:
                raise RuntimeError(f"Both PDF extractors failed: {e}, {e2}")
        
        if not raw_text.strip():
            raise ValueError("No text extracted from PDF")
        
        return raw_text, metadata
    
    def _ingest_epub(self, filepath: Path) -> Tuple[str, dict]:
        """Extract text from EPUB."""
        metadata = {
            'format': 'epub',
            'filename': filepath.name,
            'file_size': filepath.stat().st_size
        }
        
        try:
            book = epub.read_epub(str(filepath))
            
            # Extract metadata
            if book.get_metadata('DC', 'title'):
                metadata['title'] = book.get_metadata('DC', 'title')[0][0]
            if book.get_metadata('DC', 'creator'):
                metadata['author'] = book.get_metadata('DC', 'creator')[0][0]
            
            # Extract text from spine items
            chapters = []
            for item in book.get_items():
                if item.get_type() == ebooklib.ITEM_DOCUMENT:
                    # Parse HTML content
                    content = item.get_content().decode('utf-8')
                    text = self._extract_text_from_html(content)
                    
                    if text.strip():
                        chapters.append(text)
            
            raw_text = '\n\n'.join(chapters)
            metadata['chapters'] = len(chapters)
            
            logger.info(f"Extracted {len(raw_text):,} chars from {len(chapters)} chapters")
            
        except Exception as e:
            raise RuntimeError(f"Failed to extract EPUB: {e}")
        
        if not raw_text.strip():
            raise ValueError("No text extracted from EPUB")
        
        return raw_text, metadata
    
    def _ingest_text(self, filepath: Path) -> Tuple[str, dict]:
        """Load plain text file."""
        metadata = {
            'format': 'text',
            'filename': filepath.name,
            'file_size': filepath.stat().st_size
        }
        
        try:
            # Try UTF-8 first
            with open(filepath, 'r', encoding='utf-8') as f:
                text = f.read()
        except UnicodeDecodeError:
            try:
                # Fallback to latin-1
                with open(filepath, 'r', encoding='latin-1') as f:
                    text = f.read()
                metadata['encoding'] = 'latin-1'
            except Exception as e:
                raise RuntimeError(f"Failed to read text file: {e}")
        else:
            metadata['encoding'] = 'utf-8'
        
        logger.info(f"Loaded {len(text):,} chars from text file")
        
        if not text.strip():
            raise ValueError("Text file is empty")
        
        return text, metadata
    
    def _extract_text_from_html(self, html_content: str) -> str:
        """Extract plain text from HTML content."""
        import re
        from html import unescape
        
        # Remove script and style elements
        html_content = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
        html_content = re.sub(r'<style[^>]*>.*?</style>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
        
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', ' ', html_content)
        
        # Unescape HTML entities
        text = unescape(text)
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'\n\s*\n', '\n\n', text)
        
        return text.strip()
    
    def get_document_info(self, filepath: Path) -> dict:
        """Get basic document information without full extraction."""
        filepath = Path(filepath)
        
        info = {
            'filename': filepath.name,
            'format': filepath.suffix.lower().lstrip('.'),
            'file_size': filepath.stat().st_size,
            'exists': filepath.exists()
        }
        
        if filepath.suffix.lower() == '.pdf':
            try:
                doc = fitz.open(str(filepath))
                info['pages'] = len(doc)
                if doc.metadata:
                    info['title'] = doc.metadata.get('title', '')
                    info['author'] = doc.metadata.get('author', '')
                doc.close()
            except Exception:
                info['pages'] = 'unknown'
        
        elif filepath.suffix.lower() == '.epub':
            try:
                book = epub.read_epub(str(filepath))
                if book.get_metadata('DC', 'title'):
                    info['title'] = book.get_metadata('DC', 'title')[0][0]
                if book.get_metadata('DC', 'creator'):
                    info['author'] = book.get_metadata('DC', 'creator')[0][0]
            except Exception:
                pass
        
        return info 