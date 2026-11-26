
import re
import hashlib

from urllib.parse import urljoin
from bs4 import BeautifulSoup, Comment


def extract_page(html, url):

    soup = BeautifulSoup(html, "lxml")

    # Remove comments
    for comment in soup.find_all(
        string=lambda x: isinstance(x, Comment)
    ):
        comment.extract()

    # Page metadata
    title = (
        soup.title.get_text(" ", strip=True)
        if soup.title else ""
    )

    description_tag = soup.find(
        "meta",
        attrs={"name": "description"}
    )

    description = (
        description_tag.get("content", "")
        if description_tag else ""
    )

    canonical_tag = soup.find(
        "link",
        rel=lambda x: x and "canonical" in x
    )

    canonical = (
        urljoin(url, canonical_tag.get("href", ""))
        if canonical_tag else ""
    )

    language = (
        soup.html.get("lang", "")
        if soup.html else ""
    )

    # Headings
    headings = []

    for tag in soup.find_all(
        ["h1", "h2", "h3", "h4", "h5", "h6"]
    ):

        headings.append({
            "level": tag.name,
            "text": tag.get_text(" ", strip=True)
        })

    # Preserve visible content across the page
    for tag in soup([
        "script",
        "style",
        "noscript",
        "template"
    ]):
        tag.decompose()

    for tag in soup.find_all(attrs={"hidden": True}):
        tag.decompose()

    for tag in soup.find_all(style=True):

        style = re.sub(
            r"\s+", "", tag.get("style", "")
        ).lower()

        if (
            "display:none" in style
            or "visibility:hidden" in style
        ):
            tag.decompose()

    # Structured links
    links = []

    for a in soup.find_all("a", href=True):

        links.append({
            "text": a.get_text(" ", strip=True),
            "url": urljoin(url, a["href"]),
            "title": a.get("title", ""),
            "rel": a.get("rel", [])
        })

    # Structured table extraction
    tables = []

    for index, table in enumerate(
        soup.find_all("table"),
        start=1
    ):

        rows = []

        caption = table.find("caption")

        caption_text = (
            caption.get_text(" ", strip=True)
            if caption else ""
        )

        for tr in table.find_all("tr"):

            cells = []

            for cell in tr.find_all(
                ["th", "td"],
                recursive=False
            ):

                cells.append({

                    "type": cell.name,

                    "text": cell.get_text(
                        " ",
                        strip=True
                    ),

                    "colspan": int(
                        cell.get("colspan", 1)
                    ),

                    "rowspan": int(
                        cell.get("rowspan", 1)
                    ),

                    "scope": cell.get("scope", "")

                })

            if cells:
                rows.append(cells)

        tables.append({

            "table_number": index,

            "caption": caption_text,

            "id": table.get("id", ""),

            "class": table.get("class", []),

            "rows": rows

        })

    # Metadata
    metadata = {}

    for meta in soup.find_all("meta"):

        key = (
            meta.get("name")
            or meta.get("property")
            or meta.get("http-equiv")
        )

        value = meta.get("content")

        if key and value:
            metadata[key] = value

    # Complete visible text
    body = soup.body or soup

    text = body.get_text(
        separator="\n",
        strip=True
    )

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text
    )

    text = re.sub(
        r"[ \t]+\n",
        "\n",
        text
    ).strip()

    content_hash = hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()

    return {

        "url": url,

        "title": title,

        "description": description,

        "canonical_url": canonical,

        "language": language,

        "headings": headings,

        "text": text,

        "tables": tables,

        "links": links,

        "metadata": metadata,

        "content_hash": content_hash

    }
