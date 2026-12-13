"""Create an admin user: python -m app.create_admin <email> <password>"""

from app.db import SessionLocal


def main(argv: list[str] | None = None, session_factory=SessionLocal) -> int:
    raise NotImplementedError


if __name__ == "__main__":
    raise SystemExit(main())
