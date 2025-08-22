#!/usr/bin/env python3
"""
Simple Text to Audio Generator

Generate high-quality audio directly from plain text files using Edge TTS.
Perfect for converting clean text scripts to audio for apps.
"""

import argparse
import asyncio
import logging
import os
import time
import edge_tts

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def clean_text_for_tts(text_content):
    """Clean text content for better TTS output."""
    # Remove markdown-style headers and formatting
    import re
    
    # Remove timestamp comments
    text_content = re.sub(r'^# Generated at.*$', '', text_content, flags=re.MULTILINE)
    
    # Convert markdown headers to natural speech
    text_content = re.sub(r'^\*\*(.*?)\*\*$', r'\1.', text_content, flags=re.MULTILINE)
    text_content = re.sub(r'^\*(.*?)\*$', r'\1.', text_content, flags=re.MULTILINE)
    
    # Clean up multiple line breaks
    text_content = re.sub(r'\n\s*\n\s*\n+', '\n\n', text_content)
    
    # Replace line breaks with periods for natural pauses
    text_content = re.sub(r'\n\n+', '. ', text_content)
    text_content = re.sub(r'\n', ' ', text_content)
    
    # Clean up multiple spaces
    text_content = re.sub(r'\s+', ' ', text_content)
    text_content = text_content.strip()
    
    return text_content


def count_words(text):
    """Count words in text."""
    return len(text.split())


def estimate_duration(word_count, wpm=140):
    """Estimate audio duration based on word count."""
    return word_count / wpm


async def generate_audio_from_text(text_file, output_path, voice="en-US-AriaNeural"):
    """Generate audio directly from text file."""
    
    try:
        # Read text file
        logger.info(f"📖 Reading text file: {text_file}")
        with open(text_file, 'r', encoding='utf-8') as f:
            text_content = f.read()
        
        # Count words in original content
        original_word_count = count_words(text_content)
        logger.info(f"📊 Original text: {original_word_count} words")
        
        # Clean text for TTS
        logger.info("🧹 Cleaning text for TTS...")
        clean_text = clean_text_for_tts(text_content)
        
        if not clean_text:
            logger.error("❌ No text content found")
            return False
        
        # Count words and estimate duration
        final_word_count = count_words(clean_text)
        estimated_duration = estimate_duration(final_word_count)
        
        logger.info(f"🎭 Voice: {voice}")
        logger.info(f"📊 Final text: {final_word_count} words")
        logger.info(f"⏱️  Estimated duration: {estimated_duration:.1f} minutes")
        logger.info(f"📝 Preview: {clean_text[:100]}...")
        
        # Check if word count meets target
        if final_word_count < 1600:
            logger.warning(f"⚠️  Word count ({final_word_count}) is below target (1800). Consider regenerating script.")
        elif final_word_count >= 1700:
            logger.info(f"✅ Word count meets target range (1700-1950 words)")
        
        # Create output directory
        os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
        
        # Generate audio with Edge TTS
        logger.info("🎤 Generating audio from text...")
        start_time = time.time()
        
        communicate = edge_tts.Communicate(clean_text, voice)
        await communicate.save(output_path)
        
        duration = time.time() - start_time
        
        # Verify output
        if os.path.exists(output_path):
            size = os.path.getsize(output_path)
            logger.info(f"✅ SUCCESS!")
            logger.info(f"📂 File: {output_path}")
            logger.info(f"📊 Size: {size:,} bytes")
            logger.info(f"⏱️  Generation time: {duration:.1f} seconds")
            logger.info(f"🎧 Estimated listening time: {estimated_duration:.1f} minutes")
            logger.info("🎉 Clean audio generated from text file!")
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
        for voice in english_voices[:10]:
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
        description="Simple Text to Audio Generator using Edge TTS",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
EXAMPLES:
  # Generate audio from text file
  python text_to_audio.py --text outputs/script.txt --out outputs/audiobook.wav
  
  # Use different voice
  python text_to_audio.py --text outputs/script.txt --voice "en-US-JennyNeural" --out outputs/jenny_audiobook.wav
  
  # List available voices
  python text_to_audio.py --list-voices
  
BENEFITS:
  • Clean, natural audio - no SSML issues
  • Fast generation (30 seconds)
  • Perfect for apps
  • Commercial-friendly licensing
        """
    )
    
    parser.add_argument('--text', help='Input text file path')
    parser.add_argument('--out', help='Output audio file (.wav/.mp3)')
    parser.add_argument('--voice', default='en-US-AriaNeural', 
                       help='Edge TTS voice (default: en-US-AriaNeural)')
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
    if not args.text or not args.out:
        parser.error("Both --text and --out are required for audio generation")
    
    if not os.path.exists(args.text):
        logger.error(f"Text file not found: {args.text}")
        return 1
    
    # Generate audio
    logger.info("🚀 Simple Text to Audio Generator")
    logger.info(f"📄 Input: {args.text}")
    logger.info(f"🔊 Output: {args.out}")
    logger.info(f"🎭 Voice: {args.voice}")
    
    success = asyncio.run(generate_audio_from_text(args.text, args.out, args.voice))
    
    if success:
        logger.info("🎉 Perfect! Your audiobook is ready!")
        logger.info("🎧 Clean, natural audio perfect for your app!")
        return 0
    else:
        logger.error("❌ Audio generation failed")
        return 1


if __name__ == '__main__':
    exit(main()) 