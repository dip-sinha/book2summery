#!/usr/bin/env python3
"""
Pipeline 2: Local Text-to-Speech with SSML Support

A comprehensive TTS pipeline that processes SSML input and generates
high-quality audio narration using multiple TTS engines.

Features:
- SSML parsing and interpretation
- Multiple TTS engines (pyttsx3, edge-tts, gTTS)
- Voice cloning support (when available)
- Prosody control (rate, pitch, volume)
- Break/pause handling
- Emphasis and emotion support
- Offline operation (with local engines)

Usage:
    python pipeline2_tts.py --ssml script.xml --out story.wav
    python pipeline2_tts.py --ssml script.xml --engine edge --voice "Microsoft Server Speech Text to Speech Voice (en-US, AriaNeural)" --out story.wav
"""

import argparse
import asyncio
import logging
import os
import re
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Union
from dataclasses import dataclass

import lxml.etree as ET
import soundfile as sf
import numpy as np
from pydub import AudioSegment
from pydub.silence import split_on_silence

# TTS Engine imports
import pyttsx3
import edge_tts
from gtts import gTTS

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class SSMLSegment:
    """Represents a segment of text with SSML properties."""
    text: str
    rate: float = 1.0  # Speech rate multiplier
    pitch: float = 1.0  # Pitch multiplier
    volume: float = 1.0  # Volume multiplier
    emphasis: str = "none"  # none, moderate, strong
    pause_before: float = 0.0  # Pause duration in seconds
    pause_after: float = 0.0  # Pause duration in seconds
    is_prosody: bool = False
    prosody_rate: Optional[str] = None
    prosody_pitch: Optional[str] = None


class SSMLParser:
    """Parse SSML/XML and extract text with prosody information."""
    
    def __init__(self):
        self.segments: List[SSMLSegment] = []
        self.transformations: List[str] = []
    
    def parse_ssml(self, ssml_content: str) -> List[SSMLSegment]:
        """Parse SSML content and return list of segments with properties."""
        self.segments = []
        self.transformations = []
        
        try:
            # Clean and prepare SSML
            ssml_content = self._clean_ssml(ssml_content)
            root = ET.fromstring(ssml_content)
            self._process_element(root)
            
        except ET.XMLSyntaxError as e:
            logger.warning(f"SSML parsing error: {e}. Falling back to plain text.")
            # Extract plain text as fallback
            plain_text = re.sub(r'<[^>]*>', ' ', ssml_content)
            plain_text = re.sub(r'\s+', ' ', plain_text).strip()
            self.segments = [SSMLSegment(text=plain_text)]
        
        return self.segments
    
    def _clean_ssml(self, content: str) -> str:
        """Clean and prepare SSML content for parsing."""
        # Remove XML declaration if present for lxml parsing
        if content.strip().startswith('<?xml'):
            lines = content.split('\n')
            content = '\n'.join(lines[1:]) if len(lines) > 1 else content.split('>', 1)[1]
        
        # Ensure proper XML structure
        if not content.strip().startswith('<speak'):
            content = f'<speak>{content}</speak>'
        
        # Fix common SSML issues
        content = content.replace('&apos;', "'")
        content = content.replace('&quot;', '"')
        content = content.replace('&lt;', '<')
        content = content.replace('&gt;', '>')
        content = content.replace('&amp;', '&')
        
        return content
    
    def _process_element(self, element: ET.Element, parent_properties: Optional[SSMLSegment] = None):
        """Recursively process XML elements."""
        current_properties = parent_properties or SSMLSegment(text="")
        
        # Handle different SSML tags
        if element.tag == 'break':
            pause_duration = self._parse_time(element.get('time', '0.5s'))
            self.segments.append(SSMLSegment(
                text="",
                pause_after=pause_duration
            ))
            self.transformations.append(f"Added pause: {pause_duration}s")
            
        elif element.tag == 'prosody':
            prosody_props = self._parse_prosody(element, current_properties)
            self._process_text_content(element, prosody_props)
            
        elif element.tag == 'emphasis':
            emphasis_level = element.get('level', 'moderate')
            emphasis_props = SSMLSegment(
                text="",
                emphasis=emphasis_level,
                rate=current_properties.rate * 0.9,  # Slightly slower for emphasis
                pitch=current_properties.pitch * 1.1  # Slightly higher pitch
            )
            self._process_text_content(element, emphasis_props)
            self.transformations.append(f"Applied emphasis: {emphasis_level}")
            
        elif element.tag == 'p':
            # Paragraph - add pauses before and after
            para_props = SSMLSegment(
                text="",
                pause_before=0.3,
                pause_after=0.4
            )
            self._process_text_content(element, para_props)
            
        else:
            # Default processing for other tags
            self._process_text_content(element, current_properties)
    
    def _process_text_content(self, element: ET.Element, properties: SSMLSegment):
        """Process text content of an element."""
        # Add text before child elements
        if element.text and element.text.strip():
            text_segment = SSMLSegment(
                text=element.text.strip(),
                rate=properties.rate,
                pitch=properties.pitch,
                volume=properties.volume,
                emphasis=properties.emphasis,
                pause_before=properties.pause_before,
                pause_after=properties.pause_after,
                is_prosody=properties.is_prosody,
                prosody_rate=properties.prosody_rate,
                prosody_pitch=properties.prosody_pitch
            )
            self.segments.append(text_segment)
        
        # Process child elements
        for child in element:
            self._process_element(child, properties)
            
            # Add tail text after child elements
            if child.tail and child.tail.strip():
                tail_segment = SSMLSegment(
                    text=child.tail.strip(),
                    rate=properties.rate,
                    pitch=properties.pitch,
                    volume=properties.volume,
                    emphasis=properties.emphasis
                )
                self.segments.append(tail_segment)
    
    def _parse_prosody(self, element: ET.Element, parent_props: SSMLSegment) -> SSMLSegment:
        """Parse prosody attributes and return modified properties."""
        rate = self._parse_rate(element.get('rate', '100%'))
        pitch = self._parse_pitch(element.get('pitch', '0%'))
        volume = self._parse_volume(element.get('volume', '100%'))
        
        prosody_props = SSMLSegment(
            text="",
            rate=parent_props.rate * rate,
            pitch=parent_props.pitch * pitch,
            volume=parent_props.volume * volume,
            is_prosody=True,
            prosody_rate=element.get('rate'),
            prosody_pitch=element.get('pitch')
        )
        
        self.transformations.append(
            f"Applied prosody - rate: {element.get('rate', '100%')}, "
            f"pitch: {element.get('pitch', '0%')}, "
            f"volume: {element.get('volume', '100%')}"
        )
        
        return prosody_props
    
    def _parse_time(self, time_str: str) -> float:
        """Parse time string (e.g., '500ms', '2s') to seconds."""
        if time_str.endswith('ms'):
            return float(time_str[:-2]) / 1000
        elif time_str.endswith('s'):
            return float(time_str[:-1])
        else:
            return float(time_str)
    
    def _parse_rate(self, rate_str: str) -> float:
        """Parse rate string (e.g., '50%', '2x', 'slow') to multiplier."""
        rate_str = rate_str.lower()
        if rate_str.endswith('%'):
            return float(rate_str[:-1]) / 100
        elif rate_str.endswith('x'):
            return float(rate_str[:-1])
        elif rate_str == 'slow':
            return 0.7
        elif rate_str == 'medium':
            return 1.0
        elif rate_str == 'fast':
            return 1.3
        else:
            return 1.0
    
    def _parse_pitch(self, pitch_str: str) -> float:
        """Parse pitch string (e.g., '+10%', '-5Hz', 'high') to multiplier."""
        pitch_str = pitch_str.lower()
        if pitch_str.startswith('+') and pitch_str.endswith('%'):
            return 1.0 + float(pitch_str[1:-1]) / 100
        elif pitch_str.startswith('-') and pitch_str.endswith('%'):
            return 1.0 - float(pitch_str[1:-1]) / 100
        elif pitch_str == 'low':
            return 0.8
        elif pitch_str == 'medium':
            return 1.0
        elif pitch_str == 'high':
            return 1.2
        else:
            return 1.0
    
    def _parse_volume(self, volume_str: str) -> float:
        """Parse volume string (e.g., '80%', 'loud') to multiplier."""
        volume_str = volume_str.lower()
        if volume_str.endswith('%'):
            return float(volume_str[:-1]) / 100
        elif volume_str == 'silent':
            return 0.0
        elif volume_str == 'soft':
            return 0.5
        elif volume_str == 'medium':
            return 1.0
        elif volume_str == 'loud':
            return 1.5
        else:
            return 1.0


class TTSEngine:
    """Base class for TTS engines."""
    
    def __init__(self, name: str):
        self.name = name
    
    def synthesize(self, segments: List[SSMLSegment], output_path: str, **kwargs) -> bool:
        """Synthesize speech from SSML segments."""
        raise NotImplementedError


class PyttsxTTSEngine(TTSEngine):
    """pyttsx3-based TTS engine for offline synthesis."""
    
    def __init__(self):
        super().__init__("pyttsx3")
        self.engine = None
        self._initialize_engine()
    
    def _initialize_engine(self):
        """Initialize pyttsx3 engine."""
        try:
            self.engine = pyttsx3.init()
            # Set default properties
            self.engine.setProperty('rate', 150)
            self.engine.setProperty('volume', 0.9)
            
            # Try to use a good voice
            voices = self.engine.getProperty('voices')
            for voice in voices:
                if 'female' in voice.name.lower() or 'aria' in voice.name.lower():
                    self.engine.setProperty('voice', voice.id)
                    break
            
            logger.info(f"Initialized pyttsx3 engine with voice: {self.engine.getProperty('voice')}")
            
        except Exception as e:
            logger.error(f"Failed to initialize pyttsx3: {e}")
            self.engine = None
    
    def synthesize(self, segments: List[SSMLSegment], output_path: str, **kwargs) -> bool:
        """Synthesize speech using pyttsx3."""
        if not self.engine:
            logger.error("pyttsx3 engine not available")
            return False
        
        try:
            # Create temporary files for each segment
            temp_files = []
            base_rate = self.engine.getProperty('rate')
            base_volume = self.engine.getProperty('volume')
            
            for i, segment in enumerate(segments):
                if not segment.text.strip():
                    if segment.pause_after > 0:
                        # Create silence for pauses
                        silence_path = f"temp_silence_{i}.wav"
                        self._create_silence(silence_path, segment.pause_after)
                        temp_files.append(silence_path)
                    continue
                
                # Adjust engine properties for this segment
                self.engine.setProperty('rate', int(base_rate * segment.rate))
                self.engine.setProperty('volume', base_volume * segment.volume)
                
                # Generate audio for this segment
                temp_path = f"temp_segment_{i}.wav"
                self.engine.save_to_file(segment.text, temp_path)
                self.engine.runAndWait()
                
                temp_files.append(temp_path)
                
                # Add pause after segment
                if segment.pause_after > 0:
                    silence_path = f"temp_silence_after_{i}.wav"
                    self._create_silence(silence_path, segment.pause_after)
                    temp_files.append(silence_path)
            
            # Combine all audio files
            self._combine_audio_files(temp_files, output_path)
            
            # Cleanup
            for temp_file in temp_files:
                try:
                    os.remove(temp_file)
                except:
                    pass
            
            logger.info(f"Successfully generated audio: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"pyttsx3 synthesis failed: {e}")
            return False
    
    def _create_silence(self, output_path: str, duration: float):
        """Create a silent audio file."""
        sample_rate = 22050
        samples = int(sample_rate * duration)
        silence = np.zeros(samples, dtype=np.float32)
        sf.write(output_path, silence, sample_rate)
    
    def _combine_audio_files(self, file_paths: List[str], output_path: str):
        """Combine multiple audio files into one."""
        combined = AudioSegment.empty()
        
        for file_path in file_paths:
            if os.path.exists(file_path):
                try:
                    audio = AudioSegment.from_wav(file_path)
                    combined += audio
                except Exception as e:
                    logger.warning(f"Failed to load {file_path}: {e}")
        
        combined.export(output_path, format="wav")


class EdgeTTSEngine(TTSEngine):
    """Microsoft Edge TTS engine for high-quality synthesis."""
    
    def __init__(self):
        super().__init__("edge-tts")
        self.default_voice = "en-US-AriaNeural"
    
    async def _synthesize_async(self, segments: List[SSMLSegment], output_path: str, voice: str = None):
        """Async synthesis using edge-tts."""
        voice = voice or self.default_voice
        
        # Combine segments into SSML
        ssml_parts = ['<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">']
        
        for segment in segments:
            if not segment.text.strip():
                if segment.pause_after > 0:
                    ssml_parts.append(f'<break time="{segment.pause_after}s"/>')
                continue
            
            # Build prosody tag if needed
            prosody_attrs = []
            if segment.rate != 1.0:
                rate_percent = int(segment.rate * 100)
                prosody_attrs.append(f'rate="{rate_percent}%"')
            if segment.pitch != 1.0:
                pitch_percent = int((segment.pitch - 1.0) * 100)
                if pitch_percent >= 0:
                    prosody_attrs.append(f'pitch="+{pitch_percent}%"')
                else:
                    prosody_attrs.append(f'pitch="{pitch_percent}%"')
            
            if prosody_attrs:
                prosody_tag = f'<prosody {" ".join(prosody_attrs)}>'
                ssml_parts.append(prosody_tag)
            
            # Add emphasis if needed
            if segment.emphasis != "none":
                ssml_parts.append(f'<emphasis level="{segment.emphasis}">')
            
            # Add the text
            ssml_parts.append(segment.text)
            
            # Close tags
            if segment.emphasis != "none":
                ssml_parts.append('</emphasis>')
            if prosody_attrs:
                ssml_parts.append('</prosody>')
            
            # Add pause after
            if segment.pause_after > 0:
                ssml_parts.append(f'<break time="{segment.pause_after}s"/>')
        
        ssml_parts.append('</speak>')
        ssml_content = ''.join(ssml_parts)
        
        logger.info(f"Using voice: {voice}")
        logger.debug(f"Generated SSML: {ssml_content[:200]}...")
        
        # Generate audio
        communicate = edge_tts.Communicate(ssml_content, voice)
        await communicate.save(output_path)
    
    def synthesize(self, segments: List[SSMLSegment], output_path: str, voice: str = None, **kwargs) -> bool:
        """Synthesize speech using edge-tts."""
        try:
            asyncio.run(self._synthesize_async(segments, output_path, voice))
            logger.info(f"Successfully generated audio: {output_path}")
            return True
        except Exception as e:
            logger.error(f"edge-tts synthesis failed: {e}")
            return False


class GTTSEngine(TTSEngine):
    """Google Text-to-Speech engine."""
    
    def __init__(self):
        super().__init__("gtts")
    
    def synthesize(self, segments: List[SSMLSegment], output_path: str, language: str = "en", **kwargs) -> bool:
        """Synthesize speech using gTTS."""
        try:
            # Combine all text segments
            full_text = ""
            for segment in segments:
                if segment.text.strip():
                    full_text += segment.text + " "
                if segment.pause_after > 0:
                    # Add multiple periods for pauses (rough approximation)
                    pause_dots = "." * max(1, int(segment.pause_after * 2))
                    full_text += pause_dots + " "
            
            if not full_text.strip():
                logger.error("No text content to synthesize")
                return False
            
            # Generate speech
            tts = gTTS(text=full_text, lang=language, slow=False)
            tts.save(output_path)
            
            logger.info(f"Successfully generated audio: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"gTTS synthesis failed: {e}")
            return False


class Pipeline2TTS:
    """Main TTS Pipeline class."""
    
    def __init__(self):
        self.engines = {
            'pyttsx3': PyttsxTTSEngine(),
            'edge': EdgeTTSEngine(),
            'gtts': GTTSEngine()
        }
        self.parser = SSMLParser()
    
    def get_available_engines(self) -> List[str]:
        """Get list of available TTS engines."""
        available = []
        for name, engine in self.engines.items():
            if name == 'pyttsx3' and engine.engine is not None:
                available.append(name)
            elif name in ['edge', 'gtts']:
                available.append(name)
        return available
    
    async def list_edge_voices(self) -> List[str]:
        """List available Edge TTS voices."""
        try:
            voices = await edge_tts.list_voices()
            return [f"{v['Name']} ({v['Locale']}) - {v['Gender']}" for v in voices]
        except Exception as e:
            logger.error(f"Failed to list Edge voices: {e}")
            return []
    
    def process_ssml_file(self, ssml_path: str, output_path: str, engine: str = 'pyttsx3', 
                         voice: str = None, language: str = "en", **kwargs) -> bool:
        """Process SSML file and generate audio."""
        
        # Validate engine
        available_engines = self.get_available_engines()
        if engine not in available_engines:
            logger.error(f"Engine '{engine}' not available. Available: {available_engines}")
            return False
        
        # Read SSML file
        try:
            with open(ssml_path, 'r', encoding='utf-8') as f:
                ssml_content = f.read()
        except Exception as e:
            logger.error(f"Failed to read SSML file: {e}")
            return False
        
        # Parse SSML
        logger.info("Parsing SSML content...")
        segments = self.parser.parse_ssml(ssml_content)
        
        if not segments:
            logger.error("No content found in SSML file")
            return False
        
        logger.info(f"Parsed {len(segments)} segments")
        
        # Log transformations
        if self.parser.transformations:
            logger.info("Applied SSML transformations:")
            for transformation in self.parser.transformations:
                logger.info(f"  - {transformation}")
        
        # Synthesize speech
        logger.info(f"Generating audio using {engine} engine...")
        tts_engine = self.engines[engine]
        
        success = tts_engine.synthesize(
            segments, output_path, voice=voice, language=language, **kwargs
        )
        
        if success:
            # Verify output file
            if os.path.exists(output_path):
                file_size = os.path.getsize(output_path)
                logger.info(f"Audio generation complete!")
                logger.info(f"Output file: {output_path} ({file_size:,} bytes)")
                return True
            else:
                logger.error("Output file was not created")
                return False
        else:
            logger.error("Audio generation failed")
            return False


def main():
    """Main CLI function."""
    parser = argparse.ArgumentParser(
        description="Pipeline 2: Local Text-to-Speech with SSML Support",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage with pyttsx3 (offline)
  python pipeline2_tts.py --ssml script.xml --out story.wav
  
  # High-quality synthesis with Edge TTS
  python pipeline2_tts.py --ssml script.xml --engine edge --out story.wav
  
  # Custom voice with Edge TTS
  python pipeline2_tts.py --ssml script.xml --engine edge --voice "en-US-AriaNeural" --out story.wav
  
  # Google TTS with custom language
  python pipeline2_tts.py --ssml script.xml --engine gtts --language en --out story.wav
  
  # List available engines
  python pipeline2_tts.py --list-engines
  
  # List Edge TTS voices
  python pipeline2_tts.py --list-voices
        """
    )
    
    # Required arguments
    parser.add_argument('--ssml', type=str, help='Input SSML/XML file path')
    parser.add_argument('--out', type=str, help='Output audio file path (.wav/.mp3)')
    
    # Engine selection
    parser.add_argument('--engine', type=str, choices=['pyttsx3', 'edge', 'gtts'], 
                       default='pyttsx3', help='TTS engine to use (default: pyttsx3)')
    
    # Voice options
    parser.add_argument('--voice', type=str, help='Voice name (engine-specific)')
    parser.add_argument('--language', type=str, default='en', 
                       help='Language code for gTTS (default: en)')
    
    # Utility functions
    parser.add_argument('--list-engines', action='store_true', 
                       help='List available TTS engines')
    parser.add_argument('--list-voices', action='store_true', 
                       help='List available Edge TTS voices')
    
    # Logging
    parser.add_argument('--verbose', '-v', action='store_true', 
                       help='Enable verbose logging')
    parser.add_argument('--quiet', '-q', action='store_true', 
                       help='Suppress info logging')
    
    args = parser.parse_args()
    
    # Configure logging
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    elif args.quiet:
        logging.getLogger().setLevel(logging.WARNING)
    
    # Initialize pipeline
    pipeline = Pipeline2TTS()
    
    # Handle utility functions
    if args.list_engines:
        engines = pipeline.get_available_engines()
        print("Available TTS engines:")
        for engine in engines:
            print(f"  - {engine}")
        return
    
    if args.list_voices:
        print("Listing Edge TTS voices...")
        voices = asyncio.run(pipeline.list_edge_voices())
        if voices:
            print(f"Available Edge TTS voices ({len(voices)}):")
            for voice in voices[:20]:  # Limit output
                print(f"  - {voice}")
            if len(voices) > 20:
                print(f"  ... and {len(voices) - 20} more")
        else:
            print("No voices available or failed to fetch")
        return
    
    # Validate required arguments
    if not args.ssml or not args.out:
        parser.error("Both --ssml and --out are required for synthesis")
    
    # Validate files
    if not os.path.exists(args.ssml):
        logger.error(f"SSML file not found: {args.ssml}")
        return 1
    
    # Create output directory if needed
    output_dir = os.path.dirname(args.out)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    
    # Process the file
    logger.info(f"Starting TTS pipeline...")
    logger.info(f"Input: {args.ssml}")
    logger.info(f"Output: {args.out}")
    logger.info(f"Engine: {args.engine}")
    if args.voice:
        logger.info(f"Voice: {args.voice}")
    
    success = pipeline.process_ssml_file(
        ssml_path=args.ssml,
        output_path=args.out,
        engine=args.engine,
        voice=args.voice,
        language=args.language
    )
    
    if success:
        logger.info("TTS pipeline completed successfully!")
        return 0
    else:
        logger.error("TTS pipeline failed!")
        return 1


if __name__ == "__main__":
    exit(main()) 