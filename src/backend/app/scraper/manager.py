"""On-demand internship search orchestration and duplicate-safe database storage."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

import requests
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.internship import Internship
from app.models.student_internship import StudentInternship
from app.schemas.internship import (
    InternshipResponse,
    InternshipSearchResponse,
    ScraperSourceInfo,
    SourceExecutionStatus,
)
from app.scraper.base import (
    BaseInternshipScraper,
    ScrapedInternship,
    ScraperPermissionError,
)
from app.scraper.search_config import (
    SUBCATEGORY_TO_CATEGORY,
    detect_matching_city,
    is_internship_listing,
    match_subcategories,
    parse_deadline_date,
)
from app.scraper.sources.internship_jobs_com_pk import InternshipJobsComPkScraper
from app.scraper.sources.jobz_pk import JobzPkScraper
from app.scraper.sources.mustakbil import MustakbilScraper
from app.scraper.sources.pakistan_jobs_bank import PakistanJobsBankScraper

SCRAPER_REGISTRY: dict[str, type[BaseInternshipScraper]] = {
    InternshipJobsComPkScraper.metadata.key: InternshipJobsComPkScraper,
    PakistanJobsBankScraper.metadata.key: PakistanJobsBankScraper,
    MustakbilScraper.metadata.key: MustakbilScraper,
    JobzPkScraper.metadata.key: JobzPkScraper,
}


def list_scraper_sources() -> list[ScraperSourceInfo]:
    """Return metadata for all legitimate registered internship sources."""
    return [
        ScraperSourceInfo(
            key=scraper_cls.metadata.key,
            display_name=scraper_cls.metadata.display_name,
            base_url=scraper_cls.metadata.base_url,
            terms_note=scraper_cls.metadata.terms_note,
        )
        for scraper_cls in SCRAPER_REGISTRY.values()
    ]


def _normalize_signature(title: str, company: str, location: str) -> tuple[str, str, str]:
    return (
        " ".join(title.lower().split()),
        " ".join(company.lower().split()),
        " ".join(location.lower().split()),
    )


def save_scraped_internships(
    db: Session, items: list[ScrapedInternship]
) -> tuple[int, int]:
    """Insert unique real internships into the database, skipping duplicates."""
    existing_urls = {
        url.lower()
        for url in db.scalars(select(Internship.application_url)).all()
        if url
    }
    existing_signatures = {
        _normalize_signature(title, company, location)
        for title, company, location in db.execute(
            select(Internship.title, Internship.company, Internship.location)
        ).all()
    }

    inserted_count = 0
    skipped_count = 0
    now = datetime.now(timezone.utc)

    for item in items:
        normalized_url = item.application_url.strip().lower()
        signature = _normalize_signature(item.title, item.company, item.location)

        if normalized_url in existing_urls or signature in existing_signatures:
            skipped_count += 1
            continue

        record = Internship(
            title=item.title[:255],
            company=item.company[:255],
            location=item.location[:255],
            description=item.description,
            application_url=item.application_url.strip()[:500],
            source_name=item.source_name[:100],
            required_skills=item.required_skills,
            is_active=True,
            scraped_at=now,
        )
        db.add(record)
        existing_urls.add(normalized_url)
        existing_signatures.add(signature)
        inserted_count += 1

    if inserted_count > 0:
        db.commit()

    return inserted_count, skipped_count


def _resolve_persisted_internships(
    db: Session, items: list[ScrapedInternship]
) -> list[Internship]:
    """Resolve persisted Internship ORM rows corresponding to scraped items."""
    if not items:
        return []

    urls = list({item.application_url.strip()[:500] for item in items if item.application_url})
    url_lower_set = {u.lower() for u in urls}
    sig_set = {_normalize_signature(i.title, i.company, i.location) for i in items}

    candidates = list(
        db.scalars(
            select(Internship)
            .where(
                Internship.is_active.is_(True),
                or_(
                    func.lower(Internship.application_url).in_(url_lower_set),
                    Internship.title.in_([i.title[:255] for i in items]),
                ),
            )
            .order_by(Internship.created_at.desc(), Internship.id.desc())
        ).all()
    )

    resolved: list[Internship] = []
    seen_ids: set[int] = set()
    for row in candidates:
        if row.id in seen_ids:
            continue
        row_sig = _normalize_signature(row.title, row.company, row.location)
        if row.application_url.strip().lower() in url_lower_set or row_sig in sig_set:
            seen_ids.add(row.id)
            resolved.append(row)
    return resolved


def _link_student_internships(
    db: Session,
    student_id: int,
    matched_pairs: list[tuple[Internship, list[str]]],
) -> None:
    """Associate matched internships with the searching student without duplicating links."""
    if not matched_pairs:
        return

    internship_ids = [item.id for item, _ in matched_pairs]
    existing_links = {
        link.internship_id: link
        for link in db.scalars(
            select(StudentInternship).where(
                StudentInternship.student_id == student_id,
                StudentInternship.internship_id.in_(internship_ids),
            )
        ).all()
    }

    changed = False
    for internship, matched_subs in matched_pairs:
        subs_text = ", ".join(matched_subs)
        existing = existing_links.get(internship.id)
        if existing:
            merged = list(
                dict.fromkeys(
                    [
                        s.strip()
                        for s in (existing.matched_subcategories or "").split(",")
                        if s.strip()
                    ]
                    + matched_subs
                )
            )
            merged_text = ", ".join(merged)
            if existing.matched_subcategories != merged_text:
                existing.matched_subcategories = merged_text
                changed = True
        else:
            db.add(
                StudentInternship(
                    student_id=student_id,
                    internship_id=internship.id,
                    matched_subcategories=subs_text,
                )
            )
            changed = True

    if changed:
        db.commit()


def _match_stored_internship(
    internship: Internship,
    selected_subcategories: list[str],
    selected_cities: list[str],
) -> tuple[list[str], bool]:
    """Verify stored internship genuinely matches selected city and subcategories.

    Returns (matched_subcategories, relevance_unverified).
    """
    if not is_internship_listing(
        internship.title,
        internship.description,
        from_internship_section=(
            internship.source_name in ("Jobz.pk", "Jobs.com.pk Internships")
        ),
    ):
        return [], False

    matched_city = detect_matching_city(
        location_text=internship.location,
        title_text=internship.title,
        description_text=internship.description,
        selected_cities=selected_cities,
    )
    if not matched_city:
        return [], False

    classification_text = internship.description
    if internship.source_name == "PakistanJobsBank.com":
        classification_text = PakistanJobsBankScraper._clean_for_classification(
            internship.description
        )

    matched_subs = match_subcategories(
        text=classification_text,
        selected_subcategories=selected_subcategories,
        title=internship.title,
    )
    if not matched_subs:
        return [], False

    if len(internship.description.strip()) < 15:
        return matched_subs, True

    return matched_subs, False


def search_internships_on_demand(
    db: Session,
    subcategories: list[str],
    cities: list[str],
    categories: list[str] | None = None,
    limit_per_source: int = 15,
    student_id: int | None = None,
    scraper_overrides: dict[str, BaseInternshipScraper] | None = None,
) -> InternshipSearchResponse:
    """Search legitimate sources on demand, link results to student_id, and report outcomes."""
    unique_subcategories = list(dict.fromkeys(subcategories))
    unique_cities = list(dict.fromkeys(cities))
    derived_categories = list(
        dict.fromkeys(
            categories
            if categories
            else [
                SUBCATEGORY_TO_CATEGORY[sub]
                for sub in unique_subcategories
                if sub in SUBCATEGORY_TO_CATEGORY
            ]
        )
    )

    collected_items: list[ScrapedInternship] = []
    warnings: list[str] = []
    source_statuses: list[SourceExecutionStatus] = []

    def _run_single_source(key: str, scraper_cls: type[BaseInternshipScraper]):
        scraper = (
            scraper_overrides[key]
            if scraper_overrides and key in scraper_overrides
            else scraper_cls()
        )
        display_name = scraper.metadata.display_name
        try:
            items = scraper.search(
                cities=unique_cities,
                subcategories=unique_subcategories,
                limit=limit_per_source,
            )
            return (
                items,
                SourceExecutionStatus(
                    source_name=display_name,
                    status="accessible",
                    matches_found=len(items),
                ),
                None,
            )
        except ScraperPermissionError as exc:
            msg = str(exc)
            return (
                [],
                SourceExecutionStatus(
                    source_name=display_name,
                    status="inaccessible",
                    error=msg,
                ),
                f"{display_name}: {msg}",
            )
        except requests.HTTPError as exc:
            status_code = exc.response.status_code if exc.response is not None else None
            if status_code in (401, 403, 429):
                msg = f"Access restricted (HTTP {status_code})."
                status_obj = SourceExecutionStatus(
                    source_name=display_name,
                    status="inaccessible",
                    error=msg,
                )
            else:
                msg = str(exc)
                status_obj = SourceExecutionStatus(
                    source_name=display_name,
                    status="failed",
                    error=msg,
                )
            return [], status_obj, f"{display_name}: {msg}"
        except Exception as exc:
            msg = str(exc)
            return (
                [],
                SourceExecutionStatus(
                    source_name=display_name,
                    status="failed",
                    error=msg,
                ),
                f"{display_name}: {msg}",
            )

    with ThreadPoolExecutor(max_workers=len(SCRAPER_REGISTRY)) as executor:
        futures = [
            executor.submit(_run_single_source, key, scraper_cls)
            for key, scraper_cls in SCRAPER_REGISTRY.items()
        ]
        for future in as_completed(futures):
            items, status_obj, warning_msg = future.result()
            collected_items.extend(items)
            source_statuses.append(status_obj)
            if warning_msg:
                warnings.append(warning_msg)

    newly_added, skipped_duplicates = save_scraped_internships(db, collected_items)

    # Resolve only the internships discovered in THIS live search (plus any already owned by this student if a source failed)
    candidate_rows = _resolve_persisted_internships(db, collected_items)
    if student_id is not None and warnings:
        student_owned = list(
            db.scalars(
                select(Internship)
                .join(StudentInternship, StudentInternship.internship_id == Internship.id)
                .where(
                    StudentInternship.student_id == student_id,
                    Internship.is_active.is_(True),
                )
            ).all()
        )
        seen_ids = {r.id for r in candidate_rows}
        for owned in student_owned:
            if owned.id not in seen_ids:
                candidate_rows.append(owned)

    matched_pairs: list[tuple[Internship, list[str]]] = []
    matched_responses: list[InternshipResponse] = []
    unverified_count = 0

    for item in candidate_rows:
        matched_subs, is_unverified = _match_stored_internship(
            item, unique_subcategories, unique_cities
        )
        if not matched_subs:
            continue
        if is_unverified:
            unverified_count += 1
        matched_pairs.append((item, matched_subs))

        deadline_str, is_expired = parse_deadline_date(item.description)
        response_item = InternshipResponse.model_validate(item)
        response_item.required_skills = ", ".join(matched_subs)
        response_item.deadline_text = deadline_str
        response_item.is_potentially_expired = is_expired
        matched_responses.append(response_item)

    if student_id is not None and matched_pairs:
        _link_student_internships(db, student_id, matched_pairs)

    accessible_count = sum(1 for s in source_statuses if s.status == "accessible")
    inaccessible_count = sum(1 for s in source_statuses if s.status == "inaccessible")
    failed_count = sum(1 for s in source_statuses if s.status == "failed")

    if matched_responses:
        if unverified_count == len(matched_responses):
            outcome_status = "relevance_unverified"
            outcome_message = (
                "Results were found, but full listing details could not be verified."
            )
        else:
            outcome_status = "matches_found"
            outcome_message = (
                f"Found {len(matched_responses)} matching internship(s) across accessible sources."
            )
    elif accessible_count == 0 and inaccessible_count > 0:
        outcome_status = "source_inaccessible"
        outcome_message = (
            "Supported internship sources could not be accessed due to website restrictions."
        )
    elif accessible_count == 0 and failed_count > 0:
        outcome_status = "search_failed"
        outcome_message = (
            "Search failed because internship sources could not be reached."
        )
    else:
        outcome_status = "no_matches"
        outcome_message = "No matching internships found."

    return InternshipSearchResponse(
        internships=matched_responses,
        total_matches=len(matched_responses),
        newly_added=newly_added,
        skipped_duplicates=skipped_duplicates,
        selected_categories=derived_categories,
        selected_subcategories=unique_subcategories,
        selected_cities=unique_cities,
        outcome_status=outcome_status,
        outcome_message=outcome_message,
        source_statuses=source_statuses,
        warnings=warnings,
    )
