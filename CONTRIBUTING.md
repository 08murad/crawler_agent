# Contributing to Website Crawler & Document Extraction Pipeline

Thank you for your interest in contributing to the Website Crawler & Document Extraction Pipeline.

We welcome contributions that improve the crawler's reliability, website compatibility, document extraction accuracy, export functionality, performance, security, and integration with Retrieval-Augmented Generation (RAG) systems.

This document explains how to contribute to the project.

## 1. Code of Conduct

All contributors are expected to:

- Be respectful and professional.
- Communicate constructively.
- Welcome different perspectives and technical approaches.
- Provide clear and useful feedback.
- Avoid abusive, discriminatory, or inappropriate behavior.

## 2. What You Can Contribute

Contributions are welcome in the following areas:

### Web Crawling
- Improve URL discovery and normalization.
- Add support for different website structures.
- Improve sitemap parsing.
- Improve robots.txt compliance.
- Optimize crawling performance.
- Improve handling of redirects and HTTP errors.

### PDF and Document Processing
- Improve PDF downloading and validation.
- Improve PDF text extraction.
- Support scanned PDFs and OCR.
- Improve extraction of tables, headings, and metadata.
- Add support for DOCX, XLSX, CSV, and other document formats.

### Data Extraction and Export
- Improve HTML content extraction.
- Improve structured data extraction.
- Add new export formats.
- Improve JSON, TXT, and CSV exports.
- Improve encoding and multilingual text handling.

### Storage and Database
- Improve SQLite storage.
- Optimize database queries.
- Improve crawl-state management.
- Add database migration support.
- Improve duplicate detection and content hashing.

### RAG Integration
- Improve document chunking.
- Add embedding model integrations.
- Improve FAISS or Chroma vector-store integration.
- Improve metadata-based retrieval.
- Support multilingual retrieval.

### Security and Reliability
- Fix security vulnerabilities.
- Improve URL validation and SSRF protection.
- Improve file validation and storage safety.
- Improve exception handling and retry mechanisms.
- Add automated tests and logging.

## 3. Getting Started

### Prerequisites

Before contributing, make sure you have:

- Python 3.10 or later (use the version specified by the project configuration if different).
- Git.
- pip.
- A basic understanding of Python, HTTP requests, HTML parsing, and document processing.

Optional dependencies may be required for browser-based crawling and PDF processing.

### Fork the Repository

1. Fork the project repository on GitHub.
2. Clone your fork:

```bash
git clone https://github.com/YOUR-USERNAME/REPOSITORY-NAME.git
```

3. Navigate to the project directory:

```bash
cd REPOSITORY-NAME
```

### Create a Virtual Environment

Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

Linux/macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

If browser-based crawling is required, install the configured Playwright browser:

```bash
playwright install chromium
```

## 4. Development Workflow

Follow this workflow when submitting a contribution.

### Step 1: Create a Branch

Use a descriptive branch name:

```bash
git checkout -b feature/pdf-ocr-support
```

Examples:

- `feature/new-export-format`
- `feature/docx-extraction`
- `fix/pdf-download-timeout`
- `fix/crawler-retry-loop`
- `docs/update-installation-guide`
- `test/storage-unit-tests`

### Step 2: Make Your Changes

Keep changes focused and maintainable.

Recommended practices:

- Follow the existing project architecture.
- Use meaningful variable and function names.
- Avoid unnecessary changes to unrelated modules.
- Keep functions small and reusable.
- Handle exceptions explicitly.
- Add logging where it improves debugging.
- Avoid hardcoded credentials, API keys, and machine-specific paths.
- Preserve compatibility with existing functionality unless a breaking change is necessary.

### Step 3: Add or Update Tests

Contributions should include tests where practical.

Test relevant functionality, including:

- URL normalization and validation.
- HTTP request failures and retry handling.
- HTML extraction.
- PDF downloading and validation.
- PDF text extraction.
- Database operations.
- Duplicate URL handling.
- Export generation.
- Invalid or unsupported document handling.

Run the project's available tests before submitting:

```bash
pytest
```

If the repository does not yet contain a test suite, include reproducible manual testing steps in your pull request.

### Step 4: Check Your Changes

Check Python syntax:

```bash
python -m compileall .
```

Review your Git changes:

```bash
git status
git diff
```

Make sure you do not accidentally commit:

- API keys or passwords.
- Personal information.
- Local database files.
- Temporary crawler outputs.
- Large downloaded document collections.
- Virtual environments.
- Unrelated generated files.

### Step 5: Commit Your Changes

Use clear and descriptive commit messages.

Examples:

```bash
git add .
git commit -m "Add PDF text extraction support"
```

Recommended commit prefixes:

| Prefix | Purpose |
|---|---|
| `feat:` | New feature |
| `fix:` | Bug fix |
| `docs:` | Documentation |
| `test:` | Tests |
| `refactor:` | Code restructuring |
| `perf:` | Performance improvement |
| `security:` | Security improvement |
| `chore:` | Maintenance |

### Step 6: Push Your Branch

```bash
git push origin feature/pdf-ocr-support
```

### Step 7: Open a Pull Request

Submit a pull request against the main development branch.

Include:

- A clear title.
- A description of the problem.
- An explanation of your implementation.
- Relevant screenshots or logs, where useful.
- Testing steps and results.
- Related issue numbers, if applicable.

## 5. Coding Standards

Please follow these conventions when writing Python code.

### Python Style

- Follow PEP 8 where practical.
- Use four spaces for indentation.
- Use descriptive names.
- Add docstrings to important classes and functions.
- Use type hints where appropriate.
- Avoid unnecessary global variables.
- Prefer reusable functions over duplicated code.

Example:

```python
def extract_pdf_text(pdf_path: str) -> str:
    """
    Extract text content from a PDF document.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        Extracted text from the PDF.
    """
    # Implement PDF extraction logic here.
    return ""
```

### Error Handling

- Handle network failures gracefully.
- Use bounded retries with appropriate delays.
- Avoid silently ignoring unexpected exceptions.
- Ensure failed operations do not leave the crawler in an infinite loop.
- Record meaningful error messages in logs.

### File Handling

- Validate downloaded files before processing.
- Use safe file paths.
- Avoid overwriting unrelated files.
- Set reasonable file-size limits.
- Handle corrupted or unsupported documents gracefully.

## 6. Pull Request Guidelines

Before submitting a pull request, ensure that:

- [ ] The change addresses a specific issue or improvement.
- [ ] Existing functionality is preserved where possible.
- [ ] New functionality includes appropriate tests.
- [ ] Relevant documentation is updated.
- [ ] No credentials or sensitive information are included.
- [ ] The code passes available syntax and test checks.
- [ ] The pull request description explains the changes.
- [ ] Breaking changes are clearly identified.

Pull requests may require revisions before they are accepted.

## 7. Reporting Bugs

If you discover a bug, open a GitHub issue with:

1. A clear and descriptive title.
2. Steps to reproduce the problem.
3. Expected behavior.
4. Actual behavior.
5. Python and operating system versions.
6. Relevant error messages or traceback.
7. A minimal example, where possible.

Do not include API keys, credentials, private documents, or confidential information in public issues.

For security vulnerabilities, follow the separate [SECURITY.md](SECURITY.md) policy instead of opening a public issue.

## 8. Feature Requests

Feature requests should explain:

- The problem or limitation.
- The proposed functionality.
- Why the feature would be useful.
- Possible implementation approaches, if known.
- Any compatibility or performance considerations.

Examples include:

- OCR support for scanned PDF documents.
- DOCX and XLSX extraction.
- Improved Bangla and multilingual text processing.
- Additional export formats.
- Advanced crawling controls.
- FAISS and Chroma integration improvements.

## 9. Documentation Contributions

Documentation improvements are welcome.

You can contribute by:

- Improving installation instructions.
- Adding usage examples.
- Documenting configuration options.
- Explaining module responsibilities.
- Adding troubleshooting guidance.
- Documenting new extraction and export formats.
- Improving API and developer documentation.

Keep documentation accurate and consistent with the actual implementation.

## 10. Responsible Crawling

Contributors must ensure that crawler-related changes support responsible web crawling.

- Respect website robots.txt policies.
- Follow applicable website terms and access restrictions.
- Use reasonable request rates.
- Avoid unnecessary repeated requests.
- Respect server response codes and retry limits.
- Do not bypass authentication or access controls.
- Do
