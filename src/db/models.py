"""SQLAlchemy ORM models matching the Base44 schema."""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class School(Base):
    __tablename__ = "schools"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False, unique=True)
    province: Mapped[str] = mapped_column(String(64), nullable=False)
    website_url: Mapped[str] = mapped_column(Text, nullable=False)
    admissions_url: Mapped[str] = mapped_column(Text, nullable=False)
    domain: Mapped[str] = mapped_column(String(256), nullable=False)

    requirements: Mapped[list["Requirements"]] = relationship(
        back_populates="school", cascade="all, delete-orphan"
    )
    review_flags: Mapped[list["ReviewFlag"]] = relationship(
        back_populates="school", cascade="all, delete-orphan"
    )


class Requirements(Base):
    __tablename__ = "requirements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"), nullable=False)
    cycle_year_label: Mapped[str] = mapped_column(String(32), nullable=False)

    # GPA
    gpa_min_text: Mapped[str] = mapped_column(Text, default="Not published")
    gpa_calc_text: Mapped[str] = mapped_column(Text, default="Not published")

    # MCAT
    mcat_required: Mapped[str] = mapped_column(String(16), default="Unknown")
    mcat_min_text: Mapped[str] = mapped_column(Text, default="Not published")

    # Prerequisites
    prereqs_required: Mapped[str] = mapped_column(String(16), default="Unknown")
    prereqs_text: Mapped[str] = mapped_column(Text, default="Not published")

    # CASPer
    casper_required: Mapped[str] = mapped_column(String(16), default="Unknown")
    casper_notes: Mapped[str] = mapped_column(Text, default="Not published")

    # Other
    references_text: Mapped[str] = mapped_column(Text, default="Not published")
    essays_text: Mapped[str] = mapped_column(Text, default="Not published")
    other_text: Mapped[str] = mapped_column(Text, default="Not published")

    # Metadata
    last_verified_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    overall_source_url: Mapped[str] = mapped_column(Text, nullable=False)
    validation_status: Mapped[str] = mapped_column(
        String(32), default="OK"
    )  # OK | Needs Review
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    school: Mapped["School"] = relationship(back_populates="requirements")
    field_sources: Mapped[list["RequirementFieldSource"]] = relationship(
        back_populates="requirement", cascade="all, delete-orphan"
    )


class RequirementFieldSource(Base):
    __tablename__ = "requirement_field_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    requirements_id: Mapped[int] = mapped_column(
        ForeignKey("requirements.id"), nullable=False
    )
    field_key: Mapped[str] = mapped_column(String(64), nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    page_title: Mapped[str] = mapped_column(Text, default="")
    excerpt_text: Mapped[str] = mapped_column(Text, default="")
    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    hash: Mapped[str] = mapped_column(String(64), default="")

    requirement: Mapped["Requirements"] = relationship(back_populates="field_sources")


class ReviewFlag(Base):
    __tablename__ = "review_flags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"), nullable=False)
    cycle_year_label: Mapped[str] = mapped_column(String(32), nullable=False)
    flag_type: Mapped[str] = mapped_column(
        String(64), nullable=False
    )  # conflict | cycle_mismatch | extraction_failure
    details_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    status: Mapped[str] = mapped_column(
        String(32), default="open"
    )  # open | resolved | dismissed

    school: Mapped["School"] = relationship(back_populates="review_flags")
