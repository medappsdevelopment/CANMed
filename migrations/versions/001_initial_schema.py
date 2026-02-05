"""Initial schema: schools, requirements, field_sources, review_flags.

Revision ID: 001
Revises: None
Create Date: 2026-02-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "schools",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(256), nullable=False, unique=True),
        sa.Column("province", sa.String(64), nullable=False),
        sa.Column("website_url", sa.Text(), nullable=False),
        sa.Column("admissions_url", sa.Text(), nullable=False),
        sa.Column("domain", sa.String(256), nullable=False),
    )

    op.create_table(
        "requirements",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("school_id", sa.Integer(), sa.ForeignKey("schools.id"), nullable=False),
        sa.Column("cycle_year_label", sa.String(32), nullable=False),
        sa.Column("gpa_min_text", sa.Text(), server_default="Not published"),
        sa.Column("gpa_calc_text", sa.Text(), server_default="Not published"),
        sa.Column("mcat_required", sa.String(16), server_default="Unknown"),
        sa.Column("mcat_min_text", sa.Text(), server_default="Not published"),
        sa.Column("prereqs_required", sa.String(16), server_default="Unknown"),
        sa.Column("prereqs_text", sa.Text(), server_default="Not published"),
        sa.Column("casper_required", sa.String(16), server_default="Unknown"),
        sa.Column("casper_notes", sa.Text(), server_default="Not published"),
        sa.Column("references_text", sa.Text(), server_default="Not published"),
        sa.Column("essays_text", sa.Text(), server_default="Not published"),
        sa.Column("other_text", sa.Text(), server_default="Not published"),
        sa.Column("last_verified_date", sa.DateTime(), nullable=True),
        sa.Column("overall_source_url", sa.Text(), nullable=False),
        sa.Column("validation_status", sa.String(32), server_default="OK"),
        sa.Column("needs_review", sa.Boolean(), server_default=sa.text("0")),
        sa.Column("review_notes", sa.Text(), nullable=True),
    )

    op.create_table(
        "requirement_field_sources",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("requirements_id", sa.Integer(), sa.ForeignKey("requirements.id"), nullable=False),
        sa.Column("field_key", sa.String(64), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("page_title", sa.Text(), server_default=""),
        sa.Column("excerpt_text", sa.Text(), server_default=""),
        sa.Column("retrieved_at", sa.DateTime(), nullable=True),
        sa.Column("hash", sa.String(64), server_default=""),
    )

    op.create_table(
        "review_flags",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("school_id", sa.Integer(), sa.ForeignKey("schools.id"), nullable=False),
        sa.Column("cycle_year_label", sa.String(32), nullable=False),
        sa.Column("flag_type", sa.String(64), nullable=False),
        sa.Column("details_json", sa.Text(), server_default="{}"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("status", sa.String(32), server_default="open"),
    )


def downgrade() -> None:
    op.drop_table("review_flags")
    op.drop_table("requirement_field_sources")
    op.drop_table("requirements")
    op.drop_table("schools")
