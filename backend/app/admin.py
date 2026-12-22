import sys

from app.database import SessionLocal
from app.models import User


def promote_to_admin(email: str):
    db = SessionLocal()

    try:
        user = (
            db.query(User)
            .filter(User.email == email.strip().lower())
            .first()
        )

        if user is None:
            print("User not found.")
            return

        if user.role == "admin":
            print("User is already an administrator.")
            return

        user.role = "admin"
        db.commit()

        print(f"{user.email} is now an administrator.")

    finally:
        db.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python -m app.admin email@example.com")
        sys.exit(1)

    promote_to_admin(sys.argv[1])