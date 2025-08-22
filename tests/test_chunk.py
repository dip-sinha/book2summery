"""
Tests for text chunking module.
"""

import pytest
from src.chunk import TextChunker


class TestTextChunker:
    """Test text chunking functionality."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.chunker = TextChunker(target_size=100, overlap=20)
    
    def test_simple_chunking(self):
        """Test basic text chunking."""
        text = "First paragraph.\n\nSecond paragraph.\n\nThird paragraph."
        chunks = self.chunker.chunk(text)
        
        assert len(chunks) > 0
        assert all(isinstance(chunk, str) for chunk in chunks)
    
    def test_split_paragraphs(self):
        """Test paragraph splitting."""
        text = "Para 1.\n\nPara 2.\n\nPara 3."
        paragraphs = self.chunker._split_paragraphs(text)
        
        assert len(paragraphs) == 3
        assert "Para 1." in paragraphs[0]
        assert "Para 2." in paragraphs[1]
        assert "Para 3." in paragraphs[2]
    
    def test_filter_short_paragraphs(self):
        """Test filtering of very short paragraphs."""
        text = "A.\n\nThis is a proper paragraph with enough content.\n\nB."
        paragraphs = self.chunker._split_paragraphs(text)
        
        # Should filter out "A." and "B." (too short)
        assert len(paragraphs) == 1
        assert "proper paragraph" in paragraphs[0]
    
    def test_large_paragraph_splitting(self):
        """Test splitting of oversized paragraphs."""
        # Create a very long paragraph
        long_text = "This is a sentence. " * 50  # Much larger than target_size
        
        chunks = self.chunker._split_large_paragraph(long_text)
        
        assert len(chunks) > 1
        assert all(len(chunk) <= self.chunker.max_chunk_size for chunk in chunks)
    
    def test_overlap_addition(self):
        """Test overlap between chunks."""
        chunks = ["First chunk content", "Second chunk content"]
        overlapped = self.chunker._add_overlap(chunks)
        
        assert len(overlapped) == 2
        assert overlapped[0] == chunks[0]  # First chunk unchanged
        # Second chunk should have overlap from first
        assert len(overlapped[1]) > len(chunks[1])
    
    def test_get_overlap_text(self):
        """Test overlap text extraction."""
        text = "First sentence. Second sentence. Third sentence."
        overlap = self.chunker._get_overlap_text(text, 25)
        
        assert len(overlap) <= 25
        assert overlap  # Should not be empty
    
    def test_chunk_validation(self):
        """Test chunk validation and filtering."""
        chunks = ["", "tiny", "This is a proper chunk with sufficient content"]
        valid_chunks = self.chunker._validate_chunks(chunks)
        
        # Should filter out empty and tiny chunks
        assert len(valid_chunks) == 1
        assert "proper chunk" in valid_chunks[0]
    
    def test_chunk_info(self):
        """Test chunk information gathering."""
        chunks = ["First chunk", "Second chunk"]
        info = self.chunker.get_chunk_info(chunks)
        
        assert info['count'] == 2
        assert info['total_chars'] > 0
        assert info['avg_chars'] > 0
        assert info['total_words'] > 0
        assert 'size_distribution' in info
    
    def test_empty_chunk_info(self):
        """Test chunk info with empty input."""
        info = self.chunker.get_chunk_info([])
        assert info['count'] == 0
    
    def test_estimate_tokens(self):
        """Test token estimation."""
        text = "This is a test sentence."
        tokens = self.chunker.estimate_tokens(text)
        
        assert tokens > 0
        assert isinstance(tokens, int)
    
    def test_context_window_chunking(self):
        """Test chunking for specific context window size."""
        text = "Word " * 1000  # Large text
        max_tokens = 100
        
        chunks = self.chunker.chunk_for_context_window(text, max_tokens)
        
        # All chunks should fit within token limit
        for chunk in chunks:
            estimated_tokens = self.chunker.estimate_tokens(chunk)
            assert estimated_tokens <= max_tokens
    
    def test_size_distribution(self):
        """Test chunk size distribution calculation."""
        sizes = [50, 90, 100, 110, 150]  # target_size = 100
        distribution = self.chunker._get_size_distribution(sizes)
        
        assert 'small' in distribution
        assert 'medium' in distribution
        assert 'large' in distribution
        assert sum(distribution.values()) == len(sizes) 