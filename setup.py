"""Setup for pgn-reader."""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="pgn-reader",
    version="0.1.0",
    author="Jerrytriple8",
    description="A lightweight Python library for parsing chess PGN files",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/Jerrytriple8/pgn-reader",
    packages=find_packages(),
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "pgn-reader=pgn_reader.cli:main",
        ],
    },
    extras_require={
        "dev": ["pytest", "pytest-cov"],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Games/Entertainment :: Board Games",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "License :: OSI Approved :: MIT License",
    ],
)
