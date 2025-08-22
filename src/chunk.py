"""
Intelligent text chunking module with paragraph boundary preservation.
"""

import logging
import re
from typing import List, Tuple

logger = logging.getLogger(__name__)


class TextChunker:
    """Intelligent text chunking that preserves paragraph boundaries."""
    
    def __init__(self, target_size: int = 4500, overlap: int = 200):
        """
        Initialize chunker.
        
        Args:
            target_size: Target chunk size in characters
            overlap: Character overlap between chunks
        """
        self.target_size = target_size
        self.overlap = overlap
        self.min_chunk_size = target_size // 3
        self.max_chunk_size = target_size * 2
    
    def chunk(self, text: str) -> List[str]:
        """
        Split text into chunks while preserving paragraph boundaries.
        
        Args:
            text: Cleaned text to chunk
            
        Returns:
            List of text chunks
        """
        logger.info(f"Chunking text ({len(text):,} chars, target: {self.target_size})")
        
        # Split into paragraphs first
        paragraphs = self._split_paragraphs(text)
        logger.info(f"Found {len(paragraphs)} paragraphs")
        
        # Build chunks from paragraphs
        chunks = self._build_chunks(paragraphs)
        
        # Add overlap if requested
        if self.overlap > 0:
            chunks = self._add_overlap(chunks)
        
        # Validate chunks
        chunks = self._validate_chunks(chunks)
        
        logger.info(f"Created {len(chunks)} chunks")
        self._log_chunk_stats(chunks)
        
        return chunks
    
    def _split_paragraphs(self, text: str) -> List[str]:
        """Split text into paragraphs."""
        # Split on double newlines (paragraph breaks)
        paragraphs = re.split(r'\n\s*\n', text)
        
        # Clean and filter paragraphs
        cleaned_paragraphs = []
        for para in paragraphs:
            para = para.strip()
            if para and len(para) > 20:  # Skip very short paragraphs
                cleaned_paragraphs.append(para)
        
        return cleaned_paragraphs
    
    def _build_chunks(self, paragraphs: List[str]) -> List[str]:
        """Build chunks from paragraphs."""
        chunks = []
        current_chunk = []
        current_size = 0
        
        for para in paragraphs:
            para_size = len(para)
            
            # If single paragraph is too large, split it
            if para_size > self.max_chunk_size:
                # Save current chunk if it exists
                if current_chunk:
                    chunks.append('\n\n'.join(current_chunk))
                    current_chunk = []
                    current_size = 0
                
                # Split large paragraph
                sub_chunks = self._split_large_paragraph(para)
                chunks.extend(sub_chunks)
                continue
            
            # Check if adding this paragraph would exceed target size
            if current_size + para_size + 2 > self.target_size and current_chunk:
                # Save current chunk and start new one
                chunks.append('\n\n'.join(current_chunk))
                current_chunk = [para]
                current_size = para_size
            else:
                # Add paragraph to current chunk
                current_chunk.append(para)
                current_size += para_size + 2  # +2 for paragraph separator
        
        # Add final chunk
        if current_chunk:
            chunks.append('\n\n'.join(current_chunk))
        
        return chunks
    
    def _split_large_paragraph(self, paragraph: str) -> List[str]:
        """Split a large paragraph into smaller chunks at sentence boundaries."""
        # Split into sentences
        sentences = re.split(r'(?<=[.!?])\s+', paragraph)
        
        chunks = []
        current_chunk = []
        current_size = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            sentence_size = len(sentence)
            
            # If single sentence is still too large, force split
            if sentence_size > self.target_size:
                if current_chunk:
                    chunks.append(' '.join(current_chunk))
                    current_chunk = []
                    current_size = 0
                
                # Force split long sentence
                words = sentence.split()
                word_chunk = []
                word_size = 0
                
                for word in words:
                    if word_size + len(word) + 1 > self.target_size and word_chunk:
                        chunks.append(' '.join(word_chunk))
                        word_chunk = [word]
                        word_size = len(word)
                    else:
                        word_chunk.append(word)
                        word_size += len(word) + 1
                
                if word_chunk:
                    chunks.append(' '.join(word_chunk))
                continue
            
            # Check if adding this sentence would exceed target
            if current_size + sentence_size + 1 > self.target_size and current_chunk:
                chunks.append(' '.join(current_chunk))
                current_chunk = [sentence]
                current_size = sentence_size
            else:
                current_chunk.append(sentence)
                current_size += sentence_size + 1
        
        # Add final chunk
        if current_chunk:
            chunks.append(' '.join(current_chunk))
        
        return chunks
    
    def _add_overlap(self, chunks: List[str]) -> List[str]:
        """Add overlap between consecutive chunks."""
        if len(chunks) <= 1:
            return chunks
        
        overlapped_chunks = [chunks[0]]  # First chunk unchanged
        
        for i in range(1, len(chunks)):
            prev_chunk = chunks[i-1]
            current_chunk = chunks[i]
            
            # Get overlap text from end of previous chunk
            overlap_text = self._get_overlap_text(prev_chunk, self.overlap)
            
            if overlap_text:
                overlapped_chunk = overlap_text + '\n\n' + current_chunk
            else:
                overlapped_chunk = current_chunk
            
            overlapped_chunks.append(overlapped_chunk)
        
        return overlapped_chunks
    
    def _get_overlap_text(self, text: str, target_overlap: int) -> str:
        """Get overlap text from the end of a chunk."""
        if len(text) <= target_overlap:
            return text
        
        # Try to find a good break point (sentence boundary)
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        # Build overlap from the end
        overlap_sentences = []
        overlap_size = 0
        
        for sentence in reversed(sentences):
            sentence = sentence.strip()
            if not sentence:
                continue
            
            if overlap_size + len(sentence) + 1 <= target_overlap:
                overlap_sentences.insert(0, sentence)
                overlap_size += len(sentence) + 1
            else:
                break
        
        if overlap_sentences:
            return ' '.join(overlap_sentences)
        
        # Fallback: just take the last N characters
        return text[-target_overlap:].strip()
    
    def _validate_chunks(self, chunks: List[str]) -> List[str]:
        """Validate and filter chunks."""
        valid_chunks = []
        
        for i, chunk in enumerate(chunks):
            chunk = chunk.strip()
            
            # Skip empty chunks
            if not chunk:
                logger.warning(f"Skipping empty chunk {i}")
                continue
            
            # Skip chunks that are too small
            if len(chunk) < self.min_chunk_size:
                logger.warning(f"Skipping small chunk {i} ({len(chunk)} chars)")
                continue
            
            # Warn about large chunks
            if len(chunk) > self.max_chunk_size:
                logger.warning(f"Large chunk {i} ({len(chunk)} chars)")
            
            valid_chunks.append(chunk)
        
        return valid_chunks
    
    def _log_chunk_stats(self, chunks: List[str]) -> None:
        """Log statistics about the chunks."""
        if not chunks:
            return
        
        sizes = [len(chunk) for chunk in chunks]
        total_size = sum(sizes)
        avg_size = total_size / len(chunks)
        min_size = min(sizes)
        max_size = max(sizes)
        
        logger.info(f"Chunk stats: {len(chunks)} chunks, "
                   f"avg: {avg_size:.0f}, min: {min_size}, max: {max_size} chars")
    
    def get_chunk_info(self, chunks: List[str]) -> dict:
        """Get detailed information about chunks."""
        if not chunks:
            return {'count': 0}
        
        sizes = [len(chunk) for chunk in chunks]
        word_counts = [len(chunk.split()) for chunk in chunks]
        
        return {
            'count': len(chunks),
            'total_chars': sum(sizes),
            'avg_chars': sum(sizes) / len(chunks),
            'min_chars': min(sizes),
            'max_chars': max(sizes),
            'total_words': sum(word_counts),
            'avg_words': sum(word_counts) / len(chunks),
            'size_distribution': self._get_size_distribution(sizes)
        }
    
    def _get_size_distribution(self, sizes: List[int]) -> dict:
        """Get distribution of chunk sizes."""
        target = self.target_size
        
        small = sum(1 for s in sizes if s < target * 0.7)
        medium = sum(1 for s in sizes if target * 0.7 <= s <= target * 1.3)
        large = sum(1 for s in sizes if s > target * 1.3)
        
        return {
            'small': small,
            'medium': medium,
            'large': large
        }
    
    def estimate_tokens(self, text: str) -> int:
        """Rough estimate of token count (for LLM context planning)."""
        # Rough approximation: 1 token ≈ 3-4 characters
        return len(text) // 3
    
    def chunk_for_context_window(self, text: str, max_tokens: int) -> List[str]:
        """Chunk text to fit within LLM context window."""
        # Convert tokens to approximate characters
        max_chars = max_tokens * 3
        
        # Temporarily adjust target size
        original_target = self.target_size
        self.target_size = min(max_chars, self.target_size)
        
        try:
            chunks = self.chunk(text)
            return chunks
        finally:
            # Restore original target size
            self.target_size = original_target 