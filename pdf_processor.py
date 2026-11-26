
import json
import logging
from pathlib import Path

import fitz  # PyMuPDF


logger = logging.getLogger(__name__)

PDF_DIR = Path("exports/pdfs")
MANIFEST_PATH = PDF_DIR / "pdf_manifest.json"


def load_pdf_manifest(manifest_path=MANIFEST_PATH):

    manifest_path = Path(manifest_path)

    if not manifest_path.exists():
        return {}

    try:
        with open(manifest_path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        logger.warning("Could not load PDF manifest: %s", error)
        return {}


def extract_page_ocr(page, languages="ben+eng", dpi=200):
    """OCR fallback for scanned PDF pages."""

    import io
    import pytesseract
    from PIL import Image

    pixmap = page.get_pixmap(dpi=dpi, alpha=False)

    image = Image.open(
        io.BytesIO(pixmap.tobytes("png"))
    )

    return pytesseract.image_to_string(
        image,
        lang=languages
    ).strip()


def extract_pdf_pages(
    pdf_path,
    source_url="",
    use_ocr=True,
    ocr_languages="ben+eng"
):

    pdf_path = Path(pdf_path)
    documents = []

    try:
        with fitz.open(pdf_path) as pdf:

            if pdf.is_encrypted:
                logger.warning("Encrypted PDF skipped: %s", pdf_path.name)
                return documents

            total_pages = len(pdf)

            for page_index, page in enumerate(pdf):

                text = page.get_text(
                    "text",
                    sort=True
                ).strip()

                extraction_method = "text"

                if not text and use_ocr:

                    try:
                        text = extract_page_ocr(
                            page,
                            languages=ocr_languages
                        )

                        if text:
                            extraction_method = "ocr"

                    except ImportError:
                        logger.warning(
                            "OCR dependencies unavailable. "
                            "Skipping OCR for %s",
                            pdf_path.name
                        )

                    except Exception as error:
                        logger.warning(
                            "OCR failed for %s page %d: %s",
                            pdf_path.name,
                            page_index + 1,
                            error
                        )

                if not text:
                    logger.warning(
                        "No text extracted: %s page %d",
                        pdf_path.name,
                        page_index + 1
                    )
                    continue

                documents.append({
                    "text": text,
                    "title": pdf_path.stem,
                    "source_type": "pdf",
                    "source_name": pdf_path.name,
                    "source_path": str(pdf_path.resolve()),
                    "source_url": source_url,
                    "page_number": page_index + 1,
                    "total_pages": total_pages,
                    "file_type": "pdf",
                    "extraction_method": extraction_method
                })

    except Exception as error:
        logger.exception(
            "Could not process PDF %s: %s",
            pdf_path,
            error
        )

    return documents


def process_pdf_directory(
    pdf_dir=PDF_DIR,
    manifest_path=MANIFEST_PATH,
    use_ocr=True,
    ocr_languages="ben+eng"
):

    pdf_dir = Path(pdf_dir)
    manifest = load_pdf_manifest(manifest_path)

    if not pdf_dir.exists():
        logger.warning("PDF directory does not exist: %s", pdf_dir)
        return []

    all_documents = []

    pdf_files = sorted(pdf_dir.rglob("*.pdf"))

    logger.info("Found %d PDF files.", len(pdf_files))

    for pdf_path in pdf_files:

        metadata = manifest.get(pdf_path.name, {})
        source_url = metadata.get("url", "")

        logger.info("Processing PDF: %s", pdf_path.name)

        page_documents = extract_pdf_pages(
            pdf_path,
            source_url=source_url,
            use_ocr=use_ocr,
            ocr_languages=ocr_languages
        )

        all_documents.extend(page_documents)

    logger.info(
        "Extracted text from %d PDF pages.",
        len(all_documents)
    )

    return all_documents


def save_extracted_pdf_text(
    documents,
    output_path="exports/pdf_extracted_text.json"
):

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(
            documents,
            file,
            ensure_ascii=False,
            indent=2
        )

    logger.info("Saved PDF text: %s", output_path)
