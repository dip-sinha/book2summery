"""
Command-line interface for Book2Summary.
"""

import logging
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from .io_utils import Config, ensure_dir
from .pipeline import SummarizationPipeline

# Setup rich console
console = Console()
app = typer.Typer(
    name="book2summary",
    help="Local-only pipeline to convert documents into narration scripts using Ollama",
    add_completion=False
)

# Global options
config_option = typer.Option(
    None, 
    "--config", 
    "-c", 
    help="Path to configuration file"
)

verbose_option = typer.Option(
    False, 
    "--verbose", 
    "-v", 
    help="Enable verbose logging"
)


def setup_logging(verbose: bool = False) -> None:
    """Setup logging configuration."""
    level = logging.DEBUG if verbose else logging.INFO
    
    # Configure root logger
    logging.basicConfig(
        level=level,
        format="%(message)s",
        handlers=[logging.StreamHandler()]
    )
    
    # Suppress some noisy loggers
    logging.getLogger("requests").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)


@app.command()
def summarize(
    # Required arguments
    input_file: Path = typer.Option(
        ..., "--in", help="Input document path (PDF/EPUB/TXT)"
    ),
    output_dir: Path = typer.Option(
        ..., "--out-dir", help="Output directory"
    ),
    
    # Model options
    model: Optional[str] = typer.Option(
        None, "--model", help="Ollama model name"
    ),
    
    # Processing options
    chunk_chars: Optional[int] = typer.Option(
        None, "--chunk-chars", help="Target chunk size in characters"
    ),
    temperature: Optional[float] = typer.Option(
        None, "--temperature", help="LLM temperature (0.0-1.0)"
    ),
    top_p: Optional[float] = typer.Option(
        None, "--top-p", help="LLM top-p sampling"
    ),
    max_tokens: Optional[int] = typer.Option(
        None, "--max-tokens", help="Maximum tokens per LLM request"
    ),
    
    # Content options
    sections_min: Optional[int] = typer.Option(
        None, "--sections-min", help="Minimum sections in outline"
    ),
    sections_max: Optional[int] = typer.Option(
        None, "--sections-max", help="Maximum sections in outline"
    ),
    word_target: Optional[int] = typer.Option(
        None, "--word-target", help="Target word count for narration"
    ),
    word_max: Optional[int] = typer.Option(
        None, "--word-max", help="Maximum word count for narration"
    ),
    
    # Output options
    disclaimer: Optional[bool] = typer.Option(
        None, "--disclaimer/--no-disclaimer", help="Add legal disclaimer"
    ),
    save_intermediates: Optional[bool] = typer.Option(
        None, "--save-intermediates/--no-intermediates", 
        help="Save intermediate files"
    ),
    
    # Global options
    config_file: Optional[Path] = config_option,
    verbose: bool = verbose_option
):
    """
    Convert a document into a narration script using local Ollama LLM.
    
    This command runs the complete pipeline: ingestion → cleaning → chunking → 
    MAP-REDUCE-REFINE summarization → SSML generation.
    
    Examples:
    
        # Basic usage
        book2summary summarize --in inputs/book.pdf --out-dir outputs
        
        # Customize model and parameters
        book2summary summarize --in inputs/book.pdf --out-dir outputs \\
            --model mistral:7b --temperature 0.8 --word-target 1800
            
        # Disable intermediates to save space
        book2summary summarize --in inputs/book.pdf --out-dir outputs \\
            --no-intermediates --no-disclaimer
    """
    setup_logging(verbose)
    
    console.print(f"[bold blue]Book2Summary[/] - Processing {input_file.name}")
    
    try:
        # Validate inputs
        if not input_file.exists():
            console.print(f"[red]Error:[/] Input file not found: {input_file}")
            raise typer.Exit(1)
        
        if not input_file.suffix.lower() in {'.pdf', '.epub', '.txt', '.md'}:
            console.print(f"[red]Error:[/] Unsupported file format: {input_file.suffix}")
            raise typer.Exit(1)
        
        # Ensure output directory exists
        ensure_dir(output_dir)
        
        # Initialize pipeline
        pipeline = SummarizationPipeline(config_file)
        
        # Collect overrides
        overrides = {}
        if model is not None:
            overrides['llm.model'] = model
        if chunk_chars is not None:
            overrides['processing.chunk_size_chars'] = chunk_chars
        if temperature is not None:
            overrides['llm.temperature'] = temperature
        if top_p is not None:
            overrides['llm.top_p'] = top_p
        if max_tokens is not None:
            overrides['llm.max_tokens'] = max_tokens
        if sections_min is not None:
            overrides['processing.sections_min'] = sections_min
        if sections_max is not None:
            overrides['processing.sections_max'] = sections_max
        if word_target is not None:
            overrides['processing.word_target'] = word_target
        if word_max is not None:
            overrides['processing.word_max'] = word_max
        if disclaimer is not None:
            overrides['output.disclaimer'] = disclaimer
        if save_intermediates is not None:
            overrides['output.save_intermediates'] = save_intermediates
        
        # Run pipeline
        with console.status("[bold green]Processing document...") as status:
            results = pipeline.run_full_pipeline(
                input_path=input_file,
                output_dir=output_dir,
                **overrides
            )
        
        # Display results
        _display_results(results)
        
        console.print(f"\n[bold green]✓[/] Processing complete! Check {output_dir}")
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/]")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]Error:[/] {e}")
        if verbose:
            import traceback
            console.print(traceback.format_exc())
        raise typer.Exit(1)


@app.command()
def ssml(
    # Required arguments
    script_file: Path = typer.Option(
        ..., "--in", help="Input narration script path"
    ),
    output_file: Path = typer.Option(
        ..., "--out", help="Output SSML file path"
    ),
    
    # SSML options
    paragraph_break: Optional[str] = typer.Option(
        None, "--paragraph-break", help="Break time between paragraphs (e.g., '400ms')"
    ),
    section_break: Optional[str] = typer.Option(
        None, "--section-break", help="Break time between sections (e.g., '800ms')"
    ),
    emphasis_limit: Optional[int] = typer.Option(
        None, "--emphasis-limit", help="Maximum emphasis tags per section"
    ),
    
    # Global options
    config_file: Optional[Path] = config_option,
    verbose: bool = verbose_option
):
    """
    Convert a narration script to SSML format.
    
    This command takes an existing narration script and converts it to SSML
    (Speech Synthesis Markup Language) with appropriate breaks, emphasis,
    and prosody for speech synthesis.
    
    Examples:
    
        # Basic SSML generation
        book2summary ssml --in outputs/script.txt --out outputs/script.ssml
        
        # Customize break timings
        book2summary ssml --in outputs/script.txt --out outputs/script.ssml \\
            --paragraph-break 500ms --section-break 1s
    """
    setup_logging(verbose)
    
    console.print(f"[bold blue]Book2Summary[/] - Generating SSML from {script_file.name}")
    
    try:
        # Validate inputs
        if not script_file.exists():
            console.print(f"[red]Error:[/] Script file not found: {script_file}")
            raise typer.Exit(1)
        
        # Ensure output directory exists
        ensure_dir(output_file.parent)
        
        # Initialize pipeline
        pipeline = SummarizationPipeline(config_file)
        
        # Apply SSML overrides
        if paragraph_break is not None:
            pipeline.config.update('ssml.paragraph_break', paragraph_break)
        if section_break is not None:
            pipeline.config.update('ssml.section_break', section_break)
        if emphasis_limit is not None:
            pipeline.config.update('ssml.emphasis_limit', emphasis_limit)
        
        # Recreate SSML generator with new settings
        pipeline.ssml_generator = pipeline.ssml_generator.__class__(
            paragraph_break=pipeline.config.get('ssml.paragraph_break', '400ms'),
            section_break=pipeline.config.get('ssml.section_break', '800ms'),
            emphasis_limit=pipeline.config.get('ssml.emphasis_limit', 5)
        )
        
        # Generate SSML
        with console.status("[bold green]Generating SSML..."):
            stats = pipeline.generate_ssml_from_script(script_file, output_file)
        
        # Display stats
        _display_ssml_stats(stats)
        
        console.print(f"\n[bold green]✓[/] SSML generated: {output_file}")
        
    except Exception as e:
        console.print(f"[red]Error:[/] {e}")
        if verbose:
            import traceback
            console.print(traceback.format_exc())
        raise typer.Exit(1)


@app.command()
def info(
    input_file: Path = typer.Argument(..., help="Document to analyze"),
    config_file: Optional[Path] = config_option,
    verbose: bool = verbose_option
):
    """
    Display information about a document without processing it.
    
    This command shows basic metadata about the document including
    format, size, page count (for PDFs), and estimated processing time.
    """
    setup_logging(verbose)
    
    try:
        if not input_file.exists():
            console.print(f"[red]Error:[/] File not found: {input_file}")
            raise typer.Exit(1)
        
        from .ingest import DocumentIngester
        
        ingester = DocumentIngester()
        info = ingester.get_document_info(input_file)
        
        _display_document_info(info)
        
    except Exception as e:
        console.print(f"[red]Error:[/] {e}")
        if verbose:
            import traceback
            console.print(traceback.format_exc())
        raise typer.Exit(1)


@app.command()
def models(
    config_file: Optional[Path] = config_option,
    verbose: bool = verbose_option
):
    """
    List available Ollama models.
    
    This command connects to the local Ollama server and displays
    all available models that can be used for summarization.
    """
    setup_logging(verbose)
    
    try:
        from .llm import OllamaClient
        
        config = Config(config_file)
        client = OllamaClient(
            base_url=config.get('llm.base_url', 'http://localhost:11434')
        )
        
        models = client.list_models()
        
        if not models:
            console.print("[yellow]No models found. Make sure Ollama is running and has models installed.[/]")
            console.print("\nTo install a model, run: [blue]ollama pull llama3:8b-instruct[/]")
        else:
            console.print("[bold]Available Ollama Models:[/]\n")
            for model in models:
                console.print(f"  • {model}")
            
            current_model = config.get('llm.model', 'llama3:8b-instruct')
            console.print(f"\n[dim]Current default: {current_model}[/]")
        
    except Exception as e:
        console.print(f"[red]Error:[/] {e}")
        if verbose:
            import traceback
            console.print(traceback.format_exc())
        raise typer.Exit(1)


def _display_results(results: dict) -> None:
    """Display pipeline results in a formatted table."""
    console.print("\n[bold]Processing Results:[/]")
    
    # Create summary table
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Stage", style="cyan")
    table.add_column("Details", style="white")
    
    # Basic info
    table.add_row("Input", Path(results['input_file']).name)
    table.add_row("Processing Time", f"{results['processing_time_seconds']:.1f}s")
    
    # Narration stats
    narration = results['stages']['narration']
    table.add_row(
        "Narration", 
        f"{narration['word_count']} words, "
        f"{narration['section_count']} sections, "
        f"{narration['estimated_reading_time_minutes']:.1f} min read"
    )
    
    # Quality checks
    quality = results['quality_checks']
    word_status = "✓" if quality['word_count_ok'] else "⚠"
    section_status = "✓" if quality['section_count_ok'] else "⚠"
    
    table.add_row(
        "Quality Checks",
        f"Word count: {word_status} ({quality['word_count']}/{quality['word_count_range']}), "
        f"Sections: {section_status} ({quality['section_count']}/{quality['section_count_range']})"
    )
    
    # Files generated
    table.add_row("Files Generated", f"{len(results['files_generated'])} files")
    
    console.print(table)


def _display_ssml_stats(stats: dict) -> None:
    """Display SSML statistics."""
    if 'error' in stats:
        console.print(f"[yellow]Warning:[/] Could not analyze SSML: {stats['error']}")
        return
    
    console.print("\n[bold]SSML Statistics:[/]")
    
    table = Table(show_header=False)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="white")
    
    table.add_row("Paragraphs", str(stats.get('paragraph_count', 'N/A')))
    table.add_row("Emphasis Tags", str(stats.get('emphasis_count', 'N/A')))
    table.add_row("Prosody Tags", str(stats.get('prosody_count', 'N/A')))
    table.add_row("Break Tags", str(stats.get('break_count', 'N/A')))
    table.add_row("Est. Duration", f"{stats.get('estimated_duration_minutes', 0):.1f} minutes")
    
    console.print(table)


def _display_document_info(info: dict) -> None:
    """Display document information."""
    console.print(f"\n[bold]Document Information:[/]")
    
    table = Table(show_header=False)
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="white")
    
    table.add_row("Filename", info['filename'])
    table.add_row("Format", info['format'].upper())
    table.add_row("File Size", f"{info['file_size'] / 1024 / 1024:.1f} MB")
    
    if 'pages' in info:
        table.add_row("Pages", str(info['pages']))
    
    if 'title' in info and info['title']:
        table.add_row("Title", info['title'])
    
    if 'author' in info and info['author']:
        table.add_row("Author", info['author'])
    
    if 'encoding' in info:
        table.add_row("Encoding", info['encoding'])
    
    console.print(table)


if __name__ == "__main__":
    app() 