"""Initial 9-table schema with pgvector extension.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector;")

    op.create_table(
        "entities",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("domain_type", sa.String(32), nullable=False),
        sa.Column("role_description", sa.Text(), nullable=False, server_default=""),
        sa.Column("priority_agendas", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("ecosystem_context", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("accent_color", sa.String(16), nullable=False, server_default="#8B1E24"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_table(
        "analysis_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "entity_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("entities.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column(
            "authority_check_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.Column("executed_queries", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("status", sa.String(32), nullable=False, server_default="draft"),
        sa.Column("progress_pct", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("current_step", sa.String(255), nullable=False, server_default=""),
        sa.Column("stats", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_analysis_runs_entity_id", "analysis_runs", ["entity_id"])

    op.create_table(
        "issue_clusters",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("classification", sa.String(32), nullable=False, server_default="isu"),
        sa.Column("priority_rank", sa.Integer(), nullable=True),
        sa.Column("priority_score", sa.Float(), nullable=True),
        sa.Column("score_breakdown", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column(
            "is_selected_stage2", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column(
            "is_international_highlight",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_issue_clusters_run_id", "issue_clusters", ["run_id"])

    op.create_table(
        "articles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "cluster_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("issue_clusters.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("canonical_url", sa.Text(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("media_name", sa.String(255), nullable=False, server_default="Unknown"),
        sa.Column("media_tier", sa.String(32), nullable=False, server_default="Unclassified"),
        sa.Column("scope", sa.String(32), nullable=False, server_default="Nasional"),
        sa.Column("content", sa.Text(), nullable=True),
        sa.Column("highlights", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("query_bucket", sa.String(64), nullable=False, server_default="discovery"),
        sa.Column("embedding", Vector(384), nullable=True),
        sa.Column("content_status", sa.String(32), nullable=False, server_default="clean"),
        sa.Column("duplicate_group_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("is_canonical", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("syndication_meta", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_articles_run_id", "articles", ["run_id"])
    op.create_index("ix_articles_cluster_id", "articles", ["cluster_id"])
    op.create_index("ix_articles_canonical_url", "articles", ["canonical_url"])

    op.create_table(
        "issue_analyses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "cluster_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("issue_clusters.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("framing_comparison", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("claims_and_evidence", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("stakeholder_pov", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("impact_assessment", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("wijaya_tactics", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("playbook", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("verifier_status", sa.String(32), nullable=False, server_default="pending"),
        sa.Column("warning_flags", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_issue_analyses_run_id", "issue_analyses", ["run_id"])

    op.create_table(
        "reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("executive_summary", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column(
            "international_highlights", postgresql.JSONB(), nullable=False, server_default="[]"
        ),
        sa.Column("action_matrix", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("pdf_executive_path", sa.Text(), nullable=True),
        sa.Column("pdf_full_path", sa.Text(), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_table(
        "media_registry",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("domain", sa.String(255), nullable=False, unique=True),
        sa.Column("media_name", sa.String(255), nullable=False),
        sa.Column("media_tier", sa.String(32), nullable=False),
        sa.Column("scope", sa.String(32), nullable=False),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_media_registry_domain", "media_registry", ["domain"], unique=True)

    op.create_table(
        "exa_url_cache",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("canonical_url", sa.Text(), nullable=False, unique=True),
        sa.Column("raw_payload", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column(
            "fetched_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "agent_traces",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("stage", sa.String(32), nullable=False),
        sa.Column("agent_name", sa.String(128), nullable=False),
        sa.Column("prompt_version", sa.String(64), nullable=False, server_default="v1"),
        sa.Column("tool_calls", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("token_usage", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("latency_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("verifier_status", sa.String(32), nullable=True),
        sa.Column("revision_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("warning_flags", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_agent_traces_run_id", "agent_traces", ["run_id"])


def downgrade() -> None:
    op.drop_index("ix_agent_traces_run_id", table_name="agent_traces")
    op.drop_table("agent_traces")
    op.drop_table("exa_url_cache")
    op.drop_index("ix_media_registry_domain", table_name="media_registry")
    op.drop_table("media_registry")
    op.drop_table("reports")
    op.drop_index("ix_issue_analyses_run_id", table_name="issue_analyses")
    op.drop_table("issue_analyses")
    op.drop_index("ix_articles_canonical_url", table_name="articles")
    op.drop_index("ix_articles_cluster_id", table_name="articles")
    op.drop_index("ix_articles_run_id", table_name="articles")
    op.drop_table("articles")
    op.drop_index("ix_issue_clusters_run_id", table_name="issue_clusters")
    op.drop_table("issue_clusters")
    op.drop_index("ix_analysis_runs_entity_id", table_name="analysis_runs")
    op.drop_table("analysis_runs")
    op.drop_table("entities")
