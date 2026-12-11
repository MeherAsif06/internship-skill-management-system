"""On-demand internship search engine package."""

from app.scraper.base import BaseInternshipScraper, ScrapedInternship, ScraperSourceMetadata
from app.scraper.search_config import (
    ALLOWED_CATEGORIES,
    ALLOWED_CITIES,
    ALLOWED_SUBCATEGORIES,
    CATEGORY_SUBCATEGORIES,
)

__all__ = [
    "ALLOWED_CATEGORIES",
    "ALLOWED_CITIES",
    "ALLOWED_SUBCATEGORIES",
    "BaseInternshipScraper",
    "CATEGORY_SUBCATEGORIES",
    "ScrapedInternship",
    "ScraperSourceMetadata",
]
