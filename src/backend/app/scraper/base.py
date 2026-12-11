"""Base classes and polite HTTP/robots.txt utilities for internship sources."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
import time
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests

from app.config import get_settings


@dataclass(frozen=True)
class ScraperSourceMetadata:
    """Metadata describing a registered internship source."""

    key: str
    display_name: str
    base_url: str
    terms_note: str


@dataclass(frozen=True)
class ScrapedInternship:
    """Normalized internship record produced by any source adapter."""

    title: str
    company: str
    location: str
    description: str
    application_url: str
    source_name: str
    required_skills: str | None = None


class ScraperPermissionError(RuntimeError):
    """Raised when robots.txt disallows accessing the target URL."""


class BaseInternshipScraper(ABC):
    """Abstract base class for polite, robots-compliant internship sources."""

    metadata: ScraperSourceMetadata

    def __init__(self, session: requests.Session | None = None) -> None:
        settings = get_settings()
        self.timeout_seconds = settings.scraper_timeout_seconds
        self.delay_seconds = settings.scraper_request_delay_seconds
        self.user_agent = settings.scraper_user_agent
        self.session = session or requests.Session()
        self.session.headers.setdefault("User-Agent", self.user_agent)
        self.session.headers.setdefault(
            "Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
        )
        self.session.headers.setdefault("Accept-Language", "en-US,en;q=0.9")
        self._robots_cache: dict[str, RobotFileParser | None] = {}

    def ensure_allowed_by_robots(self, target_url: str) -> None:
        """Check robots.txt before requesting a public page."""
        parsed = urlparse(target_url)
        host_key = f"{parsed.scheme}://{parsed.netloc}"
        robots_url = f"{host_key}/robots.txt"

        if host_key not in self._robots_cache:
            parser = RobotFileParser()
            try:
                response = self.session.get(robots_url, timeout=self.timeout_seconds)
                if response.status_code == 200:
                    parser.parse(response.text.splitlines())
                    self._robots_cache[host_key] = parser
                elif response.status_code in (401, 403):
                    raise ScraperPermissionError(
                        f"Access restricted by {robots_url} (HTTP {response.status_code})."
                    )
                else:
                    self._robots_cache[host_key] = None
            except ScraperPermissionError:
                raise
            except requests.RequestException:
                self._robots_cache[host_key] = None

        cached_parser = self._robots_cache.get(host_key)
        if cached_parser is not None and not cached_parser.can_fetch(
            self.user_agent, target_url
        ):
            raise ScraperPermissionError(
                f"Access disallowed by {robots_url} for {target_url}"
            )

    def fetch_html(
        self, url: str, check_robots: bool = True, polite_delay: bool = False
    ) -> str:
        """Fetch raw HTML politely while respecting robots.txt and HTTP errors."""
        if check_robots:
            self.ensure_allowed_by_robots(url)
        if polite_delay and self.delay_seconds > 0:
            time.sleep(self.delay_seconds)
        response = self.session.get(url, timeout=self.timeout_seconds)
        response.raise_for_status()
        return response.text

    @staticmethod
    def absolute_url(base_url: str, href: str) -> str:
        """Resolve relative links against a base URL."""
        return urljoin(base_url, href.strip())

    @abstractmethod
    def search(
        self, cities: list[str], subcategories: list[str], limit: int = 15
    ) -> list[ScrapedInternship]:
        """Search this source for real internships matching selected cities and subcategories."""
