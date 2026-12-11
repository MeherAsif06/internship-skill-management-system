"""Jobz.pk internship search adapter for Peshawar, Islamabad, and Lahore."""

from bs4 import BeautifulSoup
import requests

from app.scraper.base import BaseInternshipScraper, ScrapedInternship, ScraperSourceMetadata
from app.scraper.search_config import (
    detect_matching_city,
    is_internship_listing,
    match_subcategories,
    parse_deadline_date,
)

CITY_URLS: dict[str, tuple[tuple[str, bool], ...]] = {
    "Peshawar": (
        ("https://www.jobz.pk/internship-jobs-in-peshawar/", True),
        ("https://www.jobz.pk/peshawar-jobs/", False),
    ),
    "Islamabad": (
        ("https://www.jobz.pk/internship-jobs-in-islamabad/", True),
        ("https://www.jobz.pk/islamabad-jobs/", False),
    ),
    "Lahore": (
        ("https://www.jobz.pk/internship-jobs-in-lahore/", True),
        ("https://www.jobz.pk/lahore-jobs/", False),
    ),
}


class JobzPkScraper(BaseInternshipScraper):
    """Collects public internship listings from Jobz.pk city internship pages."""

    metadata = ScraperSourceMetadata(
        key="jobz_pk",
        display_name="Jobz.pk",
        base_url="https://www.jobz.pk/",
        terms_note="Public Pakistani jobs & internships board; robots.txt permits crawling.",
    )

    def search(
        self, cities: list[str], subcategories: list[str], limit: int = 15
    ) -> list[ScrapedInternship]:
        collected: list[ScrapedInternship] = []
        seen_urls: set[str] = set()

        for city in cities:
            urls_for_city = CITY_URLS.get(city, ())
            for page_url, is_intern_page in urls_for_city:
                if len(collected) >= limit:
                    break
                try:
                    html = self.fetch_html(page_url, check_robots=True, polite_delay=True)
                except requests.RequestException:
                    continue

                parsed = self.parse_city_listings(
                    html=html,
                    city_hint=city,
                    selected_cities=cities,
                    selected_subcategories=subcategories,
                    from_internship_section=is_intern_page,
                    limit=limit - len(collected),
                    seen_urls=seen_urls,
                )
                collected.extend(parsed)

        return collected[:limit]

    def parse_city_listings(
        self,
        html: str,
        city_hint: str,
        selected_cities: list[str],
        selected_subcategories: list[str],
        from_internship_section: bool = True,
        limit: int = 15,
        seen_urls: set[str] | None = None,
    ) -> list[ScrapedInternship]:
        """Parse Jobz.pk div.row_container rows and verify subcategory/city criteria."""
        soup = BeautifulSoup(html, "html.parser")
        rows = soup.select("div.row_container")
        seen = seen_urls if seen_urls is not None else set()
        results: list[ScrapedInternship] = []

        for row in rows:
            if len(results) >= limit:
                break

            link_el = row.select_one("div.cell50 a")
            date_el = row.select_one("div.cell51")
            if not link_el:
                continue

            title = " ".join(link_el.get_text().split())
            href = (link_el.get("href") or "").strip()
            if not title or not href or "_jobs-" not in href:
                continue

            application_url = self.absolute_url(self.metadata.base_url, href)
            if application_url.lower() in seen:
                continue

            if not is_internship_listing(
                title, from_internship_section=from_internship_section
            ):
                continue

            detail_meta = self._fetch_detail_metadata(application_url)
            company = detail_meta.get("Organization") or self._infer_company(title)
            location = detail_meta.get("Vacancy Location") or city_hint
            industry = detail_meta.get("Job Industry") or ""
            education = detail_meta.get("Education") or ""
            posted = detail_meta.get("Date Posted / Updated") or (
                " ".join(date_el.get_text().split()) if date_el else ""
            )

            description_parts = [
                f"{title} at {company}.",
                f"Industry: {industry}." if industry else "",
                f"Education: {education}." if education else "",
                f"Posted: {posted}." if posted else "",
            ]
            description = " ".join(part for part in description_parts if part)

            if not is_internship_listing(
                title, description, from_internship_section=from_internship_section
            ):
                continue

            matched_city = detect_matching_city(
                location_text=location,
                title_text=title,
                description_text=description,
                selected_cities=selected_cities,
            )
            if not matched_city:
                continue

            matched_subs = match_subcategories(
                text=f"{industry} {description}",
                selected_subcategories=selected_subcategories,
                title=title,
            )
            if not matched_subs:
                continue

            deadline_str, is_expired = parse_deadline_date(
                f"{detail_meta.get('Expected Last Date', '')} {description}"
            )
            if is_expired and deadline_str:
                description = f"[Potentially Expired — Deadline: {deadline_str}] {description}"
            elif deadline_str:
                description = f"[Apply by: {deadline_str}] {description}"

            seen.add(application_url.lower())
            results.append(
                ScrapedInternship(
                    title=title,
                    company=company,
                    location=matched_city,
                    description=description[:2000],
                    application_url=application_url,
                    source_name=self.metadata.display_name,
                    required_skills=", ".join(matched_subs),
                )
            )

        return results

    def _fetch_detail_metadata(self, detail_url: str) -> dict[str, str]:
        metadata: dict[str, str] = {}
        try:
            html = self.fetch_html(detail_url, check_robots=False, polite_delay=True)
            soup = BeautifulSoup(html, "html.parser")
            for row in soup.select("div.row_job_detail"):
                c1 = row.select_one("div.job_detail_cell1")
                c2 = row.select_one("div.job_detail_cell2")
                if c1 and c2:
                    key = " ".join(c1.get_text().split()).rstrip(":")
                    val = " ".join(c2.get_text().split())
                    if key and val:
                        metadata[key] = val
        except requests.RequestException:
            pass
        return metadata

    @staticmethod
    def _infer_company(title: str) -> str:
        return (
            title.split(" Jobs")[0].split(" Internship")[0][:120]
            or "Employer via Jobz.pk"
        )
