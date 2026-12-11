"""Mustakbil.com internship & entry-level search adapter for Pakistani cities."""

from bs4 import BeautifulSoup
import requests

from app.scraper.base import BaseInternshipScraper, ScrapedInternship, ScraperSourceMetadata
from app.scraper.search_config import (
    detect_matching_city,
    is_internship_listing,
    match_subcategories,
    parse_deadline_date,
)

CITY_URLS: dict[str, str] = {
    "Peshawar": "https://www.mustakbil.com/jobs/pakistan/peshawar",
    "Islamabad": "https://www.mustakbil.com/jobs/pakistan/islamabad",
    "Lahore": "https://www.mustakbil.com/jobs/pakistan/lahore",
}


class MustakbilScraper(BaseInternshipScraper):
    """Collects public internship & entry-level listings from Mustakbil.com."""

    metadata = ScraperSourceMetadata(
        key="mustakbil",
        display_name="Mustakbil.com",
        base_url="https://www.mustakbil.com/",
        terms_note="Public Pakistani job portal; robots.txt permits city job listings.",
    )

    def search(
        self, cities: list[str], subcategories: list[str], limit: int = 15
    ) -> list[ScrapedInternship]:
        collected: list[ScrapedInternship] = []
        seen_urls: set[str] = set()

        for city in cities:
            if len(collected) >= limit:
                break
            url = CITY_URLS.get(city)
            if not url:
                continue
            try:
                html = self.fetch_html(url, check_robots=True, polite_delay=True)
            except requests.RequestException:
                continue

            parsed = self.parse_city_listings(
                html=html,
                city_hint=city,
                selected_cities=cities,
                selected_subcategories=subcategories,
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
        limit: int = 15,
        seen_urls: set[str] | None = None,
        fetch_details: bool = True,
    ) -> list[ScrapedInternship]:
        """Parse Mustakbil div.jl-identity cards and verify city + subcategory."""
        soup = BeautifulSoup(html, "html.parser")
        cards = soup.select("div.jl-identity")
        seen = seen_urls if seen_urls is not None else set()
        results: list[ScrapedInternship] = []

        for card in cards:
            if len(results) >= limit:
                break

            title_link = card.select_one("h3.jc-title a.jc-title__link")
            company_el = card.select_one("span.jc-byline__name")
            place_el = card.select_one("span.jc-byline__place")

            if not title_link:
                continue

            title = " ".join(title_link.get_text().split())
            href = (title_link.get("href") or "").strip()
            if not title or not href:
                continue

            application_url = self.absolute_url(self.metadata.base_url, href)
            if application_url.lower() in seen:
                continue

            company = (
                " ".join(company_el.get_text().split())
                if company_el
                else "Employer via Mustakbil.com"
            )
            raw_location = (
                " ".join(place_el.get_text().split()) if place_el else city_hint
            )
            base_desc = f"{title} at {company} ({raw_location})."

            if not is_internship_listing(title, base_desc, from_internship_section=False):
                continue

            matched_city = detect_matching_city(
                location_text=raw_location,
                title_text=title,
                description_text=base_desc,
                selected_cities=selected_cities,
            )
            if not matched_city:
                continue

            detail_desc = (
                self._fetch_detail_description(application_url)
                if fetch_details
                else ""
            )
            description = detail_desc or base_desc

            if not is_internship_listing(title, description, from_internship_section=False):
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

    def _fetch_detail_description(self, detail_url: str) -> str:
        try:
            html = self.fetch_html(detail_url, check_robots=False, polite_delay=True)
            soup = BeautifulSoup(html, "html.parser")
            main_el = soup.select_one("main, article, div.job-description")
            if main_el:
                text = " ".join(main_el.get_text(" ", strip=True).split())
                if text:
                    return text[:2000]
        except requests.RequestException:
            pass
        return ""
