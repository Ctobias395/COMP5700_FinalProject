# COMP5700 Final Project

## Team Members
- Name: Cameron Tobias
- Banner ID: 904117007
- Email: cat0109

## Project Description

This project automatically extracts and compares Docker CIS
security requirements across different benchmark versions.
It identifies changes in key data elements and requirements,
maps relevant changes to Hadolint rules, and generates
static analysis results in CSV format.

## LLM Used

Google Gemma-3-1B-IT

The project uses zero-shot, few-shot, and chain-of-thought
prompting techniques to identify key data elements.

## Installation

Python 3.12 and Docker Desktop are required.

pip install -r requirements.txt

docker pull hadolint/hadolint

## Running the Project

python main.py docker-cis-v0.pdf docker-cis-v1.pdf dockerfiles.zip

## Running Tests

python -m pytest tests -v

## Project Components

- extractor.py: PDF extraction and AI processing.
- comparator.py: YAML comparison.
- executor.py: Hadolint rule mapping and analysis.
- main.py: Connects all three components.
- PROMPT.md: Documents the prompting techniques.
- tests/: Contains 13 unit tests.

## Testing Results

All 13 unit tests passed during local testing.

## Current Limitations

The Dockerfile dataset is still pending access.
Full dataset analysis is yet to be verified.
