"""
Main pipeline orchestrator for Book2Summary.
"""

import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .clean import TextCleaner
from .chunk import TextChunker
from .ingest import DocumentIngester
from .io_utils import (
    Config, add_disclaimer, count_words, save_json, save_text,
    validate_chunk_maps, validate_outline
)
from .llm import OllamaClient
from .ssml import SSMLGenerator

logger = logging.getLogger(__name__)


class SummarizationPipeline:
    """Main pipeline for document to narration conversion."""
    
    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize pipeline with configuration.
        
        Args:
            config_path: Path to configuration file
        """
        self.config = Config(config_path)
        
        # Initialize components
        self.ingester = DocumentIngester()
        self.cleaner = TextCleaner()
        self.chunker = TextChunker(
            target_size=self.config.get('processing.chunk_size_chars', 4500),
            overlap=self.config.get('processing.chunk_overlap', 200)
        )
        self.llm = OllamaClient(
            base_url=self.config.get('llm.base_url', 'http://localhost:11434'),
            model=self.config.get('llm.model', 'llama3:8b-instruct'),
            timeout=self.config.get('llm.timeout', 120),
            retry_attempts=self.config.get('llm.retry_attempts', 3),
            retry_delay=self.config.get('llm.retry_delay', 2)
        )
        self.ssml_generator = SSMLGenerator(
            paragraph_break=self.config.get('ssml.paragraph_break', '400ms'),
            section_break=self.config.get('ssml.section_break', '800ms'),
            emphasis_limit=self.config.get('ssml.emphasis_limit', 5)
        )
        
        logger.info("Pipeline initialized")
    
    def run_full_pipeline(
        self,
        input_path: Path,
        output_dir: Path,
        **overrides
    ) -> Dict[str, Any]:
        """
        Run the complete pipeline from document to SSML.
        
        Args:
            input_path: Path to input document
            output_dir: Output directory
            **overrides: Configuration overrides
            
        Returns:
            Dictionary with results and metadata
        """
        start_time = time.time()
        input_path = Path(input_path)
        output_dir = Path(output_dir)
        
        logger.info(f"Starting full pipeline: {input_path.name} -> {output_dir}")
        
        # Apply configuration overrides
        self._apply_overrides(overrides)
        
        try:
            # Stage 1: Ingest
            logger.info("Stage 1: Document ingestion")
            raw_text, metadata = self.ingester.ingest(input_path)
            
            # Stage 2: Clean
            logger.info("Stage 2: Text cleaning")
            clean_text = self.cleaner.clean(raw_text, metadata)
            cleaning_stats = self.cleaner.get_cleaning_stats(raw_text, clean_text)
            
            # Save cleaned text if requested
            if self.config.get('output.save_intermediates', True):
                save_text(clean_text, output_dir / 'clean.txt', 
                         self.config.get('output.timestamp', True))
            
            # Stage 3: Chunk
            logger.info("Stage 3: Text chunking")
            chunks = self.chunker.chunk(clean_text)
            chunk_info = self.chunker.get_chunk_info(chunks)
            
            if self.config.get('output.save_intermediates', True):
                save_json({'chunks': chunks, 'info': chunk_info}, 
                         output_dir / 'chunks.json')
            
            # Stage 4: Map (parallel processing of chunks)
            logger.info("Stage 4: MAP phase - chunk summarization")
            maps = self._map_phase(chunks)
            
            if self.config.get('output.save_intermediates', True):
                save_json(maps, output_dir / 'maps.json')
            
            # Stage 5: Reduce (combine maps into outline)
            logger.info("Stage 5: REDUCE phase - outline generation")
            outline = self._reduce_phase(maps)
            
            if self.config.get('output.save_intermediates', True):
                save_json(outline, output_dir / 'outline.json')
            
            # Stage 6: Refine (generate final narration)
            logger.info("Stage 6: REFINE phase - narration generation")
            narration = self._refine_phase(outline)
            
            # Add disclaimer if requested
            if self.config.get('output.disclaimer', True):
                narration = add_disclaimer(narration)
            
            # Save narration
            save_text(narration, output_dir / 'script.txt',
                     self.config.get('output.timestamp', True))
            
            # Stage 7: Generate SSML
            logger.info("Stage 7: SSML generation")
            ssml = self.ssml_generator.generate_ssml(narration)
            self.ssml_generator.save_ssml(ssml, str(output_dir / 'script_ssml.xml'))
            
            # Compile results
            end_time = time.time()
            processing_time = end_time - start_time
            
            results = {
                'input_file': str(input_path),
                'output_dir': str(output_dir),
                'processing_time_seconds': processing_time,
                'stages': {
                    'ingestion': metadata,
                    'cleaning': cleaning_stats,
                    'chunking': chunk_info,
                    'mapping': {'chunk_count': len(maps)},
                    'narration': self._analyze_narration(narration),
                    'ssml': self.ssml_generator.get_ssml_stats(ssml)
                },
                'quality_checks': self._run_quality_checks(clean_text, narration),
                'files_generated': self._list_output_files(output_dir)
            }
            
            logger.info(f"Pipeline completed successfully in {processing_time:.1f}s")
            return results
            
        except Exception as e:
            logger.error(f"Pipeline failed: {e}")
            raise
    
    def run_summarization_only(
        self,
        input_path: Path,
        output_dir: Path,
        **overrides
    ) -> Dict[str, Any]:
        """
        Run only the summarization pipeline (no SSML).
        
        Args:
            input_path: Path to input document
            output_dir: Output directory
            **overrides: Configuration overrides
            
        Returns:
            Dictionary with results and metadata
        """
        # Temporarily disable SSML step and run full pipeline
        original_config = self.config.data.copy()
        
        try:
            # Just run up to narration
            start_time = time.time()
            input_path = Path(input_path)
            output_dir = Path(output_dir)
            
            logger.info(f"Starting summarization pipeline: {input_path.name}")
            
            # Apply configuration overrides
            self._apply_overrides(overrides)
            
            # Stages 1-6 (same as full pipeline but stop before SSML)
            raw_text, metadata = self.ingester.ingest(input_path)
            clean_text = self.cleaner.clean(raw_text, metadata)
            
            if self.config.get('output.save_intermediates', True):
                save_text(clean_text, output_dir / 'clean.txt', 
                         self.config.get('output.timestamp', True))
            
            chunks = self.chunker.chunk(clean_text)
            maps = self._map_phase(chunks)
            outline = self._reduce_phase(maps)
            narration = self._refine_phase(outline)
            
            if self.config.get('output.disclaimer', True):
                narration = add_disclaimer(narration)
            
            save_text(narration, output_dir / 'script.txt',
                     self.config.get('output.timestamp', True))
            
            end_time = time.time()
            
            return {
                'input_file': str(input_path),
                'output_dir': str(output_dir),
                'processing_time_seconds': end_time - start_time,
                'narration_analysis': self._analyze_narration(narration),
                'quality_checks': self._run_quality_checks(clean_text, narration)
            }
            
        finally:
            # Restore original config
            self.config.data = original_config
    
    def generate_ssml_from_script(
        self,
        script_path: Path,
        output_path: Path
    ) -> Dict[str, Any]:
        """
        Generate SSML from existing narration script.
        
        Args:
            script_path: Path to narration script
            output_path: Output path for SSML
            
        Returns:
            SSML statistics
        """
        logger.info(f"Generating SSML: {script_path} -> {output_path}")
        
        # Load script
        with open(script_path, 'r', encoding='utf-8') as f:
            narration = f.read()
        
        # Generate SSML
        ssml = self.ssml_generator.generate_ssml(narration)
        self.ssml_generator.save_ssml(ssml, str(output_path))
        
        return self.ssml_generator.get_ssml_stats(ssml)
    
    def _apply_overrides(self, overrides: Dict[str, Any]) -> None:
        """Apply configuration overrides."""
        for key, value in overrides.items():
            if value is not None:
                self.config.update(key, value)
                logger.debug(f"Override: {key} = {value}")
    
    def _map_phase(self, chunks: List[str]) -> List[Dict[str, Any]]:
        """Execute MAP phase - summarize each chunk."""
        maps = []
        
        for i, chunk in enumerate(chunks):
            logger.debug(f"Processing chunk {i+1}/{len(chunks)}")
            
            try:
                chunk_map = self.llm.map_chunk(chunk)
                maps.append(chunk_map)
                
            except Exception as e:
                logger.error(f"Failed to process chunk {i}: {e}")
                # Create fallback map
                fallback_map = {
                    "ideas": [f"Content from chunk {i+1}"],
                    "examples": [],
                    "notable_terms": []
                }
                maps.append(fallback_map)
        
        # Validate maps
        validated_maps = validate_chunk_maps(maps)
        return [m.dict() for m in validated_maps]
    
    def _reduce_phase(self, maps: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Execute REDUCE phase - combine maps into outline."""
        sections_min = self.config.get('processing.sections_min', 6)
        sections_max = self.config.get('processing.sections_max', 10)
        
        try:
            outline = self.llm.reduce_maps(maps, sections_min, sections_max)
            validated_outline = validate_outline(outline)
            return validated_outline.dict()
            
        except Exception as e:
            logger.error(f"REDUCE phase failed: {e}")
            raise
    
    def _refine_phase(self, outline: Dict[str, Any]) -> str:
        """Execute REFINE phase - generate final narration."""
        word_target = self.config.get('processing.word_target', 1700)
        word_max = self.config.get('processing.word_max', 1900)
        
        try:
            narration = self.llm.refine_narration(outline, word_target, word_max)
            return narration
            
        except Exception as e:
            logger.error(f"REFINE phase failed: {e}")
            raise
    
    def _analyze_narration(self, narration: str) -> Dict[str, Any]:
        """Analyze the generated narration."""
        word_count = count_words(narration)
        char_count = len(narration)
        
        # Count sections (look for "Takeaway:" markers)
        section_count = narration.lower().count('takeaway:')
        
        # Estimate reading time
        reading_time_minutes = word_count / 140  # 140 WPM average
        
        return {
            'word_count': word_count,
            'character_count': char_count,
            'section_count': section_count,
            'estimated_reading_time_minutes': reading_time_minutes,
            'meets_target_length': 1300 <= word_count <= 1900
        }
    
    def _run_quality_checks(self, source_text: str, narration: str) -> Dict[str, Any]:
        """Run quality checks on the output."""
        checks = {}
        
        # Word count check
        word_count = count_words(narration)
        min_words = self.config.get('quality.min_words', 1300)
        max_words = self.config.get('processing.word_max', 1900)
        
        checks['word_count_ok'] = min_words <= word_count <= max_words
        checks['word_count'] = word_count
        checks['word_count_range'] = f"{min_words}-{max_words}"
        
        # Section structure check
        takeaway_count = narration.lower().count('takeaway:')
        sections_min = self.config.get('processing.sections_min', 6)
        sections_max = self.config.get('processing.sections_max', 10)
        
        checks['section_count_ok'] = sections_min <= takeaway_count <= sections_max
        checks['section_count'] = takeaway_count
        checks['section_count_range'] = f"{sections_min}-{sections_max}"
        
        # Basic content checks
        checks['has_conclusion'] = any(
            phrase in narration.lower() 
            for phrase in ['in conclusion', 'to summarize', 'takeaway:', 'finally']
        )
        
        checks['has_disclaimer'] = 'disclaimer' in narration.lower()
        
        return checks
    
    def _list_output_files(self, output_dir: Path) -> List[str]:
        """List generated output files."""
        files = []
        for file_path in output_dir.glob('*'):
            if file_path.is_file():
                files.append(file_path.name)
        return sorted(files) 