"""Internship.jobs.com.pk search adapter covering Engineering, Finance, HR, Medical, and Research."""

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

LISTING_PAGES: tuple[str, ...] = ("https://internship.jobs.com.pk/",)


class InternshipJobsComPkScraper(BaseInternshipScraper):
    """Collects genuine internships, MTOs, and medical/research trainings from internship.jobs.com.pk."""

    metadata = ScraperSourceMetadata(
        key="internship_jobs_com_pk",
        display_name="Jobs.com.pk Internships",
        base_url="https://internship.jobs.com.pk/",
        terms_note="Public Pakistani internships & apprenticeship portal; robots.txt allows crawling.",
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
        """Parse internship.jobs.com.pk posts and inspect detail pages for company, city, and deadline."""
        soup = BeautifulSoup(html, "html.parser")
        seen = seen_urls if seen_urls is not None else set()
        results: list[ScrapedInternship] = []

        for link in soup.select('a[href*="internship.jobs.com.pk/202"]'):
            if len(results) >= limit:
                break

            href = (link.get("href") or "").strip()
            title = " ".join(link.get_text().split())
            if not href or not title or len(title) < 12:
                continue

            application_url = self.absolute_url(self.metadata.base_url, href)
            if application_url.lower() in seen:
                continue
            seen.add(application_url.lower())

            # Pre-check title to skip non-internships and other-city posts without slow detail requests
            if not is_internship_listing(title, from_internship_section=True):
                continue
            if title_targets_other_city(title, selected_cities):
                continue

            # Quick city check on title before fetching detail, or fetch detail when title lacks city
            detail_text, company, location_text = self._fetch_detail_info(application_url)
            description = detail_text or title

            if not is_internship_listing(
                title, description, from_internship_section=True
            ):
                continue

            matched_city = detect_matching_city(
                location_text=location_text,
                title_text=title,
                description_text=description,
                selected_cities=selected_cities,
            )
            if not matched_city:
                continue

            matched_subs = match_subcategories(
                text=description,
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

            results.append(
                ScrapedInternship(
                    title=title[:255],
                    company=(company or self._infer_company(title))[:255],
                    location=matched_city,
                    description=description[:2000],
                    application_url=application_url,
                    source_name=self.metadata.display_name,
                    required_skills=", ".join(matched_subs),
                )
            )

        return results

    def _fetch_detail_info(self, detail_url: str) -> tuple[str, str, str]:
        try:
            html = self.fetch_html(detail_url, check_robots=False, polite_delay=True)
            soup = BeautifulSoup(html, "html.parser")
            content = soup.select_one("div.entry-content, article, main")
            if not content:
                return "", "", ""

            company = ""
            location = ""
            for row in content.select("tr"):
                cells = [
                    " ".join(td.get_text(" ", strip=True).split())
                    for td in row.select("th, td")
                ]
                if len(cells) >= 2:
                    label = cells[0].lower()
                    val = cells[1]
                    if "organization" in label or "department" in label or "institute" in label:
                        company = val
                    elif "location" in label or "city" in label:
                        location = val

            full_text = " ".join(content.get_text(" ", strip=True).split())
            return full_text[:2000], company, location
        except requests.RequestException:
            return "", "", ""

    @staticmethod
    def _infer_company(title: str) -> str:
        for marker in (" Jobs ", " Internship", " Apprenticeship", " Training"):
            idx = title.find(marker)
            if idx != -1 and idx >= 2:
                return title[:idx].strip(" -|:")
        return "Employer via Jobs.com.pk"
