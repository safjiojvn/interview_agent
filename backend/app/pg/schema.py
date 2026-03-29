"""Postgres 表结构初始化（会话、报告、用户、画像、面试记录）。"""

from __future__ import annotations

from typing import Any


def ensure_pg_schema(cur: Any) -> None:
    """在 init_persistence 同一游标中执行全部 DDL / 轻量迁移。"""
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interview_sessions (
            session_id TEXT PRIMARY KEY,
            payload JSONB NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interview_reports (
            session_id TEXT NOT NULL,
            qa_fingerprint TEXT NOT NULL,
            payload JSONB NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            PRIMARY KEY (session_id, qa_fingerprint)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            phone TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            display_name TEXT NOT NULL DEFAULT '',
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """
    )
    cur.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'users' AND column_name = 'email'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'users' AND column_name = 'phone'
            ) THEN
                ALTER TABLE users RENAME COLUMN email TO phone;
            END IF;
        END $$;
        """
    )
    cur.execute("DROP INDEX IF EXISTS idx_users_email_lower")
    cur.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS idx_users_phone ON users (phone)
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS user_profiles (
            user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            avatar_url TEXT,
            bio TEXT,
            weakness_summary JSONB NOT NULL DEFAULT '{}'::jsonb,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS user_jobs (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title TEXT NOT NULL DEFAULT '',
            jd_text TEXT,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """
    )
    cur.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_user_jobs_user_created
        ON user_jobs (user_id, created_at DESC)
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interview_records (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            session_id TEXT NOT NULL UNIQUE,
            interview_mode TEXT NOT NULL CHECK (interview_mode IN ('full', 'practice')),
            jd_excerpt TEXT,
            status TEXT NOT NULL DEFAULT 'in_progress'
                CHECK (status IN ('in_progress', 'completed')),
            weak_points_json JSONB,
            summary_json JSONB,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            completed_at TIMESTAMPTZ,
            job_id UUID REFERENCES user_jobs(id) ON DELETE SET NULL,
            duration_seconds INTEGER,
            overall_score DOUBLE PRECISION
        )
        """
    )
    cur.execute(
        """
        ALTER TABLE interview_records
        ADD COLUMN IF NOT EXISTS job_id UUID REFERENCES user_jobs(id) ON DELETE SET NULL
        """
    )
    cur.execute(
        """
        ALTER TABLE interview_records
        ADD COLUMN IF NOT EXISTS duration_seconds INTEGER
        """
    )
    cur.execute(
        """
        ALTER TABLE interview_records
        ADD COLUMN IF NOT EXISTS overall_score DOUBLE PRECISION
        """
    )
    cur.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_interview_records_user_created
        ON interview_records (user_id, created_at DESC)
        """
    )
