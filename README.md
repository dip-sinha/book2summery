# Book2Summary

A local-only pipeline that converts long-form documents (PDF/EPUB/TXT) into original 10-15 minute narration scripts using Ollama LLMs.

## Features

- **100% Local Processing**: No cloud APIs, everything runs on your machine
- **Multiple Formats**: Supports PDF, EPUB, and TXT files
- **Intelligent Summarization**: Uses hierarchical Map-Reduce-Refine approach
- **SSML Generation**: Creates speech-optimized markup for narration
- **Legal Compliance**: Ensures transformative summaries, not verbatim copies
- **Configurable**: Extensive configuration options via YAML

## Quick Start

### 1. Install Python

You need Python 3.10 or higher. If you don't have it:

**Option 1: Download from python.org (Recommended)**
1. Go to [python.org/downloads](https://www.python.org/downloads/)
2. Download Python 3.10 or later
3. During installation, **check "Add Python to PATH"**
4. Restart your terminal

**Option 2: Using Package Managers**
```bash
# Windows with winget
winget install Python.Python.3.12

# Windows with Chocolatey
choco install python

# Or install from Microsoft Store
```

### 2. Setup Virtual Environment (Automated)

**PowerShell (Recommended):**
```powershell
# Run the automated setup script
powershell -ExecutionPolicy Bypass -File setup.ps1
```

**Command Prompt:**
```cmd
# Run the batch setup script
setup.bat
```

**Manual Setup:**
```bash
# Create virtual environment
python -m venv venv

# Activate it
# PowerShell:
.\venv\Scripts\Activate.ps1
# Command Prompt:
venv\Scripts\activate.bat
# Git Bash:
source venv/Scripts/activate

# Install dependencies
pip install -e .
```

### 3. Install Ollama

Download and install Ollama from [ollama.ai](https://ollama.ai)

```bash
# Pull a recommended model
ollama pull llama3:8b-instruct

# Or try other models:
# ollama pull mistral:7b
# ollama pull qwen2:7b

# Start Ollama server
ollama serve
```

### 4. Test the Installation

```bash
# Test with the example script
python example.py

# Or try the CLI
book2summary --help
```

### 5. Process a Document

```bash
# Place your document in the inputs folder
# Then run:
book2summary summarize --in inputs/your-book.pdf --out-dir outputs

# Generate SSML version
book2summary ssml --in outputs/script.txt --out outputs/script_ssml.xml
```

## Virtual Environment Management

### Activating the Environment

Each time you want to use Book2Summary, activate the virtual environment:

**PowerShell:**
```powershell
.\venv\Scripts\Activate.ps1
```

**Command Prompt:**
```cmd
venv\Scripts\activate.bat
```

**Git Bash:**
```bash
source venv/Scripts/activate
```

### Deactivating the Environment

When you're done:
```bash
deactivate
```

### Troubleshooting Virtual Environment

**PowerShell Execution Policy Issues:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**Python Not Found:**
- Verify installation: `python --version`
- Check PATH or reinstall Python with "Add to PATH" option

**Permission Errors:**
- Run terminal as Administrator
- Or use: `pip install --user -e .`

## Usage

Book2Summary provides a comprehensive command-line interface for converting documents into narration scripts. Here are all available commands and options:

### Command Overview

```bash
# Main commands
book2summary --help                    # Show help
book2summary summarize [OPTIONS]       # Full pipeline: document → narration script + SSML
book2summary ssml [OPTIONS]           # Convert narration script to SSML
book2summary info [OPTIONS]           # Get document information
book2summary models                   # List available Ollama models
```

### 1. Summarize Command (Full Pipeline)

Convert a document into a complete narration script with SSML output:

**Basic Usage:**
```bash
# Minimal command (uses config.yaml defaults)
book2summary summarize --in inputs/book.pdf --out-dir outputs

# With Python module syntax
python -m src.cli summarize --in inputs/book.pdf --out-dir outputs
```

**All Available Options:**
```bash
book2summary summarize \
  --in inputs/book.pdf \              # Input document (PDF/EPUB/TXT) [REQUIRED]
  --out-dir outputs \                 # Output directory [REQUIRED]
  --model llama3:8b \                 # Ollama model name
  --chunk-chars 4500 \                # Chunk size in characters
  --temperature 0.7 \                 # LLM temperature (0.0-1.0)
  --top-p 0.9 \                       # LLM top-p sampling
  --max-tokens 4096 \                 # Max tokens per LLM request
  --sections-min 4 \                  # Minimum sections in outline
  --sections-max 8 \                  # Maximum sections in outline
  --word-target 1700 \                # Target word count for narration
  --word-max 1900 \                   # Maximum word count for narration
  --save-intermediates \              # Save intermediate files (maps.json, etc.)
  --no-disclaimer \                   # Skip legal disclaimer
  --config config.yaml \             # Custom config file
  --verbose                           # Enable detailed logging
```

**Common Examples:**

```bash
# Quick summary with default settings
book2summary summarize --in inputs/novel.pdf --out-dir outputs

# Customize word count and model
book2summary summarize \
  --in inputs/textbook.pdf \
  --out-dir outputs \
  --model mistral:7b \
  --word-target 2000 \
  --word-max 2200

# Shorter summary with more sections
book2summary summarize \
  --in inputs/article.pdf \
  --out-dir outputs \
  --word-target 1200 \
  --sections-min 6 \
  --sections-max 10

# Academic paper processing
book2summary summarize \
  --in inputs/research-paper.pdf \
  --out-dir outputs \
  --temperature 0.5 \
  --save-intermediates \
  --verbose

# Process EPUB novel
book2summary summarize \
  --in inputs/novel.epub \
  --out-dir outputs \
  --word-target 1800 \
  --sections-min 4 \
  --sections-max 6
```

### 2. SSML Command

Convert an existing narration script to SSML format for text-to-speech:

**Basic Usage:**
```bash
# Convert script to SSML
book2summary ssml --in outputs/script.txt --out outputs/script_ssml.xml

# With custom SSML settings
book2summary ssml \
  --in outputs/script.txt \
  --out outputs/enhanced_script.xml \
  --rate medium \
  --pitch medium \
  --emphasis-limit 8 \
  --paragraph-break 500ms \
  --section-break 1000ms
```

**SSML Options:**
```bash
book2summary ssml \
  --in script.txt \                   # Input narration script [REQUIRED]
  --out script.xml \                  # Output SSML file [REQUIRED]
  --rate medium \                     # Speech rate (slow/medium/fast)
  --pitch medium \                    # Speech pitch (low/medium/high)
  --emphasis-limit 5 \                # Max emphasis tags per section
  --paragraph-break 400ms \           # Break time between paragraphs
  --section-break 800ms               # Break time between sections
```

### 3. Info Command

Get detailed information about a document without processing it:

```bash
# Basic document info
book2summary info inputs/book.pdf

# Detailed analysis
book2summary info inputs/book.pdf --detailed

# Check multiple files
book2summary info inputs/book1.pdf inputs/book2.epub inputs/article.txt
```

### 4. Models Command

List and manage Ollama models:

```bash
# List all available models
book2summary models

# List with details
book2summary models --detailed

# Test connection to specific model
book2summary models --test llama3:8b
```

### Configuration File

All CLI options can be set as defaults in `config.yaml`:

```yaml
llm:
  model: "llama3:8b"               # Default model
  base_url: "http://localhost:11434"
  temperature: 0.7
  top_p: 0.9
  max_tokens: 4096
  timeout: 120
  retry_attempts: 3

processing:
  chunk_size_chars: 4500           # Text chunk size
  chunk_overlap: 200
  sections_min: 4                  # Minimum outline sections
  sections_max: 8                  # Maximum outline sections
  word_target: 1700                # Target narration length
  word_max: 1900                   # Maximum narration length

output:
  disclaimer: true                 # Add legal disclaimer
  timestamp: true                  # Add generation timestamp
  save_intermediates: false        # Save intermediate processing files

ssml:
  default_rate: "medium"
  default_pitch: "medium"
  emphasis_limit: 5
  paragraph_break: "400ms"
  section_break: "800ms"

quality:
  min_words: 1300                  # Minimum acceptable word count
  max_ngram_overlap: 0.15          # Maximum n-gram overlap threshold
```

### Advanced Processing Examples

**Academic Paper:**
```bash
book2summary summarize \
  --in inputs/research-paper.pdf \
  --out-dir outputs/academic \
  --model llama3:8b \
  --temperature 0.5 \
  --word-target 1500 \
  --sections-min 6 \
  --sections-max 8 \
  --save-intermediates \
  --verbose
```

**Fiction Novel:**
```bash
book2summary summarize \
  --in inputs/novel.epub \
  --out-dir outputs/fiction \
  --model mistral:7b \
  --temperature 0.8 \
  --word-target 1800 \
  --sections-min 4 \
  --sections-max 6 \
  --chunk-chars 5000
```

**Technical Documentation:**
```bash
book2summary summarize \
  --in inputs/manual.pdf \
  --out-dir outputs/technical \
  --model qwen2:7b \
  --temperature 0.3 \
  --word-target 2000 \
  --word-max 2200 \
  --sections-min 8 \
  --sections-max 12
```

**Batch Processing:**
```bash
# Process multiple documents
for file in inputs/*.pdf; do
  book2summary summarize --in "$file" --out-dir "outputs/$(basename "$file" .pdf)"
done

# PowerShell version
Get-ChildItem inputs\*.pdf | ForEach-Object {
  book2summary summarize --in $_.FullName --out-dir "outputs\$($_.BaseName)"
}
```

### Pipeline Stages and Outputs

The summarize command runs through these stages:

1. **Ingestion** → `outputs/clean.txt` (cleaned document text)
2. **Chunking** → `outputs/chunks.json` (text segments)
3. **MAP Phase** → `outputs/maps.json` (individual chunk summaries)
4. **REDUCE Phase** → `outputs/outline.json` (structured story outline)
5. **REFINE Phase** → `outputs/script.txt` (final narration script)
6. **SSML Generation** → `outputs/script_ssml.xml` (speech synthesis markup)

**Key Output Files:**
- `script.txt` - Complete narration script (1500-1900 words)
- `script_ssml.xml` - SSML version with speech markup
- `outline.json` - Structured story outline with sections
- `maps.json` - Individual chunk summaries (if --save-intermediates)
- `chunks.json` - Text chunks (if --save-intermediates)
- `clean.txt` - Cleaned source text (if --save-intermediates)

### Error Handling and Troubleshooting

**Common Issues:**

```bash
# Ollama connection error
book2summary models  # Test connection first

# Model not found
ollama pull llama3:8b  # Download required model

# Out of memory
book2summary summarize --chunk-chars 3000 --max-tokens 2048  # Reduce processing size

# Too few/many sections
book2summary summarize --sections-min 3 --sections-max 5  # Adjust section count

# Processing timeout
book2summary summarize --config config.yaml  # Increase timeout in config
```

**Validation Errors:**
- Outline validation requires 3-10 sections
- Scripts must be 1300-1900 words (configurable)
- SSML must be valid XML markup

## Legal Disclaimer

This tool creates **transformative summaries** in the user's own words. It does not copy text verbatim from source materials. All outputs include appropriate disclaimers for educational use.

**Important**: Users are responsible for ensuring their use complies with applicable copyright laws. This tool is intended for:
- Personal educational use
- Creating transformative summaries
- Academic research and study

## Architecture

```
book2summary/
├── src/
│   ├── ingest.py      # Document loading and text extraction
│   ├── clean.py       # Text cleaning and normalization
│   ├── chunk.py       # Intelligent text chunking
│   ├── llm.py         # Ollama LLM interface
│   ├── pipeline.py    # Main processing orchestration
│   ├── ssml.py        # SSML generation
│   ├── io_utils.py    # File operations and validation
│   └── cli.py         # Command-line interface
├── tests/             # Unit tests
├── inputs/            # Place your documents here
├── outputs/           # Generated files appear here
├── venv/              # Virtual environment (after setup)
├── config.yaml        # Configuration settings
├── setup.ps1          # Automated setup (PowerShell)
├── setup.bat          # Automated setup (Command Prompt)
└── requirements.txt   # Alternative dependency file
```

## System Requirements

- **Python**: 3.10 or higher
- **Memory**: 8GB RAM minimum (16GB recommended)
- **Storage**: 2GB free space for models and processing
- **OS**: Windows 10/11, macOS 10.15+, or Linux
- **Ollama**: Local installation required

## Troubleshooting

### Ollama Issues

```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Start Ollama if needed
ollama serve

# List available models
ollama list

# Download a model
ollama pull llama3:8b
```

### Memory Issues

- Use smaller models (7B instead of 13B/70B)
- Reduce `chunk_size_chars` in config
- Process shorter documents
- Close other applications

### Quality Issues

- Adjust `temperature` (0.3-0.9)
- Try different models (mistral:7b, qwen2:7b)
- Modify section targets
- Check source document quality
- Enable `--verbose` to debug processing

### Installation Issues

- Ensure Python 3.10+ is installed and in PATH
- Try running setup scripts as Administrator
- Use `pip install -r requirements.txt` as fallback
- Check that virtual environment is activated
- Verify Ollama is installed and running

### Common CLI Errors

```bash
# Missing required options
Error: Missing option '--in'
# Solution: Always provide input file path

# Model not found
Error: Model 'llama3:8b' not found
# Solution: ollama pull llama3:8b

# Validation errors
Error: List should have at least 4 items after validation
# Solution: LLM generated too few sections, adjust --sections-min

# Permission denied
Error: Permission denied
# Solution: Run as administrator or check file permissions
```

## Performance Tips

- **Model Selection**: 7B models (llama3:8b, mistral:7b) balance speed and quality
- **Chunk Size**: Larger chunks (5000-6000 chars) for technical docs, smaller (3000-4000) for complex texts
- **Temperature**: Lower (0.3-0.5) for factual content, higher (0.7-0.9) for creative summaries
- **Batch Processing**: Process multiple documents in parallel on multi-core systems
- **Intermediate Files**: Use `--save-intermediates` to resume failed processing

## Development

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/

# Format code
black src/ tests/
isort src/ tests/

# Type checking
mypy src/

# Run example
python example.py
```

## License

MIT License - see LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## Support

- **Issues**: Report bugs on GitHub Issues
- **Discussions**: Ask questions in GitHub Discussions
- **Documentation**: Check this README and inline code comments
- **Models**: Refer to [Ollama Model Library](https://ollama.ai/library) 