"""Tests for the Expanded Category/Subcategory Internship Search Engine."""

from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest
import requests
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.internship import Internship
from app.scraper.base import ScrapedInternship, ScraperPermissionError
from app.scraper.manager import save_scraped_internships, search_internships_on_demand
from app.scraper.search_config import (
    ALLOWED_CATEGORIES,
    ALLOWED_SUBCATEGORIES,
    CATEGORY_SUBCATEGORIES,
    match_subcategories,
    parse_deadline_date,
)
from app.scraper.sources.internship_jobs_com_pk import InternshipJobsComPkScraper
from app.scraper.sources.jobz_pk import JobzPkScraper
from app.scraper.sources.mustakbil import MustakbilScraper
from app.scraper.sources.pakistan_jobs_bank import PakistanJobsBankScraper

FAKE_JOBZ_LIST_HTML = """
<div class="row_container">
  <div class="cell50">
    <a href="https://www.jobz.pk/tesco-paid-internship-program-2027-for-finance-engineering_jobs-792742.html">
      TESCO Paid Internship Program 2027 for Finance &amp; Engineering
    </a>
  </div>
  <div class="cell51">2026/12/05</div>
</div>
"""

FAKE_JOBZ_DETAIL_HTML = """
<div class="job_detail">
  <div class="row_job_detail">
    <div class="job_detail_cell1">Vacancy Location:</div>
    <div class="job_detail_cell2">Peshawar, KPK, Pakistan</div>
  </div>
  <div class="row_job_detail">
    <div class="job_detail_cell1">Organization:</div>
    <div class="job_detail_cell2">TESCO Peshawar</div>
  </div>
  <div class="row_job_detail">
    <div class="job_detail_cell1">Job Industry:</div>
    <div class="job_detail_cell2">Power Engineering &amp; Corporate Finance</div>
  </div>
</div>
"""

FAKE_MUSTAKBIL_HTML = """
<div class="jl-identity">
  <h3 class="jc-title">
    <a class="jc-title__link" href="/jobs/job/1439100">Frontend React Developer Intern</a>
  </h3>
  <p class="jc-byline">
    <span class="jc-byline__company"><span class="jc-byline__name">Lahore Tech Pvt Ltd</span></span>
    <span class="jc-byline__place"><span>Lahore, Pakistan</span></span>
  </p>
</div>
<div class="jl-identity">
  <h3 class="jc-title">
    <a class="jc-title__link" href="/jobs/job/1439101">Senior Sales Director</a>
  </h3>
  <p class="jc-byline">
    <span class="jc-byline__company"><span class="jc-byline__name">Lahore Corp</span></span>
    <span class="jc-byline__place"><span>Lahore, Pakistan</span></span>
  </p>
</div>
"""

FAKE_PJB_LIST_HTML = """
<div>
  <a href="/Jobs/75821/NUST-University-Islamabad-Jobs-Trainees/">
    NUST University Islamabad Jobs December 2026 Trainees
  </a>
</div>
"""

FAKE_PJB_DETAIL_HTML = """
<table>
  <tr><td>City / Location: Islamabad, Pakistan</td></tr>
  <tr><td>Embedded Systems &amp; Electronics Engineering Research Trainees at NUST Islamabad</td></tr>
</table>
"""


class _FakeSession:
    def __init__(self, responses: dict[str, tuple[int, str]]) -> None:
        self.headers: dict[str, str] = {}
        self._responses = responses

    def get(self, url: str, timeout: int = 12):
        status_code, text = self._responses.get(url, (404, ""))
        return SimpleNamespace(
            status_code=status_code,
            text=text,
            raise_for_status=lambda: None
            if status_code < 400
            else (_ for _ in ()).throw(requests.HTTPError(f"HTTP {status_code}")),
        )


def test_search_options_returns_all_exact_categories_and_subcategories(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    resp = client.get("/api/internships/search/options", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()

    assert data["cities"] == ["Peshawar", "Islamabad", "Lahore"]
    assert len(data["categories"]) == 8
    returned_map = {c["name"]: tuple(c["subcategories"]) for c in data["categories"]}
    assert returned_map == CATEGORY_SUBCATEGORIES
    assert len(ALLOWED_CATEGORIES) == 8
    assert len(ALLOWED_SUBCATEGORIES) == 87


def test_jobz_pk_parses_city_and_exact_subcategory_only() -> None:
    session = _FakeSession(
        {
            "https://www.jobz.pk/tesco-paid-internship-program-2027-for-finance-engineering_jobs-792742.html": (
                200,
                FAKE_JOBZ_DETAIL_HTML,
            )
        }
    )
    scraper = JobzPkScraper(session=session)  # type: ignore[arg-type]
    scraper.delay_seconds = 0

    matches = scraper.parse_city_listings(
        html=FAKE_JOBZ_LIST_HTML,
        city_hint="Peshawar",
        selected_cities=["Peshawar"],
        selected_subcategories=["Power & Energy Engineering", "NLP"],
        from_internship_section=True,
    )
    assert len(matches) == 1
    assert matches[0].company == "TESCO Peshawar"
    assert matches[0].location == "Peshawar"
    # Must NOT mislabel as NLP
    assert matches[0].required_skills == "Power & Energy Engineering"

    # Irrelevant subcategory returns empty
    unrelated = scraper.parse_city_listings(
        html=FAKE_JOBZ_LIST_HTML,
        city_hint="Peshawar",
        selected_cities=["Peshawar"],
        selected_subcategories=["Physiotherapy"],
        from_internship_section=True,
    )
    assert unrelated == []


def test_mustakbil_filters_out_senior_jobs_and_matches_subcategory() -> None:
    scraper = MustakbilScraper(session=_FakeSession({}))  # type: ignore[arg-type]
    matches = scraper.parse_city_listings(
        html=FAKE_MUSTAKBIL_HTML,
        city_hint="Lahore",
        selected_cities=["Lahore"],
        selected_subcategories=["Frontend Development", "Sales & Growth"],
        fetch_details=False,
    )
    assert len(matches) == 1
    assert matches[0].title == "Frontend React Developer Intern"
    assert matches[0].location == "Lahore"
    assert matches[0].required_skills == "Frontend Development"


def test_pakistan_jobs_bank_parses_real_matches() -> None:
    session = _FakeSession(
        {
            "https://www.pakistanjobsbank.com/Jobs/75821/NUST-University-Islamabad-Jobs-Trainees/": (
                200,
                FAKE_PJB_DETAIL_HTML,
            )
        }
    )
    scraper = PakistanJobsBankScraper(session=session)  # type: ignore[arg-type]
    scraper.delay_seconds = 0
    matches = scraper.parse_listings(
        html=FAKE_PJB_LIST_HTML,
        selected_cities=["Islamabad"],
        selected_subcategories=["Embedded Systems", "Electronics Engineering"],
    )
    assert len(matches) == 1
    assert matches[0].location == "Islamabad"
    assert matches[0].source_name == "PakistanJobsBank.com"
    assert "Embedded Systems" in (matches[0].required_skills or "")


def test_robots_txt_disallow_blocks_access() -> None:
    session = _FakeSession(
        {
            "https://example.org/robots.txt": (
                200,
                "User-agent: *\nDisallow: /private-jobs/\n",
            )
        }
    )
    scraper = MustakbilScraper(session=session)  # type: ignore[arg-type]
    with pytest.raises(ScraperPermissionError):
        scraper.ensure_allowed_by_robots("https://example.org/private-jobs/list")


def test_search_validation_rejects_invalid_category_subcategory_city(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    bad_city = client.post(
        "/api/internships/search",
        headers=auth_headers,
        json={"subcategories": ["Python Development"], "cities": ["Karachi"]},
    )
    assert bad_city.status_code == 422

    bad_cat = client.post(
        "/api/internships/search",
        headers=auth_headers,
        json={
            "categories": ["Space Tourism"],
            "subcategories": ["Python Development"],
            "cities": ["Islamabad"],
        },
    )
    assert bad_cat.status_code == 422

    bad_sub = client.post(
        "/api/internships/search",
        headers=auth_headers,
        json={"subcategories": ["Quantum Magic"], "cities": ["Islamabad"]},
    )
    assert bad_sub.status_code == 422

    mismatched_sub = client.post(
        "/api/internships/search",
        headers=auth_headers,
        json={
            "categories": ["Healthcare & Medical"],
            "subcategories": ["Python Development"],
            "cities": ["Islamabad"],
        },
    )
    assert mismatched_sub.status_code == 422


def test_search_deduplicates_handles_failures_and_empty_results(
    db_session: Session,
    sample_student,
    second_student,
) -> None:
    items = [
        ScrapedInternship(
            title="Python Backend Intern",
            company="Islamabad Labs",
            location="Islamabad",
            description="Python and FastAPI backend internship in Islamabad.",
            application_url="https://www.mustakbil.com/jobs/job/8888",
            source_name="Mustakbil.com",
            required_skills="Backend Development, Python Development",
        ),
        ScrapedInternship(
            title="Python Backend Intern",
            company="Islamabad Labs",
            location="Islamabad",
            description="Duplicate same URL",
            application_url="https://www.mustakbil.com/jobs/job/8888",
            source_name="Mustakbil.com",
            required_skills="Backend Development",
        ),
    ]
    inserted, skipped = save_scraped_internships(db_session, items)
    assert inserted == 1
    assert skipped == 1
    assert len(list(db_session.scalars(select(Internship)).all())) == 1

    class _FailingSource:
        metadata = JobzPkScraper.metadata

        def search(self, cities, subcategories, limit=15):
            raise RuntimeError("Site unreachable")

    class _EmptySource:
        metadata = MustakbilScraper.metadata

        def search(self, cities, subcategories, limit=15):
            return []

    class _MatchingSource:
        metadata = MustakbilScraper.metadata

        def search(self, cities, subcategories, limit=15):
            return items[:1]

    # When Student 1 submits an explicit search, matching results are returned and linked ONLY to Student 1
    res = search_internships_on_demand(
        db=db_session,
        categories=["Software & Web Development"],
        subcategories=["Python Development"],
        cities=["Islamabad"],
        student_id=sample_student.id,
        scraper_overrides={
            "internship_jobs_com_pk": _EmptySource(),  # type: ignore[dict-item]
            "jobz_pk": _FailingSource(),  # type: ignore[dict-item]
            "mustakbil": _MatchingSource(),  # type: ignore[dict-item]
            "pakistan_jobs_bank": _EmptySource(),  # type: ignore[dict-item]
        },
    )
    assert len(res.warnings) == 1
    assert res.total_matches == 1
    assert res.skipped_duplicates == 1
    assert res.internships[0].required_skills == "Python Development"

    # Student 2 still has 0 linked internships even though Student 1 searched
    from app.models.student_internship import StudentInternship

    assert (
        list(
            db_session.scalars(
                select(StudentInternship).where(
                    StudentInternship.student_id == second_student.id
                )
            ).all()
        )
        == []
    )

    # Unrelated subcategory returns empty results
    empty_res = search_internships_on_demand(
        db=db_session,
        categories=["Healthcare & Medical"],
        subcategories=["Physiotherapy"],
        cities=["Peshawar"],
        scraper_overrides={
            "internship_jobs_com_pk": _EmptySource(),  # type: ignore[dict-item]
            "jobz_pk": _EmptySource(),  # type: ignore[dict-item]
            "mustakbil": _EmptySource(),  # type: ignore[dict-item]
            "pakistan_jobs_bank": _EmptySource(),  # type: ignore[dict-item]
        },
    )
    assert empty_res.total_matches == 0
    assert empty_res.internships == []
    assert empty_res.outcome_status == "no_matches"


def test_content_writing_about_ai_not_classified_as_ai_engineering() -> None:
    title = "Content Writing Intern (AI & Tech)"
    desc = (
        "Centrox AI Islamabad. Research artificial intelligence and software topics, "
        "draft blog posts and social media content, and apply SEO concepts. Apply by 11 Jan 2027."
    )
    matched = match_subcategories(
        text=desc,
        selected_subcategories=[
            "Artificial Intelligence",
            "Software Testing / QA",
            "Content Writing",
            "SEO",
            "Social Media Marketing",
        ],
        title=title,
    )
    assert "Artificial Intelligence" not in matched
    assert "Software Testing / QA" not in matched
    assert set(matched) == {"Content Writing", "SEO", "Social Media Marketing"}

    deadline, is_expired = parse_deadline_date(desc)
    assert deadline == "11 Jan 2027"
    assert is_expired is False

    past_deadline, past_expired = parse_deadline_date("Last Date To Apply: 10 January 2020")
    assert past_deadline == "10 January 2020"
    assert past_expired is True


def test_title_for_other_city_not_misclassified_to_hq_city() -> None:
    from app.scraper.search_config import detect_matching_city

    city = detect_matching_city(
        location_text="Fazaia Postgraduate Medical Institute, Islamabad, for training at PAF Hospital Faisal, Karachi",
        title_text="PAF Hospital Faisal Karachi Jobs 2026 for Multiple FCPS Postgraduate Trainee Posts",
        selected_cities=["Islamabad"],
    )
    assert city is None


def test_internship_jobs_com_pk_adapter_and_outcome_states(db_session: Session) -> None:
    list_html = """
    <article>
      <a href="https://internship.jobs.com.pk/2026/12/01/uol-mto-accounts-finance-lahore/">
        University of Lahore Jobs 2026 for Management Trainee Officers in Accounts, Finance and Internal Audit
      </a>
    </article>
    """
    detail_html = """
    <div class="entry-content">
      <table>
        <tr><th>Name of Organization</th><td>University of Lahore</td></tr>
        <tr><th>Job Location</th><td>Lahore, Punjab, Pakistan</td></tr>
        <tr><th>Last Date To Apply</th><td>28 December 2026</td></tr>
      </table>
      <p>Management Trainee Officers (MTO) in Accounts, Finance and Internal Audit.</p>
    </div>
    """
    session = _FakeSession(
        {
            "https://internship.jobs.com.pk/2026/12/01/uol-mto-accounts-finance-lahore/": (
                200,
                detail_html,
            )
        }
    )
    scraper = InternshipJobsComPkScraper(session=session)  # type: ignore[arg-type]
    scraper.delay_seconds = 0

    matches = scraper.parse_listings(
        html=list_html,
        selected_cities=["Lahore"],
        selected_subcategories=["Financial Accounting", "Auditing", "Business Administration"],
    )
    assert len(matches) == 1
    assert matches[0].company == "University of Lahore"
    assert matches[0].location == "Lahore"
    assert set((matches[0].required_skills or "").split(", ")) == {
        "Financial Accounting",
        "Auditing",
        "Business Administration",
    }

    # Verify source_inaccessible outcome when all sources raise ScraperPermissionError
    class _RestrictedSource:
        metadata = JobzPkScraper.metadata

        def search(self, cities, subcategories, limit=15):
            raise ScraperPermissionError("HTTP 403")

    inaccessible_res = search_internships_on_demand(
        db=db_session,
        subcategories=["Physiotherapy"],
        cities=["Peshawar"],
        scraper_overrides={
            k: _RestrictedSource()  # type: ignore[dict-item]
            for k in ("internship_jobs_com_pk", "pakistan_jobs_bank", "mustakbil", "jobz_pk")
        },
    )
    assert inaccessible_res.outcome_status == "source_inaccessible"

    # Verify search_failed outcome when all sources fail with unexpected errors
    class _CrashingSource:
        metadata = MustakbilScraper.metadata

        def search(self, cities, subcategories, limit=15):
            raise ConnectionError("Network timeout")

    failed_res = search_internships_on_demand(
        db=db_session,
        subcategories=["Physiotherapy"],
        cities=["Peshawar"],
        scraper_overrides={
            k: _CrashingSource()  # type: ignore[dict-item]
            for k in ("internship_jobs_com_pk", "pakistan_jobs_bank", "mustakbil", "jobz_pk")
        },
    )
    assert failed_res.outcome_status == "search_failed"
