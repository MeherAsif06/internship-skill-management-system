"""Schemas for Internship listings and On-Demand Category/Subcategory Search."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.scraper.search_config import (
    ALLOWED_CATEGORIES,
    ALLOWED_SUBCATEGORIES,
    SUBCATEGORY_TO_CATEGORY,
)

AllowedCity = Literal["Peshawar", "Islamabad", "Lahore"]
SearchOutcomeStatus = Literal[
    "matches_found",
    "no_matches",
    "source_inaccessible",
    "search_failed",
    "relevance_unverified",
]


class InternshipSummary(BaseModel):
    """Compact internship summary embedded in application history."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    company: str
    location: str
    application_url: str
    source_name: str


class InternshipResponse(BaseModel):
    """Full internship record returned to students and dashboard."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    company: str
    location: str
    description: str
    application_url: str
    source_name: str
    required_skills: str | None = None
    is_active: bool
    scraped_at: datetime | None = None
    created_at: datetime
    deadline_text: str | None = None
    is_potentially_expired: bool = False


class ScraperSourceInfo(BaseModel):
    """Metadata describing a registered internship source."""

    key: str
    display_name: str
    base_url: str
    terms_note: str


class SourceExecutionStatus(BaseModel):
    """Outcome for a single source during an on-demand search."""

    source_name: str
    status: Literal["accessible", "inaccessible", "failed"]
    matches_found: int = 0
    error: str | None = None


class CategoryGroupSchema(BaseModel):
    """Main internship category paired with its exact subcategories."""

    name: str
    subcategories: list[str]


class InternshipSearchOptionsResponse(BaseModel):
    """Available main categories, subcategories, allowed cities, and active sources."""

    categories: list[CategoryGroupSchema]
    cities: list[str]
    sources: list[ScraperSourceInfo]


class InternshipSearchRequest(BaseModel):
    """Student-initiated on-demand internship search criteria."""

    categories: list[str] = Field(default_factory=list)
    subcategories: list[str] = Field(..., min_length=1)
    cities: list[AllowedCity] = Field(..., min_length=1)
    limit_per_source: int = Field(default=15, ge=1, le=30)

    @field_validator("categories")
    @classmethod
    def validate_categories(cls, values: list[str]) -> list[str]:
        invalid = [val for val in values if val not in ALLOWED_CATEGORIES]
        if invalid:
            raise ValueError(
                f"Invalid internship categories: {invalid}. Must be one of {list(ALLOWED_CATEGORIES)}."
            )
        return list(dict.fromkeys(values))

    @field_validator("subcategories")
    @classmethod
    def validate_subcategories(cls, values: list[str]) -> list[str]:
        invalid = [val for val in values if val not in ALLOWED_SUBCATEGORIES]
        if invalid:
            raise ValueError(f"Invalid internship subcategories: {invalid}.")
        return list(dict.fromkeys(values))

    @model_validator(mode="after")
    def validate_subcategory_belongs_to_selected_categories(self):
        if self.categories:
            selected_cat_set = set(self.categories)
            mismatched = [
                sub
                for sub in self.subcategories
                if SUBCATEGORY_TO_CATEGORY.get(sub) not in selected_cat_set
            ]
            if mismatched:
                raise ValueError(
                    f"Subcategories {mismatched} do not belong to selected categories {self.categories}."
                )
        return self


class InternshipSearchResponse(BaseModel):
    """Matching real internships and detailed outcome reporting."""

    internships: list[InternshipResponse]
    total_matches: int
    newly_added: int
    skipped_duplicates: int
    selected_categories: list[str]
    selected_subcategories: list[str]
    selected_cities: list[str]
    outcome_status: SearchOutcomeStatus
    outcome_message: str
    source_statuses: list[SourceExecutionStatus] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
