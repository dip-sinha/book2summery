"""
Tests for document ingestion module.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch

from src.ingest import DocumentIngester


class TestDocumentIngester:
    """Test document ingestion functionality."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.ingester = DocumentIngester()
    
    def test_supported_formats(self):
        """Test supported format detection."""
        assert '.pdf' in self.ingester.supported_formats
        assert '.epub' in self.ingester.supported_formats
        assert '.txt' in self.ingester.supported_formats
        assert '.md' in self.ingester.supported_formats
    
    def test_ingest_nonexistent_file(self):
        """Test error handling for nonexistent files."""
        with pytest.raises(FileNotFoundError):
            self.ingester.ingest(Path("nonexistent.pdf"))
    
    def test_ingest_unsupported_format(self, tmp_path):
        """Test error handling for unsupported file formats."""
        test_file = tmp_path / "test.docx"
        test_file.write_text("test content")
        
        with pytest.raises(ValueError, match="Unsupported format"):
            self.ingester.ingest(test_file)
    
    def test_ingest_text_file(self, tmp_path):
        """Test text file ingestion."""
        content = "This is a test document with some content."
        test_file = tmp_path / "test.txt"
        test_file.write_text(content, encoding='utf-8')
        
        text, metadata = self.ingester.ingest(test_file)
        
        assert text == content
        assert metadata['format'] == 'text'
        assert metadata['filename'] == 'test.txt'
        assert metadata['encoding'] == 'utf-8'
        assert metadata['file_size'] > 0
    
    def test_ingest_text_file_latin1(self, tmp_path):
        """Test text file ingestion with latin-1 encoding."""
        content = "Test with special chars: café"
        test_file = tmp_path / "test_latin1.txt"
        test_file.write_bytes(content.encode('latin-1'))
        
        text, metadata = self.ingester.ingest(test_file)
        
        assert content in text
        assert metadata['encoding'] == 'latin-1'
    
    def test_ingest_empty_text_file(self, tmp_path):
        """Test error handling for empty text files."""
        test_file = tmp_path / "empty.txt"
        test_file.write_text("")
        
        with pytest.raises(ValueError, match="Text file is empty"):
            self.ingester.ingest(test_file)
    
    @patch('src.ingest.fitz')
    def test_pdf_extraction_success(self, mock_fitz, tmp_path):
        """Test successful PDF extraction with PyMuPDF."""
        # Mock PyMuPDF
        mock_doc = Mock()
        mock_page = Mock()
        mock_page.get_text.return_value = "Page content"
        mock_doc.load_page.return_value = mock_page
        mock_doc.__len__.return_value = 1
        mock_fitz.open.return_value = mock_doc
        
        # Create dummy PDF file
        test_file = tmp_path / "test.pdf"
        test_file.write_bytes(b"dummy pdf content")
        
        text, metadata = self.ingester.ingest(test_file)
        
        assert text == "Page content"
        assert metadata['format'] == 'pdf'
        assert metadata['extraction_method'] == 'pymupdf'
        assert metadata['pages'] == 1
    
    @patch('src.ingest.pdfminer_extract_text')
    @patch('src.ingest.fitz')
    def test_pdf_extraction_fallback(self, mock_fitz, mock_pdfminer, tmp_path):
        """Test PDF extraction fallback to pdfminer."""
        # Mock PyMuPDF failure
        mock_fitz.open.side_effect = Exception("PyMuPDF failed")
        
        # Mock pdfminer success
        mock_pdfminer.return_value = "Content from pdfminer"
        
        # Create dummy PDF file
        test_file = tmp_path / "test.pdf"
        test_file.write_bytes(b"dummy pdf content")
        
        text, metadata = self.ingester.ingest(test_file)
        
        assert text == "Content from pdfminer"
        assert metadata['extraction_method'] == 'pdfminer'
    
    def test_extract_text_from_html(self):
        """Test HTML text extraction."""
        html = """
        <html>
        <head><title>Test</title></head>
        <body>
            <script>var x = 1;</script>
            <style>body { color: red; }</style>
            <p>This is a <strong>test</strong> paragraph.</p>
            <p>Another &quot;paragraph&quot; with entities.</p>
        </body>
        </html>
        """
        
        extracted = self.ingester._extract_text_from_html(html)
        
        assert "Test" in extracted
        assert "This is a test paragraph." in extracted
        assert 'Another "paragraph" with entities.' in extracted
        assert "var x = 1;" not in extracted  # Script removed
        assert "color: red;" not in extracted  # Style removed
    
    def test_get_document_info_text(self, tmp_path):
        """Test document info for text files."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")
        
        info = self.ingester.get_document_info(test_file)
        
        assert info['filename'] == 'test.txt'
        assert info['format'] == 'txt'
        assert info['file_size'] > 0
        assert info['exists'] is True
    
    def test_get_document_info_nonexistent(self):
        """Test document info for nonexistent files."""
        info = self.ingester.get_document_info(Path("nonexistent.pdf"))
        
        assert info['exists'] is False 