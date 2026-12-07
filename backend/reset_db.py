"""
Reset or fully wipe your Neon database(s). Deletes ALL data on the branch(es) you pick.

    uv run python reset_db.py                 asks: which database, reset or full wipe, then confirm
    uv run python reset_db.py --test          use the test database (TEST_DATABASE_URL)
    uv run python reset_db.py --both          use main and test
    uv run python reset_db.py --wipe          full wipe: drop everything, don't rebuild the tables
    uv run python reset_db.py --yes           skip the confirmation (main only unless --test/--both)

Without --test or --both, it uses main (DATABASE_URL). Flags you pass skip those questions.
"""
import os
import sys

from sqlalchemy import text
from sqlmodel import SQLModel, create_engine

from src.database import engine as main_engine  # also loads backend/.env
# Import every model here (same list as init_db.py) so its table gets rebuilt
from src.models.user import User
from src.models.account import Account
from src.models.university import University
from src.models.review import Review
from src.models.review_details import ReviewDetails
from src.models.professor import Professor
from src.models.course import Course

args = sys.argv[1:]


def make_engine(url):
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return create_engine(url)


def host(engine):
    return engine.url.host or "unknown host"


def choose(question, options):
    """Shows numbered options and returns the key of the one picked."""
    print(question)
    for number, (_, label) in enumerate(options, start=1):
        print(f"  {number}) {label}")
    while True:
        answer = input("Choose: ").strip()
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            print()
            return options[int(answer) - 1][0]
        print(f"  Type a number from 1 to {len(options)}.")


try:
    # ---------- which database ----------
    test_url = (os.getenv("TEST_DATABASE_URL") or "").strip()
    test_engine = make_engine(test_url) if test_url else None

    if ("--test" in args or "--both" in args) and test_engine is None:
        sys.exit("No test database saved. Add TEST_DATABASE_URL with ./rmc-start.sh db-links first.")

    if "--both" in args:
        which = "both"
    elif "--test" in args:
        which = "test"
    elif "--yes" in args or test_engine is None:
        which = "main"
    else:
        which = choose("Which database?", [
            ("main", f"Main   ({host(main_engine)})"),
            ("test", f"Test   ({host(test_engine)})"),
            ("both", "Both"),
        ])

    targets = []
    if which in ("main", "both"):
        targets.append(("main", main_engine))
    if which in ("test", "both"):
        targets.append(("test", test_engine))

    # ---------- reset or full wipe ----------
    if "--wipe" in args:
        mode = "wipe"
    elif "--yes" in args:
        mode = "reset"
    else:
        mode = choose("What should happen?", [
            ("reset", "Reset       wipe all data and rebuild empty tables"),
            ("wipe", "Full wipe   drop everything, leave the database empty"),
        ])

    # ---------- confirm ----------
    if "--yes" not in args:
        action = "FULLY WIPE" if mode == "wipe" else "RESET"
        label = {"main": "MAIN", "test": "TEST", "both": "BOTH main and test"}[which]
        print(f"This will {action} {label}:")
        for name, engine in targets:
            print(f"  {name:<5} {host(engine)}")
        if input("Type 'reset' to confirm: ").strip() != "reset":
            sys.exit("Cancelled. Nothing was changed.")
        print()
except (KeyboardInterrupt, EOFError):
    sys.exit("\nCancelled. Nothing was changed.")


# ---------- do it ----------
# drop_all() only drops tables the current models know about, so renamed or
# deleted tables (and anything with a foreign key to them) were left behind.
# Wiping the whole public schema removes everything, then we rebuild it.
for name, engine in targets:
    with engine.begin() as conn:
        before = conn.execute(text(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
        )).scalars().all()
        print(f"[{name}] Dropping:", ", ".join(before) or "(no tables)")
        conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))

    if mode == "wipe":
        print(f"[{name}] 🧹 Wiped. The database is empty.")
    else:
        SQLModel.metadata.create_all(engine)
        print(f"[{name}] ✅ Recreated:", ", ".join(SQLModel.metadata.tables))

if mode == "wipe" and any(name == "main" for name, _ in targets):
    print("To rebuild the main tables later: ./rmc-start.sh init-db (or reset-db)")
