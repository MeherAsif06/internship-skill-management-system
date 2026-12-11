"""PakistanJobsBank.com internship search adapter with pagination support."""

from bs4 import BeautifulSoup
import requests

from app.scraper.base import BaseInternshipScraper, ScrapedInternship, ScraperSourceMetadata
from app.scraper.search_config import (
    detect_matching_city,
    is_internship_listing,
    match_subcategories,
    parse_deadline_date,
    title_targets_other_city,
)

LISTING_PAGES: tuple[str, ...] = ("https://www.pakistanjobsbank.com/",)


class PakistanJobsBankScraper(BaseInternshipScraper):
    """Collects public Pakistani internship & trainee listings from PakistanJobsBank.com."""

    metadata = ScraperSourceMetadata(
        key="pakistan_jobs_bank",
        display_name="PakistanJobsBank.com",
        base_url="https://www.pakistanjobsbank.com/",
        terms_note="Public Pakistani jobs portal; robots.txt permits crawling.",
    )

    def search(
        self, cities: list[str], subcategories: list[str], limit: int = 15
    ) -> list[ScrapedInternship]:
        collected: list[ScrapedInternship] = []
        seen_urls: set[str] = set()

        for page_url in LISTING_PAGES:
            if len(collected) >= limit:
                break
            try:
                html = self.fetch_html(page_url, check_robots=True, polite_delay=True)
            except requests.RequestException:
                continue

            parsed = self.parse_listings(
                html=html,
                selected_cities=cities,
                selected_subcategories=subcategories,
                limit=limit - len(collected),
                seen_urls=seen_urls,
            )
            collected.extend(parsed)

        return collected[:limit]

    def parse_listings(
        self,
        html: str,
        selected_cities: list[str],
        selected_subcategories: list[str],
        limit: int = 15,
        seen_urls: set[str] | None = None,
    ) -> list[ScrapedInternship]:
        """Parse internship/trainee links and inspect detail pages for city & subcategory."""
        soup = BeautifulSoup(html, "html.parser")
        seen = seen_urls if seen_urls is not None else set()
        results: list[ScrapedInternship] = []

        for link in soup.select("a"):
            if len(results) >= limit:
                break

            href = (link.get("href") or "").strip()
            title = " ".join(link.get_text().split())
            if "/Jobs/" not in href or len(href) <= 12 or not title:
                continue

            if not is_internship_listing(title, from_internship_section=False):
                continue
            if title_targets_other_city(title, selected_cities):
                continue

            application_url = self.absolute_url(self.metadata.base_url, href)
            if application_url.lower() in seen:
                continue
            seen.add(application_url.lower())

            detail_text, location_text = self._fetch_detail_info(application_url)
            description = detail_text or title

            if not is_internship_listing(title, description, from_internship_section=False):
                continue

            matched_city = detect_matching_city(
                location_text=location_text,
                title_text=title,
                description_text=description,
                selected_cities=selected_cities,
            )
            if not matched_city:
                continue

            # Strip PJB's noisy SEO Keywords block before classifying subcategories
            classification_text = self._clean_for_classification(description)
            matched_subs = match_subcategories(
                text=classification_text,
                selected_subcategories=selected_subcategories,
                title=title,
            )
            if not matched_subs:
                continue

            deadline_str, is_expired = parse_deadline_date(description)
            if is_expired and deadline_str:
                description = f"[Potentially Expired — Deadline: {deadline_str}] {description}"
            elif deadline_str:
                description = f"[Apply by: {deadline_str}] {description}"

            company = self._extract_company(title)
            results.append(
                ScrapedInternship(
                    title=title[:255],
                    company=company[:255],
                    location=matched_city,
                    description=description[:2000],
                    application_url=application_url,
                    source_name=self.metadata.display_name,
                    required_skills=", ".join(matched_subs),
                )
            )

        return results

    def _fetch_detail_info(self, detail_url: str) -> tuple[str, str]:
        try:
            html = self.fetch_html(detail_url, check_robots=False, polite_delay=True)
            soup = BeautifulSoup(html, "html.parser")
            location_text = ""
            snippets: list[str] = []
            for row in soup.select("table tr"):
                row_txt = " ".join(row.get_text(" ", strip=True).split())
                if not row_txt:
                    continue
                if "city / location" in row_txt.lower() or "location:" in row_txt.lower():
                    location_text = row_txt
                snippets.append(row_txt)
            return " ".join(snippets[:6]), location_text
        except requests.RequestException:
            return "", ""

    @staticmethod
    def _clean_for_classification(text: str) -> str:
        # Remove PJB's generic SEO Keywords footer so unrelated keywords aren't matched
        marker_idx = text.find("Keywords:")
        if marker_idx == -1:
            return text
        end_idx = text.find("Please visit", marker_idx)
        if end_idx != -1:
            return f"{text[:marker_idx]} {text[end_idx:]}"
        return text[:marker_idx]

    @staticmethod
    def _extract_company(title: str) -> str:
        earliest_idx: int | None = None
        for marker in (" Jobs ", " Internship", " Internships", " Trainees"):
            idx = title.find(marker)
            if idx != -1 and (earliest_idx is None or idx < earliest_idx):
                earliest_idx = idx
        if earliest_idx is not None and earliest_idx >= 2:
            return title[:earliest_idx].strip(" -|:")
        return "Employer via PakistanJobsBank.com"
