import asyncio
import os
import random
import tempfile
import sys
import subprocess
from typing import AsyncGenerator, Set, Optional

from agent_framework import tool
from markitdown import MarkItDown
from playwright.async_api import async_playwright, Browser
from pydantic import BaseModel, Field

try:
    from rich.console import Console
except ImportError:
    # Fallback if rich is not available in this module context
    class Console:
        def print(self, msg, *args, **kwargs):
            print(msg)

console = Console()

class SearchResult(BaseModel):
    """Represents a text search result."""
    title: str = Field(..., description="The result title")
    href: str = Field(..., description="The link to be accessed")
    body: str = Field(..., description="The text body of the result")


async def delay(start: int = 500, end: int = 1000):
    """Simulates a human delay."""
    await asyncio.sleep(random.randint(start, end) / 1000.0)


async def verify_playwright_installation():
    """
    Ensures that the necessary Playwright browsers are installed.
    If not, it attempts to install them automatically.
    """
    try:
        async with async_playwright() as p:
            # Try to launch firefox briefly to verify installation
            browser = await p.firefox.launch(headless=True)
            await browser.close()
    except Exception as e:
        if "Executable doesn't exist" in str(e) or "playwright._impl._errors.Error" in str(type(e)):
            console.print("[yellow]Web tools dependency missing: Playwright Firefox browser not found.[/yellow]")
            console.print("[blue]Installing browser binaries... this may take a minute...[/blue]")
            try:
                # Run the installation command
                subprocess.run([sys.executable, "-m", "playwright", "install", "firefox"], check=True, capture_output=True)
                console.print("[green]Successfully installed Playwright Firefox![/green]")
            except subprocess.CalledProcessError as install_err:
                console.print(f"[bold red]Failed to install Playwright browsers automatically:[/bold red] {install_err}")
                console.print("[yellow]Please run 'playwright install firefox' manually.[/yellow]")
        else:
            # If it's a different error, we just warn the user but don't block startup
            console.print(f"[yellow]Warning: An unexpected error occurred while verifying web tools: {e}[/yellow]")


class DuckDuckGoSearcher:
    """DuckDuckGo search engine implementation based on Playwright."""

    def __init__(self, headless: bool = True):
        self.headless = headless
        self._playwright = None
        self._browser: Browser = None

    async def __aenter__(self):
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.firefox.launch(headless=self.headless)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    async def search(
            self,
            keywords: str,
            max_results: int = 10,
            max_pages: int = 5
    ) -> AsyncGenerator[SearchResult, None]:
        """
        Performs the search on DuckDuckGo.
        """
        page = await self._browser.new_page()
        root_url = "https://html.duckduckgo.com/html/"
        cache: Set[str] = set()

        try:
            await page.goto(root_url, wait_until="networkidle")

            search_input = page.locator("#search_form_input_homepage")
            await search_input.type(keywords, delay=50)
            await page.click("#search_button_homepage")

            pages_visited = 0
            results_found = 0

            while pages_visited < max_pages and results_found < max_results:
                elements = await page.locator("xpath=//div[h2]").all()

                if not elements:
                    break

                for element in elements:
                    if results_found >= max_results:
                        break

                    href_locator = element.locator("xpath=./a").first
                    href = await href_locator.get_attribute("href")

                    if not href or \
                            href in cache or \
                            "google.com/search" in href or \
                            "duckduckgo.com/y.js" in href:
                        continue

                    cache.add(href)

                    title_locator = element.locator("xpath=./h2/a")
                    title = await title_locator.text_content()
                    title = title.strip() if title else ""

                    links_in_element = await element.locator("xpath=./a").all()
                    body_parts = []
                    for link in links_in_element:
                        text = await link.inner_text()
                        if text and text.strip():
                            body_parts.append(text.strip())

                    body = " ".join(body_parts)

                    if not title or not body:
                        continue

                    results_found += 1
                    yield SearchResult(title=title, href=href, body=body)

                if results_found >= max_results:
                    break

                await page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
                await delay(500, 1000)
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await delay(500, 1000)

                next_button_xpath = "xpath=//div[@class='nav-link']/form/input[@type='submit' and translate(@value,'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz')='next']"
                next_button = page.locator(next_button_xpath)

                if await next_button.count() > 0:
                    await next_button.click()
                    await delay(1000, 3000)
                    pages_visited += 1
                else:
                    break

        finally:
            await page.close()


class PageVisitor:
    """Implementation to visit web pages and extract content using Playwright."""

    def __init__(self, headless: bool = True):
        self.headless = headless
        self._playwright = None
        self._browser: Optional[Browser] = None

    async def __aenter__(self):
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.firefox.launch(headless=self.headless)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    async def get_html(self, url: str) -> str:
        """Navigates to the URL and returns the page's HTML content."""
        page = await self._browser.new_page()
        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)
            content = await page.locator("body").inner_html()
            return content
        except Exception as e:
            return f"Error accessing page {url}: {str(e)}"
        finally:
            await page.close()


@tool
async def web_search(query: str, max_results: int = 5) -> str:
    """
    Performs a web search using DuckDuckGo to find up-to-date information, 
    technical documentation or news. Returns titles, links and snippets of the results.
    """
    results = []
    async with DuckDuckGoSearcher() as searcher:
        async for result in searcher.search(query, max_results=max_results):
            results.append(f"Title: {result.title}\nURL: {result.href}\nSnippet: {result.body}\n---")

    return "\n".join(results) if results else "No results found for the search."


@tool
async def fetch_page(url: str) -> str:
    """
    Fetch the contents of a specific URL and extracts the page content converted to Markdown.
    Useful for reading articles, documentation, or details of links found in searches.
    """
    async with PageVisitor() as visitor:
        html_content = await visitor.get_html(url)

        if html_content.startswith("Error accessing"):
            return html_content

        try:
            md = MarkItDown()
            with tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode='w', encoding='utf-8') as tmp:
                tmp.write(html_content)
                tmp_path = tmp.name

            try:
                result = md.convert(tmp_path)
                return result.text_content
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)

        except Exception as e:
            return f"Error converting HTML to Markdown: {str(e)}"


def get_web_tools():
    return [web_search, fetch_page]


if __name__ == "__main__":
    asyncio.run(fetch_page("https://www.duckduckgo.com/"))