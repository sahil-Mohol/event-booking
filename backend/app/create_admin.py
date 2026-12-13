"""Create an admin user: python -m app.create_admin <email> <password>"""

import argparse
import sys

from app.db import SessionLocal, init_db
from app.services.users import DuplicateEmailError, create_admin


def main(argv: list[str] | None = None, session_factory=SessionLocal) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.create_admin")
    parser.add_argument("email")
    parser.add_argument("password")
    args = parser.parse_args(argv)

    with session_factory() as session:
        try:
            admin = create_admin(session, email=args.email, password=args.password)
        except DuplicateEmailError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1
        print(f"Created admin {admin.email} (id {admin.id}).")
    return 0


if __name__ == "__main__":
    init_db()
    raise SystemExit(main())
