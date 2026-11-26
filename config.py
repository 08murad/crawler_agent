
from pathlib import Path

START_URL = "https://example.com"

OUTPUT_DIR = Path("exports")

DATABASE_PATH = OUTPUT_DIR / "crawl.db"

MAX_PAGES = 500

REQUEST_TIMEOUT = 30

REQUEST_DELAY = 1.0

MAX_WORKERS = 1

RENDER_MODE = "auto"
# auto, always, never

RESPECT_ROBOTS = True

INCLUDE_SUBDOMAINS = False

USER_AGENT = (
    "WebsiteKnowledgeExtractor/2.0 "
    "(authorized content extraction)"
)

# Playwright configuration
BROWSER_TIMEOUT = 45000

SCROLL_ROUNDS = 5

SCROLL_WAIT_MS = 800

# Multilingual embedding model
EMBEDDING_MODEL = "BAAI/bge-m3"

CHUNK_SIZE = 1200

CHUNK_OVERLAP = 150

VECTOR_BATCH_SIZE = 16
