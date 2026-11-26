
import argparse
import json
import logging
from pathlib import Path

import config

from crawler import WebsiteCrawler
from pdf_processor import (
    process_pdf_directory,
    save_extracted_pdf_text
)
from vector_store import (
    normalize_web_pages,
    build_vector_store
)
from exporter import export_all_formats


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


def save_web_pages(pages, output_dir):

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "pages.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(
            pages,
            file,
            ensure_ascii=False,
            indent=2
        )

    logger.info("Saved webpage records to %s", output_path)


def main():

    parser = argparse.ArgumentParser(
        description="Website crawler with PDF extraction and multilingual RAG"
    )

    parser.add_argument(
        "url",
        help="Starting website URL"
    )

    parser.add_argument(
        "--max-pages",
        type=int,
        default=None,
        help="Maximum HTML pages to crawl"
    )

    parser.add_argument(
        "--render",
        choices=["auto", "always", "never"],
        default=None,
        help="JavaScript rendering mode"
    )

    parser.add_argument(
        "--vector-db",
        choices=["none", "faiss", "chroma", "both"],
        default="both",
        help="Vector database backend"
    )

    parser.add_argument(
        "--no-ocr",
        action="store_true",
        help="Disable OCR for scanned PDF pages"
    )

    parser.add_argument(
        "--ocr-languages",
        default="ben+eng",
        help="Tesseract languages, e.g. ben+eng or eng"
    )

    args = parser.parse_args()

    output_dir = Path(
        getattr(config, "OUTPUT_DIR", "exports")
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    crawler = WebsiteCrawler(
        start_url=args.url,
        max_pages=args.max_pages,
        render_mode=args.render
    )

    try:
        logger.info("Starting website crawl...")

        pages = crawler.crawl()

    finally:
        crawler.close()

    # -----------------------------------------
    # SAVE WEBSITE DATA
    # -----------------------------------------

    logger.info("Saving extracted webpage data...")

    save_web_pages(
        pages,
        output_dir
    )

    web_documents = normalize_web_pages(
        pages
    )

    logger.info(
        "Website documents ready: %d",
        len(web_documents)
    )

    # -----------------------------------------
    # EXTRACT PDF TEXT
    # -----------------------------------------

    logger.info("Extracting text from downloaded PDFs...")

    pdf_dir = output_dir / "pdfs"

    pdf_documents = process_pdf_directory(
        pdf_dir=pdf_dir,
        manifest_path=pdf_dir / "pdf_manifest.json",
        use_ocr=not args.no_ocr,
        ocr_languages=args.ocr_languages
    )

    save_extracted_pdf_text(
        pdf_documents,
        output_path=output_dir / "pdf_extracted_text.json"
    )

    logger.info(
        "PDF page documents ready: %d",
        len(pdf_documents)
    )

    # -----------------------------------------
    # COMBINE BOTH SOURCES
    # -----------------------------------------

    all_documents = web_documents + pdf_documents

    logger.info(
        "Total source documents: %d",
        len(all_documents)
    )

    # -----------------------------------------
    # EXPORT ALL EXTRACTED DATA
    # -----------------------------------------

    logger.info("Exporting extracted data into multiple formats...")

    export_summary = export_all_formats(
        web_pages=pages,
        pdf_documents=pdf_documents,
        output_dir=output_dir / "extracted_data",

        # Optional: use a Bengali-compatible TTF font.
        # Example: "fonts/NotoSansBengali-Regular.ttf"
        pdf_font_path="fonts/NotoSansBengali-VariableFont_wdth,wght.ttf"
    )

    logger.info("Export summary: %s", export_summary)


    # -----------------------------------------
    # BUILD VECTOR DATABASE
    # -----------------------------------------

    if args.vector_db != "none":

        logger.info(
            "Building vector database: %s",
            args.vector_db
        )

        total_chunks = build_vector_store(
            documents=all_documents,
            output_dir=output_dir / "vector_store",
            backend=args.vector_db
        )

        logger.info(
            "Total indexed chunks: %d",
            total_chunks
        )

    logger.info("All processing completed successfully.")


if __name__ == "__main__":
    main()
