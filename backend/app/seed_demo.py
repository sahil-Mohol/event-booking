"""Seed demo data: python -m app.seed_demo

Creates the admin from DEMO_ADMIN_EMAIL / DEMO_ADMIN_PASSWORD (.env) and six
upcoming sample events. Safe to re-run: anything that already exists is skipped.
"""

import sys
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal

from app.config import get_settings
from app.db import SessionLocal, init_db
from app.services.events import DuplicateEventCodeError, create_event
from app.services.users import DuplicateEmailError, create_admin

# (code, name, venue, category, days from today, ticket price, seats)
DEMO_EVENTS = [
    ("DEMO-ROCK", "Rock Night Live", "Town Hall", "concert", 7, "499.00", 120),
    ("DEMO-JAZZ", "Jazz by the River", "Riverside Arena", "concert", 14, "350.00", 80),
    (
        "DEMO-TECH",
        "Future of Tech Summit",
        "City Convention Centre",
        "conference",
        21,
        "1200.00",
        300,
    ),
    ("DEMO-CUP", "City Cup Final", "Central Stadium", "sports", 30, "800.00", 500),
    ("DEMO-HAMLET", "Hamlet", "Royal Theatre", "theatre", 45, "650.00", 150),
    ("DEMO-COMEDY", "Stand-up Comedy Gala", "Royal Theatre", "theatre", 60, "400.00", 2),
]


def main(session_factory=SessionLocal, settings=None, now=None) -> int:
    settings = settings or get_settings()
    now = now or datetime.now(UTC)
    missing = [
        name for name in ("demo_admin_email", "demo_admin_password") if not getattr(settings, name)
    ]
    if missing:
        print(f"Error: set {', '.join(m.upper() for m in missing)} in .env.", file=sys.stderr)
        return 1

    created, skipped = [], []
    with session_factory() as session:
        try:
            create_admin(
                session, email=settings.demo_admin_email, password=settings.demo_admin_password
            )
            created.append(f"admin {settings.demo_admin_email}")
        except DuplicateEmailError:
            skipped.append(f"admin {settings.demo_admin_email}")

        for code, name, venue, category, days, price, seats in DEMO_EVENTS:
            starts_at = datetime.combine(now.date() + timedelta(days=days), time(19, 0), UTC)
            try:
                create_event(
                    session,
                    code=code,
                    name=name,
                    venue=venue,
                    category=category,
                    starts_at=starts_at,
                    ticket_price=Decimal(price),
                    seats_available=seats,
                )
                created.append(code)
            except DuplicateEventCodeError:
                skipped.append(code)

    print(f"Created: {', '.join(created) or 'nothing'}.")
    print(f"Skipped (already existed): {', '.join(skipped) or 'nothing'}.")
    return 0


if __name__ == "__main__":
    init_db()
    raise SystemExit(main())
