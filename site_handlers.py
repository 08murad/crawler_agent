
from urllib.parse import urlparse


# Configure handlers for websites you own
# or are authorized to crawl.

SITE_CONFIGS = {

    "example.com": {

        "cookie_buttons": [
            "button#accept-cookies",
            "button.accept",
            "text=Accept all"
        ],

        "click_selectors": [
            "button.load-more",
            "button.show-more"
        ],

        "expand_selectors": [
            "details:not([open]) summary",
            "button[aria-expanded='false']"
        ],

        "scroll_selectors": [
            ".main-content",
            ".article-container"
        ]
    }

}


def get_site_config(url):

    hostname = (
        urlparse(url).hostname or ""
    ).lower()

    for domain, settings in SITE_CONFIGS.items():

        if hostname == domain or hostname.endswith(
            "." + domain
        ):
            return settings

    return {}


def safe_click(page, selector):

    try:

        locator = page.locator(selector)

        count = min(locator.count(), 5)

        for index in range(count):

            item = locator.nth(index)

            if item.is_visible():

                item.click(timeout=3000)

                page.wait_for_timeout(500)

    except Exception:
        pass


def interact_with_page(page, url):

    settings = get_site_config(url)

    # Cookie consent
    for selector in settings.get(
        "cookie_buttons", []
    ):

        safe_click(page, selector)

    # Load additional content
    for selector in settings.get(
        "click_selectors", []
    ):

        safe_click(page, selector)

    # Expand accordions and FAQ items
    for selector in settings.get(
        "expand_selectors", []
    ):

        safe_click(page, selector)

    # Scroll specific containers
    for selector in settings.get(
        "scroll_selectors", []
    ):

        try:

            locator = page.locator(selector).first

            if locator.is_visible():

                locator.evaluate("""
                    element => {
                        element.scrollTop =
                            element.scrollHeight;
                    }
                """)

                page.wait_for_timeout(500)

        except Exception:
            pass

    # Bounded page scrolling
    for _ in range(5):

        page.evaluate("""
            window.scrollTo(
                0,
                document.body.scrollHeight
            )
        """)

        page.wait_for_timeout(700)

    return page.content()
