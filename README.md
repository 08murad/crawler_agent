# Website Crawler & Document Extraction Pipeline

A Python-based website crawling and document extraction system designed to collect website content, download linked PDF documents, extract text and structured information, and export the collected data for downstream use in search, analytics, and Retrieval-Augmented Generation (RAG) applications.

---

## 1. Project Overview

This project automates the collection of information from websites.

It can:

- Crawl internal website pages.
- Extract page titles, descriptions, headings, text, tables, and links.
- Discover website URLs through `robots.txt` and XML sitemaps.
- Download PDF documents linked from websites.
- Extract text from downloaded PDFs.
- Store crawl results in a SQLite database.
- Export collected information into multiple formats.
- Prepare website and document content for RAG and vector database integration.

The system is designed to handle large websites while maintaining crawl progress, recording errors, and avoiding repeated processing of completed URLs.

## 2. Main Features

### Website crawling

- Same-domain crawling.
- Configurable maximum page limit.
- Crawl-depth tracking.
- Internal-link discovery.
- Sitemap-based URL discovery.
- `robots.txt` handling.
- HTTP request and browser-based rendering support.
- URL normalization and duplicate handling.

### HTML content extraction

The extraction pipeline is designed to collect:

- Page URL and final URL.
- Page title.
- Meta description.
- Language information.
- Headings.
- Main text content.
- HTML tables.
- Internal and external links.
- Extraction metadata.

### PDF document processing

The PDF subsystem supports:

- Discovering PDF links in HTML pages.
- Downloading original PDF files.
- PDF signature validation.
- Download size restrictions.
- Retry handling.
- Browser-based PDF download fallback.
- PDF download manifest generation.
- Failed-download logging.
- Extracting PDF content for downstream processing.

### Data storage

SQLite is used for persistent storage.

The database maintains:

- Extracted website pages.
- Crawl queue.
- URL processing status.
- Retry attempts.
- Error history.
- Extracted page metadata.

### Data export

The export subsystem is intended to make collected content available in formats suitable for further processing, including:

- JSON
- TXT
- CSV

Additional formats can be added through the exporter module.

### RAG integration

The extracted website and PDF content can be used as source material for:

- Text chunking.
- Embedding generation.
- FAISS indexing.
- Chroma vector storage.
- Semantic search.
- Retrieval-Augmented Generation applications.

---

## 3. Project Structure

```text
prime_ai_assistant/
│
├── main.py
│
├── crawler.py
├── extractor.py
├── pdf_processor.py
├── exporter.py
├── storage.py
├── config.py
├── site_handlers.py
│
├── vector_store.py
│
├── requirements.txt
│
├── data/
│   └── crawler.db
│
├── exports/
│   ├── pdfs/
│   │   ├── pdf_manifest.json
│   │   └── pdf_failures.jsonl
│   │
│   ├── json/
│   ├── txt/
│   └── csv/
│
└── README.md
```

*Note: This is the logical project layout. Actual folder names and output paths depend on your local configuration.*

## 4. Module Responsibilities

| File | Responsibility |
|---|---|
| `main.py` | Application entry point and crawl execution |
| `crawler.py` | Website crawling, URL discovery, and PDF downloading |
| `extractor.py` | HTML content extraction |
| `pdf_processor.py` | PDF text extraction and processing |
| `storage.py` | SQLite database and crawl queue management |
| `exporter.py` | Exporting extracted content |
| `config.py` | Application configuration |
| `site_handlers.py` | Website-specific browser interaction |
| `vector_store.py` | Vector database and RAG-related processing |

## 5. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application |
| Requests | HTTP requests |
| BeautifulSoup | HTML parsing |
| SQLite | Persistent storage |
| Playwright | Browser-based rendering and interaction |
| lxml | HTML/XML parsing |
| PDF processing library | PDF text extraction |
| FAISS / Chroma | Vector search integration |

The exact installed PDF and vector database dependencies should be confirmed in `requirements.txt`.

---

## 6. Installation

### Step 1: Clone or copy the project

```bash
git clone <repository-url>
cd prime_ai_assistant
```

Alternatively, navigate to your existing project directory:

```bash
cd F:\MegaMind\MegaMind_source_code\prime_ai_assistant
```

### Step 2: Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### Step 3: Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Install Playwright browser

If browser rendering is enabled:

```bash
playwright install chromium
```

---

## 7. Configuration

Configure the crawler through `config.py`.

Important settings include:

| Setting | Description |
|---|---|
| `DATABASE_PATH` | SQLite database location |
| `REQUEST_TIMEOUT` | HTTP request timeout |
| `BROWSER_TIMEOUT` | Browser navigation timeout |
| `MAX_PAGES` | Maximum number of pages to crawl |
| `RENDER_MODE` | Browser rendering behavior |
| `USER_AGENT` | HTTP user-agent string |
| `ALLOW_SUBDOMAINS` | Whether subdomains are included |

The exact variable names and available options must match your current `config.py`.

### Crawl rendering modes

The crawler supports different rendering strategies:

- `auto`: Uses HTTP extraction and browser rendering when necessary.
- `always`: Prioritizes browser rendering.
- Request-only mode: Uses direct HTTP requests where configured.

---

## 8. Running the Project

From the project root, execute the application's configured entry point.

For a project configured to start from `main.py`:

```bash
python main.py https://megamind-ai.earth/
```

The crawler uses the given URL with the configured starting parameters and crawl limits.

Make sure the starting URL and database configuration are set correctly before running.

---

## 9. PDF Download and Extraction

Downloaded PDFs are stored under:

```text
exports/pdfs/
```

The PDF subsystem maintains:

```text
pdf_manifest.json
pdf_failures.jsonl
```

The manifest tracks successfully downloaded documents, while the failure log records unsuccessful downloads.

PDF processing follows this general workflow:

1. Discover PDF URLs from website pages and sitemaps.
2. Validate the PDF URL.
3. Download the original document.
4. Validate the PDF file signature.
5. Save the document locally.
6. Extract text from the downloaded PDF.
7. Make the extracted content available for export and RAG processing.

The original PDF and its extracted text are separate outputs.

---

## 10. Database Structure

The SQLite database contains three primary tables.

### `pages`

Stores extracted website content.

Important fields include:

- `url`
- `final_url`
- `status_code`
- `title`
- `description`
- `canonical_url`
- `language`
- `headings`
- `text`
- `tables_data`
- `links`
- `metadata`
- `content_hash`
- `extraction_method`
- `fetched_at`

### `crawl_queue`

Tracks URLs awaiting processing.

Important fields:

- `url`
- `depth`
- `status`
- `attempts`
- `last_error`
- `updated_at`

### `crawl_errors`

Stores crawl errors with timestamps for troubleshooting.

---

## 11. Error Handling and Reliability

The crawler uses persistent queue tracking to maintain crawl progress.

Important reliability mechanisms include:

- HTTP error handling.
- Retry limits.
- PDF download retry handling.
- Failed URL tracking.
- Crawl error logging.
- PDF failure logging.
- Database persistence.

A failed page should not remain permanently pending in the crawl queue. Transient HTTP errors such as 500, 502, 503, and 504 should be retried within configured limits.

The crawl loop should always advance its processing counter, including when a page fails, to prevent an infinite loop.

---

## 12. Exported Data

The exporter can make collected information available in formats appropriate for different workflows.

| Format | Typical use |
|---|---|
| JSON | Structured data and application integration |
| TXT | Text analysis and language-model input |
| CSV | Spreadsheet analysis |
| Original PDF | Document archival and reference |

For RAG applications, retain source URLs and document metadata alongside extracted text. This makes it possible to identify the original source of retrieved information.

---

## 13. RAG Integration Workflow

The collected content can be processed through a downstream RAG pipeline.

```text
Website URLs
     |
     v
Website Crawler
     |
     +----------------------+
     |                      |
     v                      v
HTML Extraction        PDF Download
     |                      |
     v                      v
HTML Text Data         PDF Text Extraction
     |                      |
     +----------+-----------+
                |
                v
        Combined Corpus
                |
                v
          Text Cleaning
                |
                v
          Text Chunking
                |
                v
        Embedding Generation
                |
                v
       Vector Database
          /         \
       FAISS       Chroma
          \         /
                |
                v
         Semantic Retrieval
                |
                v
             LLM
                |
                v
          RAG Response
```

The crawler and extraction modules collect source content. Embedding generation, indexing, and answer generation are downstream processing stages.

---

## 14. Troubleshooting

### HTTP 500 errors

A website may return an internal server error.

Recommended checks:

- Verify whether the website is accessible in a browser.
- Check whether the server blocks automated requests.
- Use bounded retries.
- Review the crawl error log.

### PDF download failures

Possible causes:

- Expired or protected PDF URLs.
- Authentication requirements.
- Server-side restrictions.
- Invalid PDF responses.
- File size exceeding the configured limit.

Check:

```text
exports/pdfs/pdf_failures.jsonl
```

### Browser rendering failures

Check that Chromium is installed:

```bash
playwright install chromium
```

Also verify browser timeout settings and website accessibility.

### Database errors

Check:

- Database directory permissions.
- SQLite database path.
- Available disk space.
- Whether another process is holding a database lock.

### Crawl queue appears stuck

Check the queue status and retry count in SQLite.

Failed URLs should eventually transition to a failed state rather than remaining pending indefinitely.

---

## 15. Responsible Crawling

Use this project only on websites you are authorized to crawl.

- Respect website terms of service.
- Follow applicable `robots.txt` instructions.
- Use reasonable request rates.
- Avoid overloading web servers.
- Respect authentication and access restrictions.
- Do not attempt to bypass access controls.
- Follow applicable copyright and data-protection requirements.

---

## 16. Future Development

Potential improvements include:

- Incremental crawling and content change detection.
- Parallel crawling with controlled concurrency.
- Better OCR for scanned PDFs.
- Bangla and multilingual text normalization.
- Automatic duplicate-document detection.
- Advanced table extraction.
- Metadata-aware RAG chunking.
- Hybrid BM25 and vector search.
- Crawl monitoring dashboard.
- Scheduled crawling.
- Improved recovery from interrupted crawls.

---

## 17. License and Ownership

**Project:** Website Crawler & Document Extraction Pipeline

**Organization:** MegaMind AI Limited

Copyright © 2026 MegaMind AI Limited.

License and redistribution terms should be specified by the project owner.
