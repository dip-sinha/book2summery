"""
Book2Summary: Local-only document to narration script pipeline.

A Python package that converts long-form documents (PDF/EPUB/TXT) into 
original 10-15 minute narration scripts using local Ollama LLMs.
"""

__version__ = "0.1.0"
__author__ = "Book2Summary Team"
__email__ = "team@book2summary.dev"

from .pipeline import SummarizationPipeline
from .llm import OllamaClient
from .ingest import DocumentIngester
from .clean import TextCleaner
from .chunk import TextChunker
from .ssml import SSMLGenerator

__all__ = [
    "SummarizationPipeline",
    "OllamaClient", 
    "DocumentIngester",
    "TextCleaner",
    "TextChunker",
    "SSMLGenerator",
] 