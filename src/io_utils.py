"""
File I/O utilities and data validation for Book2Summary.
"""

import json
import logging
import os
import tempfile
import yaml
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field, validator
from rich.console import Console
from rich.logging import RichHandler

# Setup rich logging
console = Console()
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    datefmt="[%X]",
    handlers=[RichHandler(console=console, rich_tracebacks=True)]
)
logger = logging.getLogger(__name__)


class ChunkMap(BaseModel):
    """Schema for individual chunk summaries."""
    ideas: List[str] = Field(..., min_items=3, max_items=10)
    examples: List[str] = Field(..., max_items=5)
    notable_terms: List[str] = Field(..., max_items=10)


class OutlineSection(BaseModel):
    """Schema for outline sections."""
    title: str = Field(..., min_length=5, max_length=100)
    thesis: str = Field(..., min_length=10, max_length=500)
    bullets: List[str] = Field(..., min_items=2, max_items=8)
    takeaway: str = Field(..., min_length=10, max_length=200)


class Outline(BaseModel):
    """Schema for the complete outline."""
    sections: List[OutlineSection] = Field(..., min_items=3, max_items=10)
    recommended_order: List[str] = Field(..., min_items=3, max_items=10)
    
    @validator('recommended_order')
    def validate_order_matches_sections(cls, v, values):
        if 'sections' in values:
            section_titles = [s.title for s in values['sections']]
            if set(v) != set(section_titles):
                raise ValueError("recommended_order must match section titles")
        return v


class Config:
    """Configuration manager."""
    
    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or Path("config.yaml")
        self.data = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            logger.info(f"Loaded configuration from {self.config_path}")
            return config
        except FileNotFoundError:
            logger.warning(f"Config file {self.config_path} not found, using defaults")
            return self._default_config()
        except yaml.YAMLError as e:
            logger.error(f"Error parsing config file: {e}")
            raise
    
    def _default_config(self) -> Dict[str, Any]:
        """Return default configuration."""
        return {
            'llm': {
                'model': 'llama3:8b-instruct',
                'base_url': 'http://localhost:11434',
                'temperature': 0.7,
                'top_p': 0.9,
                'max_tokens': 4096,
                'timeout': 120,
                'retry_attempts': 3,
                'retry_delay': 2
            },
            'processing': {
                'chunk_size_chars': 4500,
                'chunk_overlap': 200,
                'sections_min': 6,
                'sections_max': 10,
                'word_target': 1700,
                'word_max': 1900
            },
            'output': {
                'disclaimer': True,
                'timestamp': True,
                'save_intermediates': True
            },
            'ssml': {
                'default_rate': 'medium',
                'default_pitch': 'medium',
                'emphasis_limit': 5,
                'paragraph_break': '400ms',
                'section_break': '800ms'
            },
            'quality': {
                'min_words': 1300,
                'max_ngram_overlap': 0.15
            }
        }
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """Get configuration value using dot notation."""
        keys = key_path.split('.')
        value = self.data
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def update(self, key_path: str, value: Any) -> None:
        """Update configuration value using dot notation."""
        keys = key_path.split('.')
        data = self.data
        
        for key in keys[:-1]:
            if key not in data:
                data[key] = {}
            data = data[key]
        
        data[keys[-1]] = value


def ensure_dir(path: Union[str, Path]) -> Path:
    """Ensure directory exists, create if needed."""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_json(data: Any, filepath: Union[str, Path], indent: int = 2) -> None:
    """Save data as JSON with pretty formatting."""
    filepath = Path(filepath)
    ensure_dir(filepath.parent)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)
    
    logger.info(f"Saved JSON to {filepath}")


def load_json(filepath: Union[str, Path]) -> Any:
    """Load JSON data from file."""
    filepath = Path(filepath)
    
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    logger.info(f"Loaded JSON from {filepath}")
    return data


def save_text(text: str, filepath: Union[str, Path], append_timestamp: bool = False) -> None:
    """Save text to file with optional timestamp."""
    filepath = Path(filepath)
    ensure_dir(filepath.parent)
    
    content = text
    if append_timestamp:
        timestamp = datetime.now().isoformat()
        content = f"# Generated at {timestamp}\n\n{text}"
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    logger.info(f"Saved text to {filepath} ({len(text):,} chars)")


def load_text(filepath: Union[str, Path]) -> str:
    """Load text from file."""
    filepath = Path(filepath)
    
    with open(filepath, 'r', encoding='utf-8') as f:
        text = f.read()
    
    logger.info(f"Loaded text from {filepath} ({len(text):,} chars)")
    return text


def get_file_size(filepath: Union[str, Path]) -> int:
    """Get file size in bytes."""
    return Path(filepath).stat().st_size


def validate_chunk_maps(maps: List[Dict[str, Any]]) -> List[ChunkMap]:
    """Validate and parse chunk maps."""
    validated_maps = []
    
    for i, map_data in enumerate(maps):
        try:
            # Ensure all required fields are present
            if 'ideas' not in map_data:
                map_data['ideas'] = ["Content from this chunk"]
            if 'examples' not in map_data:
                map_data['examples'] = []
            if 'notable_terms' not in map_data:
                map_data['notable_terms'] = []
                
            # Ensure ideas list has at least 3 items (minimum required)
            while len(map_data['ideas']) < 3:
                map_data['ideas'].append(f"Additional idea {len(map_data['ideas']) + 1}")
            
            # Limit lists to maximum allowed
            map_data['ideas'] = map_data['ideas'][:10]
            map_data['examples'] = map_data['examples'][:5] 
            map_data['notable_terms'] = map_data['notable_terms'][:10]
            
            chunk_map = ChunkMap(**map_data)
            validated_maps.append(chunk_map)
        except Exception as e:
            logger.error(f"Invalid chunk map {i}: {e}")
            # Create a fallback chunk map
            fallback_map = ChunkMap(
                ideas=[
                    "Content extracted from document chunk",
                    "Important information from this section", 
                    "Key concepts from the text"
                ],
                examples=[],
                notable_terms=[]
            )
            validated_maps.append(fallback_map)
            logger.warning(f"Using fallback for chunk map {i}")
    
    logger.info(f"Validated {len(validated_maps)} chunk maps")
    return validated_maps


def validate_outline(outline_data: Dict[str, Any]) -> Outline:
    """Validate and parse outline."""
    try:
        outline = Outline(**outline_data)
        logger.info(f"Validated outline with {len(outline.sections)} sections")
        return outline
    except Exception as e:
        logger.error(f"Invalid outline: {e}")
        raise


def add_disclaimer(text: str) -> str:
    """Add legal disclaimer to text."""
    disclaimer = (
        "\n\n---\n\n"
        "**Disclaimer**: This is an independently created summary intended for "
        "educational purposes. It represents a transformative analysis and is "
        "not a substitute for reading the original work."
    )
    return text + disclaimer


def create_temp_file(content: str, suffix: str = ".txt") -> str:
    """Create temporary file with content."""
    with tempfile.NamedTemporaryFile(
        mode='w', 
        suffix=suffix, 
        delete=False, 
        encoding='utf-8'
    ) as f:
        f.write(content)
        return f.name


def cleanup_temp_file(filepath: str) -> None:
    """Remove temporary file."""
    try:
        os.unlink(filepath)
    except OSError:
        pass


def count_words(text: str) -> int:
    """Count words in text."""
    return len(text.split())


def calculate_reading_time(text: str, wpm: int = 140) -> float:
    """Calculate reading time in minutes."""
    word_count = count_words(text)
    return word_count / wpm


def truncate_text(text: str, max_length: int = 100) -> str:
    """Truncate text for logging/display."""
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..." 