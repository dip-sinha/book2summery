# Changelog

## [0.1.1] - 2024-01-XX

### Added
- **Official Ollama Python Client**: Replaced direct HTTP requests with the official `ollama` Python client library
  - Added `ollama>=0.3.0` as a core dependency in `pyproject.toml` and `requirements.txt`
  - Updated `src/llm.py` to use `ollama.Client()` instead of manual HTTP requests
  - Improved error handling with proper `ollama.ResponseError` and `ollama.RequestError` exceptions
  - Better connection management and more robust API interactions

### Changed
- **Enhanced Error Messages**: Ollama connection errors now provide clearer, more helpful error messages
- **Improved Reliability**: The official client provides better retry logic and connection handling
- **Simplified Code**: Removed manual HTTP request construction and JSON parsing

### Technical Details
- `src/llm.py`: Refactored `OllamaClient` class to use `ollama.Client()`
- Connection testing now uses `client.list()` instead of manual `/api/tags` requests
- Chat requests use `client.chat()` instead of manual `/api/chat` posts
- Model information retrieval uses `client.show()` and `client.list()` methods

### Benefits
- More reliable connection handling
- Better error reporting and debugging
- Reduced maintenance burden
- Consistent with Ollama best practices
- Future-proof against API changes

## [0.1.0] - 2024-01-XX

### Initial Release
- Local-only document to narration script pipeline
- Support for PDF, EPUB, and TXT files
- Hierarchical Map-Reduce-Refine summarization
- SSML generation for speech synthesis
- Comprehensive CLI interface
- Extensive test suite
- Full documentation and setup scripts 