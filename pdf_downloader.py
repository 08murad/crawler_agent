
import hashlib
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote

import requests
from bs4 import BeautifulSoup
from config import REQUEST_TIMEOUT


MAX_PDF_SIZE = 50 * 1024 * 1024  # 50 MB


def is_pdf_url(url):
    path = urlparse(url).path.lower()
    return path.endswith(".pdf")


def safe_filename(url):
    parsed = urlparse(url)
    original = Path(unquote(parsed.path)).name

    if not original:
        original = "document.pdf"

    original = re.sub(r'[^\w.\- ]', "_", original)

    if not original.lower().endswith(".pdf"):
        original += ".pdf"

    url_hash = hashlib.sha256(url.encode()).hexdigest()[:10]

    return f"{url_hash}_{original}"


def discover_pdf_links(html, page_url):
    soup = BeautifulSoup(html, "lxml")
    pdf_links = set()

    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()

        if not href or href.startswith(("javascript:", "mailto:", "tel:")):
            continue

        absolute_url = urljoin(page_url, href)

        if urlparse(absolute_url).scheme not in ("http", "https"):
            continue

        link_type = anchor.get("type", "").lower()

        if is_pdf_url(absolute_url) or link_type == "application/pdf":
            pdf_links.add(absolute_url)

    return sorted(pdf_links)


def download_pdf(url, output_dir, session, allowed_domains=None):
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        return None

    if allowed_domains is not None:
        if parsed.hostname not in allowed_domains:
            return None

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    filename = safe_filename(url)
    output_path = output_dir / filename

    # Resume-friendly: don't download an existing file again.
    if output_path.exists() and output_path.stat().st_size > 0:
        return str(output_path)

    temp_path = output_path.with_suffix(".part")

    try:
        with session.get(
            url,
            stream=True,
            timeout=5,
            allow_redirects=True
        ) as response:

            response.raise_for_status()

            content_type = response.headers.get(
                "Content-Type", ""
            ).lower()
            response = self.get(
                url,
                timeout=5,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/130.0.0.0 Safari/537.36"
                    ),
                    "Accept": "application/pdf,*/*",
                },
                allow_redirects=True,
                stream=True
            )

            print("\n========== PDF DIAGNOSTICS ==========")
            print("Requested URL:", url)
            print("Final URL:", response.url)
            print("HTTP Status:", response.status_code)
            print("Content-Type:", response.headers.get("Content-Type"))
            print("Content-Length:", response.headers.get("Content-Length"))

            first_bytes = response.raw.read(30, decode_content=True)
            print("First 30 bytes:", repr(first_bytes))

            print("=====================================\n")

            if (
                "application/pdf" not in content_type
                and not is_pdf_url(response.url)
            ):
                return None

            content_length = response.headers.get("Content-Length")

            if content_length and int(content_length) > MAX_PDF_SIZE:
                print(f"[SKIPPED: TOO LARGE] {url}")
                return None

            total_size = 0
            first_chunk = True

            with open(temp_path, "wb") as file:
                for chunk in response.iter_content(chunk_size=8192):
                    if not chunk:
                        continue

                    if first_chunk:
                        if not chunk.startswith(b"%PDF-"):
                            raise ValueError("Response is not a valid PDF")
                        first_chunk = False

                    total_size += len(chunk)

                    if total_size > MAX_PDF_SIZE:
                        raise ValueError("PDF exceeds size limit")

                    file.write(chunk)

            if first_chunk:
                raise ValueError("Empty PDF response")

        temp_path.replace(output_path)

        print(f"[PDF DOWNLOADED] {output_path.name}")
        return str(output_path)

    except Exception as error:
        print(f"[PDF ERROR] {url}: {error}")

        if temp_path.exists():
            temp_path.unlink()

        return None


def download_pdf_links(
    html,
    page_url,
    output_dir,
    session,
    allowed_domains=None
):
    links = discover_pdf_links(html, page_url)
    downloaded = []

    for pdf_url in links:
        result = download_pdf(
            pdf_url,
            output_dir,
            session,
            allowed_domains
        )

        if result:
            downloaded.append(result)

    return downloaded
