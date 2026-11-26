
import csv
import json
import html
import logging

from pathlib import Path

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


logger = logging.getLogger(__name__)


# ---------------------------------------------------------
# GENERAL HELPERS
# ---------------------------------------------------------

def get_text(item):
    """Convert common extracted content structures to text."""

    if item is None:
        return ""

    if isinstance(item, str):
        return item

    if isinstance(item, dict):
        return str(
            item.get("text")
            or item.get("content")
            or item.get("title")
            or ""
        )

    if isinstance(item, list):
        return "\n".join(
            get_text(value) for value in item
        )

    return str(item)


def json_string(value):
    """Serialize nested fields safely for CSV and Excel."""

    return json.dumps(
        value if value is not None else [],
        ensure_ascii=False
    )


def make_page_records(web_pages):
    """Flatten website page records."""

    records = []

    for page in web_pages:

        records.append({
            "source_type": "html",
            "title": page.get("title", ""),
            "source_name": page.get("title", ""),
            "url": page.get("url", ""),
            "page_number": "",
            "text": page.get("text", "") or page.get("content", ""),
            "headings": json_string(page.get("headings", [])),
            "links": json_string(page.get("links", [])),
            "tables": json_string(page.get("tables", [])),
            "metadata": json_string(page.get("metadata", {}))
        })

    return records


def make_pdf_records(pdf_documents):
    """Flatten PDF page records."""

    records = []

    for document in pdf_documents:

        records.append({
            "source_type": "pdf",
            "title": document.get("title", ""),
            "source_name": document.get("source_name", ""),
            "url": document.get("source_url", ""),
            "page_number": document.get("page_number", ""),
            "text": document.get("text", ""),
            "headings": "",
            "links": "",
            "tables": "",
            "metadata": json_string({
                "source_path": document.get("source_path", ""),
                "total_pages": document.get("total_pages", ""),
                "extraction_method": document.get(
                    "extraction_method", "text"
                )
            })
        })

    return records


def make_table_records(web_pages):
    """Flatten website tables into one row per table cell."""

    records = []

    for page in web_pages:

        page_url = page.get("url", "")
        page_title = page.get("title", "")

        for table_index, table in enumerate(
            page.get("tables", []) or []
        ):

            rows = table.get("rows", [])

            for row_index, row in enumerate(rows):

                cells = row.get("cells", [])

                for column_index, cell in enumerate(cells):

                    if isinstance(cell, dict):
                        cell_text = cell.get("text", "")
                        colspan = cell.get("colspan", 1)
                        rowspan = cell.get("rowspan", 1)
                        cell_type = cell.get("type", "")
                    else:
                        cell_text = str(cell)
                        colspan = 1
                        rowspan = 1
                        cell_type = ""

                    records.append({
                        "page_title": page_title,
                        "page_url": page_url,
                        "table_index": table_index,
                        "table_caption": table.get("caption", ""),
                        "row_index": row_index,
                        "column_index": column_index,
                        "cell_text": cell_text,
                        "cell_type": cell_type,
                        "colspan": colspan,
                        "rowspan": rowspan
                    })

    return records


# ---------------------------------------------------------
# JSON EXPORT
# ---------------------------------------------------------

def export_json(data, output_path):

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2,
            default=str
        )

    logger.info("JSON exported: %s", output_path)


# ---------------------------------------------------------
# TXT EXPORT
# ---------------------------------------------------------

def export_txt(records, output_path):

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as file:

        for index, record in enumerate(records, 1):

            file.write("=" * 90 + "\n")
            file.write(f"RECORD {index}\n")
            file.write("=" * 90 + "\n")

            file.write(
                f"Source type: {record.get('source_type', '')}\n"
            )

            file.write(
                f"Title: {record.get('title', '')}\n"
            )

            file.write(
                f"Source name: {record.get('source_name', '')}\n"
            )

            file.write(
                f"URL: {record.get('url', '')}\n"
            )

            if record.get("page_number") != "":
                file.write(
                    f"PDF page: {record.get('page_number')}\n"
                )

            file.write("\nCONTENT\n")
            file.write("-" * 90 + "\n")
            file.write(record.get("text", "") or "")
            file.write("\n\n")

    logger.info("TXT exported: %s", output_path)


# ---------------------------------------------------------
# CSV EXPORT
# ---------------------------------------------------------

def export_csv(records, output_path):

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if not records:
        logger.warning("No records available for CSV: %s", output_path)
        return

    # utf-8-sig improves compatibility with Excel and Bangla text.
    dataframe = pd.DataFrame(records)

    dataframe.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig",
        quoting=csv.QUOTE_ALL
    )

    logger.info("CSV exported: %s", output_path)


# ---------------------------------------------------------
# MARKDOWN EXPORT
# ---------------------------------------------------------

def export_markdown(records, output_path):

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as file:

        file.write("# Website and PDF Extracted Content\n\n")

        for index, record in enumerate(records, 1):

            file.write(f"## {index}. {record.get('title', 'Untitled')}\n\n")

            file.write(
                f"- **Source type:** {record.get('source_type', '')}\n"
            )

            file.write(
                f"- **Source name:** {record.get('source_name', '')}\n"
            )

            file.write(
                f"- **URL:** {record.get('url', '')}\n"
            )

            if record.get("page_number") != "":
                file.write(
                    f"- **PDF page:** {record.get('page_number')}\n"
                )

            file.write("\n### Extracted Text\n\n")
            file.write(record.get("text", "") or "")
            file.write("\n\n---\n\n")

    logger.info("Markdown exported: %s", output_path)


# ---------------------------------------------------------
# HTML EXPORT
# ---------------------------------------------------------

def export_html(records, output_path):

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as file:

        file.write("""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Website and PDF Extracted Content</title>
<style>
body {
    font-family: Arial, sans-serif;
    max-width: 1100px;
    margin: 30px auto;
    padding: 20px;
    line-height: 1.7;
}
article {
    border-bottom: 1px solid #ddd;
    padding: 20px 0;
}
.metadata {
    color: #555;
    font-size: 14px;
}
.content {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}
</style>
</head>
<body>
<h1>Website and PDF Extracted Content</h1>
""")

        for index, record in enumerate(records, 1):

            title = html.escape(
                str(record.get("title", "Untitled"))
            )

            text = html.escape(
                record.get("text", "") or ""
            )

            url = html.escape(
                str(record.get("url", ""))
            )

            source_type = html.escape(
                str(record.get("source_type", ""))
            )

            file.write("<article>")
            file.write(f"<h2>{index}. {title}</h2>")

            file.write(
                f"<p class='metadata'>Source type: {source_type}</p>"
            )

            file.write(
                f"<p class='metadata'>URL: {url}</p>"
            )

            if record.get("page_number") != "":
                file.write(
                    f"<p class='metadata'>PDF page: "
                    f"{html.escape(str(record.get('page_number')))}</p>"
                )

            file.write(
                f"<div class='content'>{text}</div>"
            )

            file.write("</article>")

        file.write("</body></html>")

    logger.info("HTML exported: %s", output_path)


# ---------------------------------------------------------
# EXCEL EXPORT
# ---------------------------------------------------------

def export_excel(
    web_pages,
    pdf_documents,
    all_records,
    table_records,
    output_path
):

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(
        output_path,
        engine="openpyxl"
    ) as writer:

        pd.DataFrame(
            make_page_records(web_pages)
        ).to_excel(
            writer,
            sheet_name="Website Pages",
            index=False
        )

        pd.DataFrame(
            make_pdf_records(pdf_documents)
        ).to_excel(
            writer,
            sheet_name="PDF Pages",
            index=False
        )

        pd.DataFrame(
            all_records
        ).to_excel(
            writer,
            sheet_name="All Content",
            index=False
        )

        pd.DataFrame(
            table_records
        ).to_excel(
            writer,
            sheet_name="Table Cells",
            index=False
        )

    logger.info("Excel exported: %s", output_path)


# ---------------------------------------------------------
# PDF REPORT
# ---------------------------------------------------------

def export_pdf_report(
    records,
    output_path,
    font_path=None
):

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    font_name = "Helvetica"

    if font_path and Path(font_path).exists():

        pdfmetrics.registerFont(
            TTFont("CustomUnicodeFont", str(font_path))
        )

        font_name = "CustomUnicodeFont"

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontName=font_name,
        alignment=TA_CENTER,
        fontSize=18,
        leading=24
    )

    heading_style = ParagraphStyle(
        "SourceHeading",
        parent=styles["Heading2"],
        fontName=font_name,
        fontSize=13,
        leading=18
    )

    body_style = ParagraphStyle(
        "ContentBody",
        parent=styles["BodyText"],
        fontName=font_name,
        fontSize=9,
        leading=14,
        splitLongWords=True
    )

    story = [
        Paragraph(
            "Website and PDF Extracted Content",
            title_style
        ),
        Spacer(1, 20)
    ]

    for index, record in enumerate(records, 1):

        title = html.escape(
            str(record.get("title", "Untitled"))
        )

        source_type = html.escape(
            str(record.get("source_type", ""))
        )

        url = html.escape(
            str(record.get("url", ""))
        )

        text = html.escape(
            record.get("text", "") or ""
        ).replace("\n", "<br/>")

        story.append(
            Paragraph(
                f"{index}. {title}",
                heading_style
            )
        )

        story.append(
            Paragraph(
                f"Source type: {source_type}<br/>URL: {url}",
                body_style
            )
        )

        if record.get("page_number") != "":
            story.append(
                Paragraph(
                    f"PDF page: {record.get('page_number')}",
                    body_style
                )
            )

        story.append(Spacer(1, 8))

        story.append(
            Paragraph(text or "(No text)", body_style)
        )

        story.append(Spacer(1, 18))

    doc.build(story)

    logger.info("PDF report exported: %s", output_path)


# ---------------------------------------------------------
# MASTER EXPORT FUNCTION
# ---------------------------------------------------------

def export_all_formats(
    web_pages,
    pdf_documents,
    output_dir="exports",
    pdf_font_path=None
):

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    web_records = make_page_records(web_pages)
    pdf_records = make_pdf_records(pdf_documents)

    all_records = web_records + pdf_records

    table_records = make_table_records(web_pages)

    # JSON: complete source records.
    export_json(
        {
            "website_pages": web_pages,
            "pdf_pages": pdf_documents,
            "table_cells": table_records
        },
        output_dir / "all_extracted_data.json"
    )

    # TXT.
    export_txt(
        all_records,
        output_dir / "all_extracted_data.txt"
    )

    # CSV.
    export_csv(
        all_records,
        output_dir / "all_extracted_data.csv"
    )

    export_csv(
        table_records,
        output_dir / "website_tables.csv"
    )

    export_csv(
        web_records,
        output_dir / "website_pages.csv"
    )

    export_csv(
        pdf_records,
        output_dir / "pdf_pages.csv"
    )

    # Markdown.
    export_markdown(
        all_records,
        output_dir / "all_extracted_data.md"
    )

    # HTML.
    export_html(
        all_records,
        output_dir / "all_extracted_data.html"
    )

    # Excel.
    export_excel(
        web_pages,
        pdf_documents,
        all_records,
        table_records,
        output_dir / "all_extracted_data.xlsx"
    )

    # PDF report.
    export_pdf_report(
        all_records,
        output_dir / "all_extracted_data_report.pdf",
        font_path=pdf_font_path
    )

    logger.info("All export formats generated successfully.")

    return {
        "total_web_pages": len(web_pages),
        "total_pdf_pages": len(pdf_documents),
        "total_records": len(all_records),
        "total_table_cells": len(table_records),
        "output_directory": str(output_dir.resolve())
    }
