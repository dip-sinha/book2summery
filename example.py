#!/usr/bin/env python3
"""
Example script demonstrating Book2Summary usage.
"""

from pathlib import Path
from src.pipeline import SummarizationPipeline
from src.io_utils import ensure_dir


def main():
    """Run a simple example."""
    print("Book2Summary Example")
    print("=" * 50)
    
    # Setup paths
    input_file = Path("tests/fixtures/sample.txt")
    output_dir = Path("outputs/example")
    
    # Ensure directories exist
    ensure_dir(output_dir)
    
    # Check if input file exists
    if not input_file.exists():
        print(f"Error: Input file not found: {input_file}")
        print("Please make sure the sample file exists.")
        return
    
    try:
        # Initialize pipeline
        print("Initializing pipeline...")
        pipeline = SummarizationPipeline()
        
        # Run summarization only (no SSML) for demo
        print(f"Processing: {input_file}")
        results = pipeline.run_summarization_only(
            input_path=input_file,
            output_dir=output_dir,
            **{
                'processing.word_target': 800,  # Shorter for demo
                'processing.word_max': 1000,
                'processing.sections_min': 4,
                'processing.sections_max': 6,
            }
        )
        
        # Display results
        print("\nResults:")
        print(f"  Processing time: {results['processing_time_seconds']:.1f}s")
        
        narration = results['narration_analysis']
        print(f"  Word count: {narration['word_count']}")
        print(f"  Sections: {narration['section_count']}")
        print(f"  Reading time: {narration['estimated_reading_time_minutes']:.1f} min")
        
        quality = results['quality_checks']
        print(f"  Word count OK: {quality['word_count_ok']}")
        print(f"  Section count OK: {quality['section_count_ok']}")
        
        print(f"\nOutput saved to: {output_dir}/script.txt")
        
        # Generate SSML too
        print("\nGenerating SSML...")
        script_path = output_dir / "script.txt"
        ssml_path = output_dir / "script.ssml"
        
        ssml_stats = pipeline.generate_ssml_from_script(script_path, ssml_path)
        print(f"  SSML saved to: {ssml_path}")
        print(f"  Estimated duration: {ssml_stats.get('estimated_duration_minutes', 0):.1f} min")
        
        print("\n✓ Example completed successfully!")
        print(f"Check the outputs in: {output_dir}")
        
    except ConnectionError as e:
        print(f"Error: Could not connect to Ollama: {e}")
        print("\nMake sure Ollama is running:")
        print("1. Install Ollama from https://ollama.ai")
        print("2. Run: ollama pull llama3:8b-instruct")
        print("3. Start: ollama serve")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main() 