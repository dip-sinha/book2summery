"""
Legacy setup.py for Book2Summary.
Use 'pip install -e .' to install in development mode.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read the README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding='utf-8')

setup(
    name="book2summary",
    version="0.1.0",
    description="Local-only pipeline to convert documents into narration scripts using Ollama",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Book2Summary Team",
    author_email="team@book2summary.dev",
    url="https://github.com/book2summary/book2summary",
    package_dir={"book2summary": "src"},
    packages=find_packages(where="src"),
    python_requires=">=3.10",
    install_requires=[
        "pymupdf>=1.23.0",
        "pdfminer.six>=20231228", 
        "ebooklib>=0.18",
        "lxml>=4.9.0",
        "pydantic>=2.0.0",
        "typer>=0.9.0",
        "rich>=13.0.0",
        "pyyaml>=6.0",
        "requests>=2.31.0",
        "regex>=2023.10.3",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "black>=23.0.0",
            "isort>=5.12.0",
            "mypy>=1.5.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "book2summary=book2summary.cli:app",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Text Processing :: Linguistic",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
    keywords="nlp summarization text-processing ollama llm pdf epub",
) 