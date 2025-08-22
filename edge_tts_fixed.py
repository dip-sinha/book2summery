#!/usr/bin/env python3
"""
Fixed Edge TTS Script - Solves SSML Tag Reading Issue

The problem: SSML tags like <break time="800ms" /> were being spoken as text 
instead of interpreted as pause commands.

The solution: Convert to Edge TTS compatible format or extract clean text.
"""

import argparse
import asyncio
import logging
import os
import re
import time
import edge_tts
from xml.etree import ElementTree as ET
from html import unescape

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def extract_clean_text(ssml_content):
    """Extract clean text from SSML, removing all tags and fixing entities."""
    try:
        # Remove all XML/SSML tags but keep the text content
        clean_text = re.sub(r'<[^>]*>', '', ssml_content)
        
        # Decode HTML entities (like &apos; to ', &quot; to ", etc.)
        clean_text = unescape(clean_text)
        
        # Clean up whitespace and line breaks
        clean_text = re.sub(r'\s+', ' ', clean_text)
        clean_text = clean_text.strip()
        
        # Add natural pauses with punctuation where there were breaks
        # This helps with natural speech flow
        clean_text = re.sub(r'\s{2,}', '. ', clean_text)
        
        return clean_text
    except Exception as e:
        logger.error(f"Failed to extract clean text: {e}")
        return ""


def convert_to_edge_ssml(ssml_content):
    """Convert our SSML to Edge TTS compatible SSML."""
    try:
        # Start with clean SSML structure for Edge TTS
        edge_ssml = '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">'
        
        # Remove the outer <speak> tags from original content
        content = re.sub(r'^<speak[^>]*>', '', ssml_content)
        content = re.sub(r'</speak>$', '', content)
        
        # Decode HTML entities (like &apos; to ', &quot; to ", etc.)
        content = unescape(content)
        
        # Convert breaks to Edge TTS format
        content = re.sub(r'<break time="(\d+)ms"\s*/>', r'<break time="\1ms"/>', content)
        content = re.sub(r'<break time="(\d+)s"\s*/>', r'<break time="\1s"/>', content)
        
        # Fix prosody pitch format (Edge TTS doesn't like "+1st")
        content = re.sub(r'pitch="\+1st"', 'pitch="+10%"', content)
        content = re.sub(r'pitch="-1st"', 'pitch="-10%"', content)
        
        # Add the content and close
        edge_ssml += content + '</speak>'
        
        return edge_ssml
    except Exception as e:
        logger.error(f"Failed to convert SSML: {e}")
        return None


async def generate_audio_direct(ssml_file, output_path, voice="en-US-AriaNeural", mode="text"):
    """Generate audio - either from clean text or converted SSML."""
    
    try:
        # Read SSML file
        logger.info(f"📖 Reading SSML: {ssml_file}")
        with open(ssml_file, 'r', encoding='utf-8') as f:
            ssml_content = f.read()
        
        if mode == "text":
            # Extract clean text (no SSML tags)
            logger.info("🧹 Extracting clean text (no SSML tags)...")
            content = extract_clean_text(ssml_content)
            
            if not content:
                logger.error("❌ No text content found")
                return False
                
            logger.info(f"📝 Clean text: {content[:100]}...")
            
        elif mode == "ssml":
            # Convert to Edge TTS compatible SSML
            logger.info("🔄 Converting to Edge TTS compatible SSML...")
            content = convert_to_edge_ssml(ssml_content)
            
            if not content:
                logger.error("❌ Failed to convert SSML")
                return False
                
            logger.info(f"📝 Edge SSML: {content[:100]}...")
        
        else:
            logger.error(f"❌ Unknown mode: {mode}")
            return False
        
        logger.info(f"🎭 Voice: {voice}")
        logger.info(f"📊 Content length: {len(content)} characters")
        
        # Create output directory
        os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
        
        # Generate with Edge TTS
        logger.info(f"🎤 Generating audio ({mode} mode)...")
        start_time = time.time()
        
        communicate = edge_tts.Communicate(content, voice)
        await communicate.save(output_path)
        
        duration = time.time() - start_time
        
        # Verify output
        if os.path.exists(output_path):
            size = os.path.getsize(output_path)
            logger.info(f"✅ SUCCESS!")
            logger.info(f"📂 File: {output_path}")
            logger.info(f"📊 Size: {size:,} bytes")
            logger.info(f"⏱️  Time: {duration:.1f} seconds")
            if mode == "text":
                logger.info("🎉 Clean text audio - no SSML tags spoken!")
            else:
                logger.info("🎉 Edge TTS compatible SSML - tags should work!")
            return True
        else:
            logger.error("❌ Output file not created")
            return False
            
    except Exception as e:
        logger.error(f"❌ Failed: {e}")
        return False


async def list_voices():
    """List available Edge TTS voices."""
    try:
        logger.info("🔍 Fetching available voices...")
        voices = await edge_tts.list_voices()
        
        print("\n🎭 Available Edge TTS Voices:")
        print("=" * 60)
        
        # Show popular English voices first
        english_voices = [v for v in voices if v.get('Locale', '').startswith('en-')]
        
        print("\n📍 Popular English Voices:")
        for voice in english_voices[:8]:
            name = voice.get('ShortName', '')
            gender = voice.get('Gender', '')
            display = voice.get('DisplayName', name)
            print(f"   • {name} ({gender}) - {display}")
        
        print(f"\n... and {len(voices)} total voices available")
        print("Use --voice <name> to select a specific voice")
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to list voices: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Fixed Edge TTS - Multiple modes to handle SSML issues",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
FIXES THE PROBLEM:
  Previous attempts were speaking SSML tags as text. This script offers two modes:
  
  1. TEXT MODE (recommended): Extracts clean text, no SSML tags spoken
  2. SSML MODE: Converts to Edge TTS compatible SSML format

EXAMPLES:
  # TEXT MODE - Extract clean text (no SSML tags spoken)
  python edge_tts_fixed.py --ssml outputs/script_ssml.xml --out outputs/clean_text.wav --mode text
  
  # SSML MODE - Try Edge TTS compatible SSML
  python edge_tts_fixed.py --ssml outputs/script_ssml.xml --out outputs/edge_ssml.wav --mode ssml
  
  # Different voice
  python edge_tts_fixed.py --ssml outputs/script_ssml.xml --voice "en-US-JennyNeural" --out outputs/jenny.wav --mode text
  
  # List available voices
  python edge_tts_fixed.py --list-voices
        """
    )
    
    parser.add_argument('--ssml', help='Input SSML file path')
    parser.add_argument('--out', help='Output audio file (.wav/.mp3)')
    parser.add_argument('--voice', default='en-US-AriaNeural', 
                       help='Edge TTS voice (default: en-US-AriaNeural)')
    parser.add_argument('--mode', choices=['text', 'ssml'], default='text',
                       help='Processing mode: text (clean text) or ssml (converted SSML)')
    parser.add_argument('--list-voices', action='store_true', 
                       help='List available Edge TTS voices')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Enable verbose logging')
    
    args = parser.parse_args()
    
    # Configure logging
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Handle voice listing
    if args.list_voices:
        success = asyncio.run(list_voices())
        return 0 if success else 1
    
    # Validate arguments
    if not args.ssml or not args.out:
        parser.error("Both --ssml and --out are required for audio generation")
    
    if not os.path.exists(args.ssml):
        logger.error(f"SSML file not found: {args.ssml}")
        return 1
    
    # Generate audio
    logger.info("🚀 Fixed Edge TTS - Multiple Processing Modes")
    logger.info(f"🎯 Mode: {args.mode.upper()} - This will handle SSML tags properly!")
    logger.info(f"📄 Input: {args.ssml}")
    logger.info(f"🔊 Output: {args.out}")
    logger.info(f"🎭 Voice: {args.voice}")
    
    success = asyncio.run(generate_audio_direct(args.ssml, args.out, args.voice, args.mode))
    
    if success:
        if args.mode == "text":
            logger.info("🎉 Perfect! Clean text audio - no SSML tags spoken!")
        else:
            logger.info("🎉 Perfect! Edge TTS compatible SSML generated!")
        logger.info("🎧 Your audiobook is ready for your app!")
        return 0
    else:
        logger.error("❌ Audio generation failed")
        return 1


if __name__ == '__main__':
    exit(main()) 