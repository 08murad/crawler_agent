
import hashlib
import json
import logging
import re
import time
import xml.etree.ElementTree as ET

from pathlib import Path
from urllib.parse import urljoin, urlparse, urldefrag, unquote
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

import config
from storage import Storage
from extractor import extract_page
from site_handlers import get_site_config, interact_with_page


logger = logging.getLogger(__name__)

PDF_DIR = Path("exports/pdfs")
PDF_MANIFEST = PDF_DIR / "pdf_manifest.json"
PDF_FAILURE_LOG = PDF_DIR / "pdf_failures.jsonl"
MAX_PDF_SIZE = 50 * 1024 * 1024
MAX_SITEMAP_DEPTH = 3
PDF_MAX_RETRIES = 2
PDF_RETRY_DELAY = 1
PDF_HTTP_TIMEOUT = (5, 12)  # connect timeout, per-read timeout
PDF_BROWSER_TIMEOUT_MS = 12000
PDF_CHUNK_SIZE = 8192
PDF_SIGNATURE_SEARCH_BYTES = 1024


def normalize_url(url):
    if not url:
        return None

    url = url.strip()
    url, _ = urldefrag(url)

    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return None

    return url


def is_pdf_url(url):
    return urlparse(url).path.lower().endswith(".pdf")


def safe_pdf_filename(url):
    parsed = urlparse(url)
    name = Path(unquote(parsed.path)).name or "document.pdf"

    name = re.sub(r"[^\w.\- ]", "_", name)

    if not name.lower().endswith(".pdf"):
        name += ".pdf"

    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:10]
    return f"{digest}_{name}"


class WebsiteCrawler:

    def __init__(self, start_url, max_pages=None, render_mode=None):

        self.start_url = normalize_url(start_url)

        if not self.start_url:
            raise ValueError("Invalid starting URL")

        self.start_domain = urlparse(self.start_url).hostname.lower()

        self.max_pages = (
            max_pages if max_pages is not None
            else getattr(config, "MAX_PAGES", 500)
        )

        self.render_mode = (
            render_mode if render_mode is not None
            else getattr(config, "RENDER_MODE", "auto")
        )

        self.user_agent = getattr(
            config, "USER_AGENT", "WebsiteResearchCrawler/1.0"
        )

        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": self.user_agent
        })

        self.storage = Storage(config.DATABASE_PATH)

        self.robots = None
        self.last_request_time = 0
        self.visited = set()
        self.downloaded_pdfs = set()

        self.pdf_dir = PDF_DIR
        self.pdf_dir.mkdir(parents=True, exist_ok=True)

        self.browser = None
        self.playwright = None

        self.storage.add_url(self.start_url, depth=0)

        logger.info("Crawler initialized: %s", self.start_url)

    # --------------------------------------------------
    # ROBOTS AND DOMAIN RULES
    # --------------------------------------------------

    def load_robots(self):

        robots_url = urljoin(self.start_url, "/robots.txt")
        parser = RobotFileParser()
        parser.set_url(robots_url)

        try:
            response = self.session.get(
                robots_url,
                timeout=getattr(config, "REQUEST_TIMEOUT", 30)
            )

            if response.status_code == 200:
                parser.parse(response.text.splitlines())
            elif response.status_code in (401, 403):
                parser.parse(["User-agent: *", "Disallow: /"])
            else:
                parser.parse([])

        except requests.RequestException as error:
            logger.warning("Could not retrieve robots.txt: %s", error)
            parser.parse(["User-agent: *", "Disallow: /"])

        self.robots = parser

    def allowed(self, url):

        parsed = urlparse(url)

        if parsed.scheme not in ("http", "https"):
            return False

        hostname = (parsed.hostname or "").lower()

        if getattr(config, "INCLUDE_SUBDOMAINS", False):
            domain_ok = (
                hostname == self.start_domain
                or hostname.endswith("." + self.start_domain)
            )
        else:
            domain_ok = hostname == self.start_domain

        if not domain_ok:
            return False

        if getattr(config, "RESPECT_ROBOTS", True):
            if self.robots is None:
                self.load_robots()

            if not self.robots.can_fetch(self.user_agent, url):
                return False

        return True

    # --------------------------------------------------
    # RATE LIMITING AND HTTP
    # --------------------------------------------------

    def rate_limit(self):

        delay = getattr(config, "REQUEST_DELAY", 1.0)
        elapsed = time.time() - self.last_request_time

        if elapsed < delay:
            time.sleep(delay - elapsed)

        self.last_request_time = time.time()

    def fetch_requests(self, url):
        max_attempts = 2
        timeout = (5, 15)

        for attempt in range(1, max_attempts + 1):
            self.rate_limit()

            try:
                response = self.session.get(
                    url,
                    timeout=timeout,
                    allow_redirects=True
                )

                response.raise_for_status()

                final_url = normalize_url(response.url)

                if not final_url or not self.allowed(final_url):
                    logger.warning(
                        "Redirect outside crawl scope: %s",
                        response.url
                    )
                    return None

                return response

            except requests.exceptions.HTTPError as error:
                status = (
                    error.response.status_code
                    if error.response is not None else None
                )

                logger.error(
                    "HTTP %s for %s (attempt %d/%d)",
                    status, url, attempt, max_attempts
                )

                if status not in (500, 502, 503, 504):
                    return None

            except requests.exceptions.Timeout as error:
                logger.error(
                    "Timeout for %s (attempt %d/%d): %s",
                    url, attempt, max_attempts, error
                )

            except requests.exceptions.RequestException as error:
                logger.error("Request failed for %s: %s", url, error)
                return None

            if attempt < max_attempts:
                time.sleep(attempt * 2)

        logger.error("[REQUEST FAILED] %s", url)
        return None

    # --------------------------------------------------
    # PLAYWRIGHT
    # --------------------------------------------------

    def fetch_browser(self, url):

        try:
            from playwright.sync_api import sync_playwright

            if self.playwright is None:
                self.playwright = sync_playwright().start()
                self.browser = self.playwright.chromium.launch(headless=True)

            page = self.browser.new_page(user_agent=self.user_agent)

            page.set_default_timeout(
                getattr(config, "BROWSER_TIMEOUT", 30000)
            )

            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_timeout(1500)

            domain = urlparse(url).hostname
            handler_config = get_site_config(domain)

            interact_with_page(page, handler_config)

            scroll_count = getattr(
                config, "PLAYWRIGHT_SCROLL_COUNT", 5
            )

            for _ in range(scroll_count):
                page.evaluate(
                    "window.scrollTo(0, document.body.scrollHeight)"
                )
                page.wait_for_timeout(500)

            result = {
                "url": page.url,
                "html": page.content()
            }

            page.close()

            final_url = normalize_url(result["url"])

            if not final_url or not self.allowed(final_url):
                return None

            result["url"] = final_url
            return result

        except Exception as error:
            logger.error("Playwright failed for %s: %s", url, error)
            return None

    # --------------------------------------------------
    # FETCH PAGE OR DIRECT PDF
    # --------------------------------------------------

    def fetch_page(self, url):

        if self.render_mode == "always":
            browser_result = self.fetch_browser(url)
            if browser_result:
                return browser_result

        response = self.fetch_requests(url)

        if response is None:
            return None

        content_type = response.headers.get("Content-Type", "").lower()

        if "application/pdf" in content_type or is_pdf_url(response.url):
            self.download_pdf(response.url)
            return None

        if (
            "text/html" not in content_type
            and "application/xhtml+xml" not in content_type
        ):
            logger.info("Skipping non-HTML resource: %s", url)
            return None

        html = response.text

        if self.render_mode == "auto":

            soup = BeautifulSoup(html, "lxml")
            visible_text = soup.get_text(" ", strip=True)
            scripts = soup.find_all("script")

            if len(visible_text) < 300 and len(scripts) > 5:
                browser_result = self.fetch_browser(url)
                if browser_result:
                    return browser_result

        return {
            "url": response.url,
            "html": html
        }

    # --------------------------------------------------
    # PDF MANIFEST
    # --------------------------------------------------

    def record_pdf_metadata(self, url, output_path):

        manifest = {}

        if PDF_MANIFEST.exists():
            try:
                with open(PDF_MANIFEST, "r", encoding="utf-8") as file:
                    manifest = json.load(file)
            except (OSError, json.JSONDecodeError):
                manifest = {}

        manifest[output_path.name] = {
            "url": url,
            "filename": output_path.name,
            "path": str(output_path.resolve())
        }

        temp_path = PDF_MANIFEST.with_suffix(".tmp")

        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(manifest, file, ensure_ascii=False, indent=2)

        temp_path.replace(PDF_MANIFEST)

    # --------------------------------------------------
    # PDF VALIDATION, DIAGNOSTICS AND BROWSER FALLBACK
    # --------------------------------------------------

    @staticmethod
    def validate_pdf_bytes(data):
        """Check for a PDF header in the first 1024 bytes."""
        return bool(data and b"%PDF-" in data[:PDF_SIGNATURE_SEARCH_BYTES])

    def log_pdf_failure(
        self, url, error, attempt=None, status_code=None,
        final_url=None, content_type=None, content_length=None,
        response_preview=None
    ):
        record = {
            "url": url,
            "final_url": final_url,
            "error": str(error),
            "attempt": attempt,
            "status_code": status_code,
            "content_type": content_type,
            "content_length": content_length,
            "response_preview": response_preview,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        }
        logger.error(
            "[PDF ERROR] url=%s final_url=%s attempt=%s status=%s "
            "content_type=%s error=%s",
            url, final_url, attempt, status_code, content_type, error
        )
        try:
            self.pdf_dir.mkdir(parents=True, exist_ok=True)
            with open(PDF_FAILURE_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError as log_error:
            logger.warning("Could not write PDF failure log: %s", log_error)

    def download_pdf_with_browser(self, url, output_path):
        """Use Chromium and its real response body as a fallback.

        Optional authenticated access is supported through a user-provided
        Playwright storage-state file configured as PLAYWRIGHT_STORAGE_STATE.
        This does not bypass login, permissions, robots rules, or access controls.
        """
        page = None
        context = None
        download_holder = {}
        response_holder = {}
        try:
            from playwright.sync_api import sync_playwright

            if self.playwright is None:
                self.playwright = sync_playwright().start()
            if self.browser is None:
                self.browser = self.playwright.chromium.launch(headless=True)

            state_path = getattr(config, "PLAYWRIGHT_STORAGE_STATE", None)
            context_options = {"user_agent": self.user_agent, "accept_downloads": True}
            if state_path:
                context_options["storage_state"] = str(state_path)

            context = self.browser.new_context(**context_options)
            page = context.new_page()
            page.set_default_timeout(PDF_BROWSER_TIMEOUT_MS)
            page.on("download", lambda download: download_holder.update({"download": download}))
            page.on("response", lambda response: response_holder.update({"response": response})
                    if response.url == url or response.request.is_navigation_request() else None)

            navigation_response = None
            try:
                navigation_response = page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=PDF_BROWSER_TIMEOUT_MS
                )
            except Exception as navigation_error:
                # Some browsers report a download navigation as an exception.
                if not download_holder:
                    raise navigation_error

            final_url = normalize_url(page.url) or url
            if not self.allowed(final_url):
                raise ValueError(f"Browser redirect outside crawl scope: {final_url}")

            # Case A: browser initiated a file download (Content-Disposition).
            if download_holder.get("download"):
                download = download_holder["download"]
                download.save_as(str(output_path))
                with open(output_path, "rb") as f:
                    header = f.read(PDF_SIGNATURE_SEARCH_BYTES)
                if not self.validate_pdf_bytes(header):
                    output_path.unlink(missing_ok=True)
                    raise ValueError("Browser download did not contain a valid PDF")
                return {
                    "final_url": final_url,
                    "status_code": None,
                    "content_type": "browser-download",
                    "size": output_path.stat().st_size
                }

            # Case B: direct PDF navigation; use the actual network response body.
            response = navigation_response or response_holder.get("response")
            if response is None:
                raise ValueError("Browser navigation produced no downloadable response")

            status_code = response.status
            if status_code in (401, 403):
                raise PermissionError(
                    f"Server denied browser access (HTTP {status_code}); "
                    "provide an authorized session if you have permission"
                )
            if status_code >= 400:
                raise ValueError(f"Browser HTTP status: {status_code}")

            body = response.body()
            if not body:
                raise ValueError("Browser returned an empty response body")
            if len(body) > MAX_PDF_SIZE:
                raise ValueError("PDF exceeds 50 MB limit")
            if not self.validate_pdf_bytes(body):
                raise ValueError(
                    "Browser response is not a PDF; content-type="
                    f"{response.headers.get('content-type', '')}; "
                    f"preview={body[:160]!r}"
                )

            with open(output_path, "wb") as f:
                f.write(body)

            # Reuse authenticated browser cookies for subsequent requests to
            # the same permitted site; no credentials are extracted or logged.
            try:
                for cookie in context.cookies():
                    self.session.cookies.set(
                        cookie["name"], cookie["value"],
                        domain=cookie.get("domain"), path=cookie.get("path", "/")
                    )
            except Exception as cookie_error:
                logger.debug("Could not sync browser cookies: %s", cookie_error)

            return {
                "final_url": normalize_url(response.url) or final_url,
                "status_code": status_code,
                "content_type": response.headers.get("content-type", ""),
                "size": len(body)
            }
        finally:
            if context:
                try:
                    context.close()
                except Exception:
                    pass

    # --------------------------------------------------
    # ROBUST PDF DOWNLOADER
    # --------------------------------------------------

    def download_pdf(self, url):
        url = normalize_url(url)
        if not url:
            logger.warning("[PDF SKIPPED] Invalid URL")
            return None
        if not self.allowed(url):
            logger.warning("[PDF SKIPPED] URL disallowed by domain/robots rules: %s", url)
            return None
        if url in self.downloaded_pdfs:
            return None

        filename = safe_pdf_filename(url)
        output_path = self.pdf_dir / filename
        temp_path = output_path.with_suffix(".pdf.part")
        self.pdf_dir.mkdir(parents=True, exist_ok=True)

        # Validate previously downloaded files before reusing them.
        if output_path.exists() and output_path.stat().st_size > 0:
            with open(output_path, "rb") as f:
                existing_header = f.read(PDF_SIGNATURE_SEARCH_BYTES)
            if self.validate_pdf_bytes(existing_header):
                self.downloaded_pdfs.add(url)
                self.record_pdf_metadata(url, output_path)
                return str(output_path)
            output_path.unlink(missing_ok=True)

        last_error = None
        for attempt in range(1, PDF_MAX_RETRIES + 1):
            status_code = None
            final_url = None
            content_type = None
            content_length = None
            preview = None
            try:
                self.rate_limit()
                with self.session.get(
                    url, stream=True,
                    timeout=PDF_HTTP_TIMEOUT,
                    allow_redirects=True,
                    headers={"Accept": "application/pdf,*/*", "Referer": self.start_url}
                ) as response:
                    status_code = response.status_code
                    final_url = normalize_url(response.url)
                    content_type = response.headers.get("Content-Type", "").lower()
                    content_length = response.headers.get("Content-Length")
                    logger.info(
                        "[PDF RESPONSE] requested=%s final=%s status=%s type=%s length=%s",
                        url, final_url, status_code, content_type, content_length
                    )
                    response.raise_for_status()
                    if not final_url or not self.allowed(final_url):
                        raise ValueError(f"Redirect outside crawl scope: {response.url}")
                    if content_length and int(content_length) > MAX_PDF_SIZE:
                        raise ValueError("PDF exceeds 50 MB limit")

                    total_size = 0
                    initial = bytearray()
                    with open(temp_path, "wb") as f:
                        for chunk in response.iter_content(chunk_size=PDF_CHUNK_SIZE):
                            if not chunk:
                                continue
                            total_size += len(chunk)
                            if total_size > MAX_PDF_SIZE:
                                raise ValueError("PDF exceeds 50 MB limit")
                            if len(initial) < PDF_SIGNATURE_SEARCH_BYTES:
                                initial.extend(chunk[:PDF_SIGNATURE_SEARCH_BYTES-len(initial)])
                            f.write(chunk)

                    if total_size == 0:
                        raise ValueError("Empty response")
                    if not self.validate_pdf_bytes(initial):
                        with open(temp_path, "rb") as f:
                            preview = repr(f.read(200))
                        raise ValueError(
                            "Invalid PDF signature; server may have returned HTML, "
                            "an access-denied page, or another resource"
                        )

                temp_path.replace(output_path)
                self.record_pdf_metadata(final_url, output_path)
                self.downloaded_pdfs.add(url)
                logger.info("[PDF DOWNLOADED] %s (%d bytes)", output_path.name, total_size)
                return str(output_path)

            except requests.HTTPError as error:
                last_error = error
                code = getattr(error.response, "status_code", status_code)
                # Do not waste retries on explicit permission failures.
                retryable = code not in (401, 403, 404)
                if temp_path.exists():
                    temp_path.unlink(missing_ok=True)
                self.log_pdf_failure(url, error, attempt, status_code, final_url,
                                     content_type, content_length, preview)
                if not retryable:
                    break
            except Exception as error:
                last_error = error
                if temp_path.exists():
                    temp_path.unlink(missing_ok=True)
                self.log_pdf_failure(url, error, attempt, status_code, final_url,
                                     content_type, content_length, preview)
                error_text = str(error).lower()
                if ("invalid pdf signature" in error_text
                        or "exceeds 50 mb" in error_text
                        or "redirect outside crawl scope" in error_text):
                    logger.warning("[PDF SKIP] Non-retryable PDF response: %s", url)
                    break

            if attempt < PDF_MAX_RETRIES:
                delay = PDF_RETRY_DELAY * attempt
                logger.warning("[PDF RETRY] %d/%d in %ds: %s",
                               attempt, PDF_MAX_RETRIES, delay, url)
                time.sleep(delay)

        # Browser fallback is attempted after HTTP failure, including 401/403.
        # It can use a user-supplied authenticated Playwright storage state,
        # but it cannot bypass access controls.
        logger.warning("[PDF BROWSER FALLBACK] Trying Chromium: %s", url)
        try:
            browser_result = self.download_pdf_with_browser(url, temp_path)
            if browser_result:
                temp_path.replace(output_path)
                self.record_pdf_metadata(browser_result["final_url"], output_path)
                self.downloaded_pdfs.add(url)
                logger.info("[PDF DOWNLOADED VIA BROWSER] %s", output_path.name)
                return str(output_path)
        except Exception as browser_error:
            temp_path.unlink(missing_ok=True)
            self.log_pdf_failure(
                url,
                f"HTTP attempts failed ({last_error}); browser fallback failed ({browser_error})",
                attempt="browser_fallback"
            )

        logger.error("[PDF DOWNLOAD FAILED] %s", url)
        return None

    # --------------------------------------------------
    # FIND PDF LINKS IN HTML
    # --------------------------------------------------

    def discover_pdf_links(self, html, page_url):

        soup = BeautifulSoup(html, "lxml")
        pdf_links = set()

        for anchor in soup.find_all("a", href=True):

            href = anchor["href"].strip()

            if not href or href.startswith(
                ("javascript:", "mailto:", "tel:")
            ):
                continue

            absolute_url = normalize_url(urljoin(page_url, href))

            if not absolute_url:
                continue

            link_type = anchor.get("type", "").lower()

            if (
                is_pdf_url(absolute_url)
                or link_type == "application/pdf"
            ):
                if self.allowed(absolute_url):
                    pdf_links.add(absolute_url)

        for element in soup.find_all(["iframe", "embed", "object"]):

            source = element.get("src") or element.get("data")

            if not source:
                continue

            absolute_url = normalize_url(urljoin(page_url, source))

            if not absolute_url or not self.allowed(absolute_url):
                continue

            element_type = element.get("type", "").lower()

            if is_pdf_url(absolute_url) or "pdf" in element_type:
                pdf_links.add(absolute_url)

        return sorted(pdf_links)

    def process_page_pdfs(self, html, page_url):

        links = self.discover_pdf_links(html, page_url)

        for pdf_url in links:
            try:
                result = self.download_pdf(pdf_url)
                if result:
                    logger.info("[PDF QUEUED/SAVED] %s", result)
            except Exception as error:
                # A broken PDF must never abort processing the HTML page or
                # prevent the crawler from moving to the next discovered link.
                logger.exception("[PDF SKIPPED] Unexpected downloader error for %s: %s",
                                 pdf_url, error)
                try:
                    self.log_pdf_failure(pdf_url, error, attempt="unhandled")
                except Exception:
                    pass

        if links:
            logger.info("Found %d PDF links on %s", len(links), page_url)

    # --------------------------------------------------
    # SITEMAPS
    # --------------------------------------------------

    def get_sitemap_urls(self):

        sitemap_urls = set()

        robots_url = urljoin(self.start_url, "/robots.txt")

        try:
            response = self.session.get(
                robots_url,
                timeout=getattr(config, "REQUEST_TIMEOUT", 30)
            )

            if response.status_code == 200:
                for line in response.text.splitlines():
                    if line.lower().startswith("sitemap:"):
                        sitemap_url = normalize_url(
                            line.split(":", 1)[1].strip()
                        )

                        if sitemap_url and self.allowed(sitemap_url):
                            sitemap_urls.add(sitemap_url)

        except requests.RequestException:
            pass

        for path in (
            "/sitemap.xml",
            "/sitemap_index.xml",
            "/sitemap-index.xml"
        ):
            sitemap_url = normalize_url(urljoin(self.start_url, path))

            if sitemap_url and self.allowed(sitemap_url):
                sitemap_urls.add(sitemap_url)

        return sitemap_urls

    def process_sitemap(self, sitemap_url, depth=0):

        if depth > MAX_SITEMAP_DEPTH or not self.allowed(sitemap_url):
            return

        response = self.fetch_requests(sitemap_url)

        if response is None:
            return

        try:
            root = ET.fromstring(response.content)
        except ET.ParseError:
            logger.warning("Invalid sitemap XML: %s", sitemap_url)
            return

        namespace = ""

        if root.tag.startswith("{"):
            namespace = root.tag.split("}")[0] + "}"

        if root.tag.endswith("sitemapindex"):

            for element in root.findall(
                f".//{namespace}sitemap/{namespace}loc"
            ):
                if element.text:
                    child_url = normalize_url(element.text.strip())

                    if child_url and self.allowed(child_url):
                        self.process_sitemap(child_url, depth + 1)

        elif root.tag.endswith("urlset"):

            for element in root.findall(
                f".//{namespace}url"
            ):
                loc = element.find(f"{namespace}loc")

                if loc is None or not loc.text:
                    continue

                page_url = normalize_url(loc.text.strip())

                if not page_url or not self.allowed(page_url):
                    continue

                if is_pdf_url(page_url):
                    self.download_pdf(page_url)
                else:
                    self.storage.add_url(page_url, depth=0)

    def discover_sitemaps(self):

        for sitemap_url in self.get_sitemap_urls():
            self.process_sitemap(sitemap_url)

    # --------------------------------------------------
    # PROCESS HTML PAGE
    # --------------------------------------------------

    def process_page(self, url, depth=0):

        if not self.allowed(url):
            self.storage.mark_failed(url, "URL disallowed")
            return

        logger.info("Crawling: %s", url)

        result = self.fetch_page(url)

        if result is None:
            self.storage.mark_failed(
                url,
                "HTTP request failed, timeout, or unsupported resource"
            )
            logger.error("[PAGE FAILED] %s", url)
            return

        html = result["html"]
        final_url = result["url"]

        # Save HTML before processing PDFs.
        try:
            page_data = extract_page(html, final_url)

            if not isinstance(page_data, dict):
                raise ValueError(
                    "extract_page must return a dictionary"
                )

            page_data["requested_url"] = url
            page_data["url"] = final_url
            page_data["final_url"] = final_url

            self.storage.save_page(page_data)

            logger.info("[PAGE SAVED] %s", final_url)

        except Exception as error:
            logger.exception("Extraction failed for %s", final_url)
            self.storage.mark_failed(url, str(error))
            return

        # PDF errors must not prevent HTML crawling.
        try:
            self.process_page_pdfs(html, final_url)
        except Exception as error:
            logger.exception(
                "PDF processing failed for %s: %s",
                final_url, error
            )

        soup = BeautifulSoup(html, "lxml")
        discovered = set()

        for anchor in soup.find_all("a", href=True):
            href = anchor["href"].strip()

            if not href or href.startswith(
                ("javascript:", "mailto:", "tel:", "#")
            ):
                continue

            next_url = normalize_url(urljoin(final_url, href))

            if not next_url or not self.allowed(next_url):
                continue

            if is_pdf_url(next_url):
                continue

            discovered.add(next_url)

        for next_url in discovered:
            try:
                self.storage.add_url(next_url, depth=depth + 1)
            except Exception as error:
                logger.warning(
                    "Could not queue %s: %s",
                    next_url, error
                )

    # --------------------------------------------------
    # MAIN CRAWL LOOP
    # --------------------------------------------------

    def crawl(self):

        logger.info("Starting crawl: %s", self.start_url)

        try:
            self.discover_sitemaps()
        except Exception as error:
            logger.exception("Sitemap discovery failed: %s", error)

        processed_count = 0

        while processed_count < self.max_pages:

            pending = self.storage.get_pending_urls(limit=1)

            if not pending:
                break

            item = pending[0]

            url = item["url"]
            depth = item.get("depth", 0)

            try:
                self.process_page(url, depth)

            except Exception as error:
                logger.exception(
                    "Unexpected error crawling %s",
                    url
                )

                try:
                    self.storage.mark_failed(url, str(error))
                except Exception:
                    logger.exception(
                        "Could not update queue status for %s",
                        url
                    )

            finally:
                processed_count += 1

        logger.info(
            "Crawl completed. URLs processed: %d",
            processed_count
        )

        logger.info(
            "PDF directory: %s",
            self.pdf_dir.resolve()
        )

        logger.info(
            "Statistics: %s",
            self.storage.get_statistics()
        )

        return self.storage.get_all_pages()

    # --------------------------------------------------
    # CLEANUP
    # --------------------------------------------------

    def close(self):

        try:
            if self.browser:
                self.browser.close()

            if self.playwright:
                self.playwright.stop()

        except Exception as error:
            logger.warning("Browser cleanup error: %s", error)

        self.session.close()
        self.storage.close()
