"""Interactive password rotation for an existing admin; no secret in CLI arguments."""

import argparse
import sys
from getpass import getpass

from core.security import pwd_context, validate_admin_password
from db.models import User
from db.runtime import SessionLocal, runtime


def reset_admin_password(db, username, password):
    validate_admin_password(password)
    user = db.query(User).filter_by(username=username).first()
    if user is None or user.role != "admin":
        raise ValueError("An existing admin account is required")
    user.hashed_password = pwd_context.hash(password)
    db.commit()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--username", required=True)
    args = parser.parse_args()
    try:
        if not sys.stdin.isatty():
            raise ValueError("Run this command in an interactive terminal (use exec -it)")
        password = getpass("New admin password: ")
        if password != getpass("Confirm new password: "):
            raise ValueError("Passwords do not match")
        validate_admin_password(password)
        with SessionLocal() as db:
            reset_admin_password(db, args.username, password)
    except (ValueError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")
    finally:
        runtime.close()
    print("Admin password updated. Previously issued JWTs are not revoked.")


if __name__ == "__main__":
    main()
