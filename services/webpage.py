"""
Web search and reading web pages
"""

from html.parser import HTMLParser

import requests

from ai.tools import ToolError


SKIP = {"script", "style", "noscript", "svg", "head", "nav", "footer", "template"}
BLOCKS = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "section", "article"}

MAX_PAGE_BYTES = 2_000_000


class _TextExtractor(HTMLParser):

    def __init__(self):
        super().__init__()
        self.parts = []
        self.skipping = []

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skipping.append(tag)
        elif tag in BLOCKS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.skipping:
            # Also drops tags inside it that the page forgot to close.
            while self.skipping.pop() != tag:
                pass
        elif tag in BLOCKS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skipping:
            self.parts.append(data)


def html_to_text(html):

    parser = _TextExtractor()
    parser.feed(html)
    parser.close()

    lines = (" ".join(line.split()) for line in "".join(parser.parts).splitlines())

    return "\n".join(line for line in lines if line)


class WebSearch:

    def __init__(self):

        # Only pages that a search returned can be read. Otherwise a malicious
        # page could make the AI visit an address with private data in it.
        self.known_urls = set()

    # -----------------------------------------

    def search(self, query, limit=6):

        from ddgs import DDGS
        from ddgs.exceptions import DDGSException

        try:
            results = DDGS(timeout=10).text(query, max_results=limit)
        except DDGSException as error:
            raise ToolError(f"The web search failed: {error}") from error

        self.known_urls.update(result["href"] for result in results)

        return "\n\n".join(
            f"{result['title']}\n{result['href']}\n{result['body']}"
            for result in results
        ) or "Nothing was found."

    # -----------------------------------------

    def read(self, url):

        if url not in self.known_urls:
            raise ToolError("I can only read pages found by web_search.")

        try:
            with requests.get(
                url,
                timeout=10,
                stream=True,
                headers={"User-Agent": "Mozilla/5.0"}
            ) as response:

                response.raise_for_status()

                kind = response.headers.get("Content-Type", "")

                if "html" not in kind and "text" not in kind:
                    raise ToolError("That page is not text.")

                content = response.raw.read(MAX_PAGE_BYTES, decode_content=True)
                encoding = response.encoding if "charset" in kind else "utf-8"

        except requests.RequestException as error:
            raise ToolError(f"I could not open that page: {error}") from error

        return html_to_text(content.decode(encoding or "utf-8", "replace")) or "(empty page)"
