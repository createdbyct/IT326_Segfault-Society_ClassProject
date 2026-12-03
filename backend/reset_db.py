"""
Drop every table and recreate it from the current models.
Deletes ALL data on the Neon branch in backend/.env.

    uv run python reset_db.py          (asks for confirmation)
    uv run python reset_db.py --yes    (no prompt)
    uv run python reset_db.py --wipe   (drop everything, don't recreate)
"""
import sys

from sqlalchemy import text
from sqlmodel import SQLModel

from src.database import engine
# Import every model here (same list as init_db.py) so its table gets reset
from src.models.user import User
from src.models.account import Account
from src.models.university import University
from src.models.review import Review
from src.models.review_details import ReviewDetails
from src.models.professor import Professor
from src.models.course import Course



if "--yes" not in sys.argv:
    host = engine.url.host or "unknown host"
    print(f"Target database: {host}")
    action = "Drop ALL tables (no recreate)" if "--wipe" in sys.argv else "Drop and recreate all tables"
    if input(f"{action}? Type 'reset': ").strip() != "reset":
        sys.exit("Cancelled. Nothing was changed.")

engine.echo = False

# drop_all() only drops tables the current models know about, so renamed or
# deleted tables (and anything with a foreign key to them) were left behind.
# Wiping the whole public schema removes everything, then we rebuild it.
with engine.begin() as conn:
    before = conn.execute(text(
        "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
    )).scalars().all()
    print("Dropping:", ", ".join(before) or "(no tables)")
    conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
    conn.execute(text("CREATE SCHEMA public"))

if "--wipe" in sys.argv:
    print("🧹 Wiped. Database is empty. Run init_db.py (or reset_db.py) to rebuild the tables.")
    sys.exit(0)

SQLModel.metadata.create_all(engine)
print("✅ Recreated:", ", ".join(SQLModel.metadata.tables))
