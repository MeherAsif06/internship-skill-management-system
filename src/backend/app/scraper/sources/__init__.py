"""Legitimate Pakistani internship source adapters."""

from app.scraper.sources.internship_jobs_com_pk import InternshipJobsComPkScraper
from app.scraper.sources.jobz_pk import JobzPkScraper
from app.scraper.sources.mustakbil import MustakbilScraper
from app.scraper.sources.pakistan_jobs_bank import PakistanJobsBankScraper

__all__ = [
    "InternshipJobsComPkScraper",
    "JobzPkScraper",
    "MustakbilScraper",
    "PakistanJobsBankScraper",
]
