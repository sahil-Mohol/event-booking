"""Seed demo data: python -m app.seed_demo

Creates the admin from DEMO_ADMIN_EMAIL / DEMO_ADMIN_PASSWORD (.env) and six
upcoming sample events. Safe to re-run: anything that already exists is skipped.
"""

from app.db import SessionLocal


def main(session_factory=SessionLocal, settings=None, now=None) -> int:
    raise NotImplementedError


if __name__ == "__main__":
    raise SystemExit(main())
