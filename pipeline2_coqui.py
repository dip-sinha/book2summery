#!/usr/bin/env python3
import argparse
import logging
import os
import time
import torch
from TTS.api import TTS

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def main():
    parser = argparse.ArgumentParser(description='Coqui TTS Pipeline with XTTS_v2')
    parser.add_argument('--ssml', required=True, help='Input SSML file')
    parser.add_argument('--out', required=True, help='Output WAV file')
    parser.add_argument('--voice', help='Reference voice for cloning')
    parser.add_argument('--language', default='en', help='Language code')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.ssml):
        logger.error(f'SSML file not found: {args.ssml}')
        return 1
    
    # Read SSML and extract text
    with open(args.ssml, 'r', encoding='utf-8') as f:
        content = f.read()
    
    import re
    text = re.sub(r'<[^>]*>', ' ', content)
    text = re.sub(r'\s+', ' ', text).strip()
    
    logger.info(f' Starting Coqui TTS with XTTS_v2...')
    logger.info(f' Text length: {len(text)} characters')
    
    # Initialize TTS
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    logger.info(f'Using device: {device}')
    
    try:
        logger.info(' Loading XTTS_v2 model...')
        tts = TTS('tts_models/multilingual/multi-dataset/xtts_v2').to(device)
        logger.info(' Model loaded successfully!')
        
        # Generate speech
        logger.info(' Generating speech...')
        if args.voice and os.path.exists(args.voice):
            logger.info(f' Voice cloning from: {args.voice}')
            tts.tts_to_file(
                text=text,
                speaker_wav=args.voice,
                language=args.language,
                file_path=args.out
            )
        else:
            logger.info(' Using default voice')
            tts.tts_to_file(
                text=text,
                file_path=args.out
            )
        
        if os.path.exists(args.out):
            size = os.path.getsize(args.out)
            logger.info(f' Success! Generated: {args.out} ({size:,} bytes)')
            return 0
        else:
            logger.error(' Failed to generate audio file')
            return 1
            
    except Exception as e:
        logger.error(f' Error: {e}')
        return 1

if __name__ == '__main__':
    exit(main())
