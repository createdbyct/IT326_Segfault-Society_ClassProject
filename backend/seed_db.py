"""
Fill a database with dummy data for trying the app: universities, professors, accounts,
classes, reviews, likes / dislikes and favorites. It only adds; nothing is deleted.
Anything that's already there (same username, university, professor or class) is reused,
so running it twice doesn't make duplicates.

    uv run python seed_db.py            asks which database (main, test or both), then confirms
    uv run python seed_db.py --test     use the test database (TEST_DATABASE_URL)
    uv run python seed_db.py --both     use main and test
    uv run python seed_db.py --yes      skip the confirmation (main only unless --test/--both)

Every sample account's password is Password1!

Accounts, classes, reviews, likes and favorites go through the Controller, the same way the
API does, so the rules are checked and class ratings come out right. Universities and
professors have no Controller method yet, so those use UniversityOps / ProfessorOps.
"""
import os
import random
import subprocess
import sys
import time

from dotenv import dotenv_values

PASSWORD = "Password1!"

UNIVERSITIES = {
    "Illinois State University": ["Jane Smith", "Marcus Lee", "Priya Patel", "Daniel Ortiz"],
    "Illinois Wesleyan University": ["Rachel Kim", "Tom Becker", "Aisha Johnson"],
    "Heartland Community College": ["Greg Novak", "Linda Chen", "Sam Rivera"],
}

# code, name, university, how students tend to rate it (the reviews scatter around this).
# Some codes and names repeat at other universities (ENG101, BIO101, "Calculus I",
# "Introduction to Psychology", ...) so searching and then filtering by university has something to narrow down.
CLASSES = [
    ("IT326", "Software Engineering", "Illinois State University", 4.3),
    ("IT279", "Algorithms and Data Structures", "Illinois State University", 2.4),
    ("IT261", "Systems Development I", "Illinois State University", 3.6),
    ("IT168", "Structured Problem Solving Using the Computer", "Illinois State University", 4.6),
    ("IT179", "Introduction to Data Structures", "Illinois State University", 3.1),
    ("MAT145", "Calculus I", "Illinois State University", 2.2),
    ("PSY110", "Introduction to Psychology", "Illinois State University", 4.1),
    ("ENG101", "Composition as Critical Inquiry", "Illinois State University", 3.4),
    ("COM110", "Communication as Critical Inquiry", "Illinois State University", 3.9),
    ("CHE140", "General Chemistry I", "Illinois State University", 2.0),
    ("ECO105", "Principles of Economics", "Illinois State University", 3.2),
    ("CS326", "Software Engineering", "Illinois Wesleyan University", 3.8),
    ("CS125", "Introduction to Programming", "Illinois Wesleyan University", 4.4),
    ("MATH176", "Calculus I", "Illinois Wesleyan University", 2.9),
    ("BIO101", "General Biology", "Illinois Wesleyan University", 2.8),
    ("ECON100", "Principles of Economics", "Illinois Wesleyan University", 3.3),
    ("ENG101", "Composition I", "Illinois Wesleyan University", 3.7),
    ("PSYC100", "Introduction to Psychology", "Illinois Wesleyan University", 4.0),
    ("MATH160", "Calculus I", "Heartland Community College", 2.6),
    ("CHEM141", "General Chemistry I", "Heartland Community College", 1.9),
    ("HIST101", "U.S. History to 1877", "Heartland Community College", 4.8),
    ("BIO101", "General Biology", "Heartland Community College", 3.5),
    ("ENG101", "Composition I", "Heartland Community College", 4.2),
    ("PSYC101", "Introduction to Psychology", "Heartland Community College", 4.5),
]

ACCOUNTS = ["alex_r", "bri_t", "chris_k", "dana_m", "eli_s", "fay_w"]

COMMENTS = {
    "high": [
        "One of the best classes I've taken. Clear lectures and fair exams.",
        "Start the projects early and you'll be fine. Learned a ton.",
        "The professor really cares. Office hours were worth going to.",
        "Interesting material and the workload was reasonable.",
        "Would take it again. The group project was actually fun.",
    ],
    "mid": [
        "Decent class. Some weeks were slow, others were packed.",
        "Fine overall. Read the slides before the exams.",
        "Homework was more than expected, but it helped on tests.",
        "Not exciting, but you get out what you put in.",
        "Okay class. Attendance mattered more than I thought.",
    ],
    "low": [
        "Tough grading and the exams didn't match the homework.",
        "Way more work than the credit hours suggest. Plan ahead.",
        "Lectures were hard to follow. The textbook saved me.",
        "Hard class. Find a study group in the first week.",
        "I struggled with this one. Tutoring helped a lot.",
    ],
}
GRADES = ["A", "B", "C", "D", "F", "Pass", "Withdrew"]
SEMESTERS = ["Fall", "Spring", "Summer"]
YEARS = ["2022", "2023", "2024", "2025", "2026"]


# ---------- step 1: pick the database(s), then run step 2 once for each ----------

def host(url):
    try:
        return url.split("@", 1)[1].split("/", 1)[0].split("?", 1)[0]
    except IndexError:
        return url.split("://", 1)[0] + " database"


def choose_targets(args):
    env = {**dotenv_values(".env"), **os.environ}
    main_url = (env.get("DATABASE_URL") or "").strip()
    test_url = (env.get("TEST_DATABASE_URL") or "").strip()
    if not main_url:
        sys.exit("No DATABASE_URL in backend/.env. Run ./rmc-start.sh setup first.")
    if ("--test" in args or "--both" in args) and not test_url:
        sys.exit("No test database saved. Add TEST_DATABASE_URL with ./rmc-start.sh db-links first.")

    if "--both" in args:
        which = "both"
    elif "--test" in args:
        which = "test"
    elif "--yes" in args or not test_url:
        which = "main"
    else:
        print("Which database should get the dummy data?")
        print(f"  1) Main   ({host(main_url)})")
        print(f"  2) Test   ({host(test_url)})")
        print("  3) Both")
        while True:
            answer = input("Choose: ").strip()
            if answer in ("1", "2", "3"):
                which = {"1": "main", "2": "test", "3": "both"}[answer]
                print()
                break
            print("  Type 1, 2 or 3.")

    targets = []
    if which in ("main", "both"):
        targets.append(("main", main_url))
    if which in ("test", "both"):
        targets.append(("test", test_url))

    if "--yes" not in args:
        print("This adds dummy data (nothing is deleted) to:")
        for name, url in targets:
            print(f"  {name:<5} {host(url)}")
        if input("Continue? [y/N]: ").strip().lower() not in ("y", "yes"):
            sys.exit("Cancelled. Nothing was changed.")
        print()
    return targets


def main():
    try:
        targets = choose_targets(sys.argv[1:])
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nCancelled. Nothing was changed.")

    # The database connection is set up when the app's code is imported, so each database
    # gets its own run of this file with DATABASE_URL pointing at it.
    failed = False
    for name, url in targets:
        print(f"[{name}] Adding dummy data to {host(url)} ...")
        result = subprocess.run([sys.executable, __file__, "--seed-now"], env={**os.environ, "DATABASE_URL": url})
        failed = failed or result.returncode != 0
    sys.exit(1 if failed else 0)


# ---------- step 2: add the data to the database in DATABASE_URL ----------

def make_plan():
    """Decides every review, vote and favorite up front (the same every run), so the
    progress bar knows how much work there is before it starts."""
    rng = random.Random(326)
    reviews = []   # one dict per review; "account" / "professor" are list positions
    for class_index, (_, _, uni_name, tendency) in enumerate(CLASSES):
        # 3 to 6 reviews per class, each from a different account
        for account_index in rng.sample(range(len(ACCOUNTS)), rng.randint(3, 6)):
            rating = max(1, min(5, round(rng.gauss(tendency, 0.8))))
            reviews.append({
                "class": class_index, "account": account_index, "rating": float(rating),
                "comment": rng.choice(COMMENTS["high" if rating >= 4 else "mid" if rating == 3 else "low"]),
                "grade": rng.choice(GRADES[:5] if rating >= 3 else GRADES),
                "semester": rng.choice(SEMESTERS), "year": rng.choice(YEARS),
                "textbook": rng.random() < 0.6, "attendance": rng.random() < 0.5,
                "professor": rng.randrange(len(UNIVERSITIES[uni_name])),
            })
    # Likes and dislikes from the other accounts
    for review in reviews:
        review["votes"] = []
        for account_index in range(len(ACCOUNTS)):
            if account_index == review["account"]:
                continue
            roll = rng.random()
            if roll < 0.35:
                review["votes"].append((account_index, "like"))
            elif roll < 0.45:
                review["votes"].append((account_index, "dislike"))
    # Favorites: 2 or 3 classes per account
    fav_rng = random.Random(2026)
    favorites = [fav_rng.sample(range(len(CLASSES)), fav_rng.randint(2, 3)) for _ in ACCOUNTS]
    return reviews, favorites


class Progress:
    """A one-line progress bar with the current step and a time estimate.
    When the output isn't a terminal (piped to a file), it prints one line per step instead."""

    def __init__(self, total):
        self.total, self.done = max(total, 1), 0
        self.start = time.monotonic()
        self.tty = sys.stdout.isatty()
        self.step, self.step_done, self.step_total = "", 0, 0
        self.last_draw = 0.0

    def begin(self, step, count):
        self.step, self.step_done, self.step_total = step, 0, count
        if not self.tty:
            print(f"   {step} ({count})..." if count else f"   {step}...", flush=True)
        self.draw(force=True)

    def tick(self, n=1):
        self.done += n
        self.step_done += n
        self.draw()

    @staticmethod
    def clock(seconds):
        seconds = int(seconds)
        return f"{seconds // 60}:{seconds % 60:02d}"

    def draw(self, force=False):
        if not self.tty:
            return
        now = time.monotonic()
        if not force and now - self.last_draw < 0.1 and self.done < self.total:
            return
        self.last_draw = now
        fraction = min(self.done / self.total, 1.0)
        width = 24
        filled = round(fraction * width)
        elapsed = now - self.start
        timing = f"{self.clock(elapsed)} so far"
        if self.done and elapsed > 2 and fraction < 1:
            timing += f", about {self.clock(elapsed / self.done * (self.total - self.done))} left"
        bar = "█" * filled + "░" * (width - filled)
        counts = f" {self.step_done}/{self.step_total}" if self.step_total else ""
        line = f"   [{bar}] {fraction * 100:3.0f}%  {self.step}{counts}  ·  {timing}"
        sys.stdout.write("\r" + line + "\033[K")
        sys.stdout.flush()

    def finish(self):
        if self.tty:
            sys.stdout.write("\r\033[K")
        return self.clock(time.monotonic() - self.start)


def seed():
    from sqlmodel import SQLModel

    from src.controller import Controller
    from src.database import engine
    from src.models.account import Account  # noqa: F401  (every model is imported so all tables exist)
    from src.models.course import Course  # noqa: F401
    from src.models.professor import Professor
    from src.models.review import Review  # noqa: F401
    from src.models.review_details import ReviewDetails  # noqa: F401
    from src.models.university import University
    from src.models.user import User  # noqa: F401
    from src.operations.professor_ops import ProfessorOps
    from src.operations.university_ops import UniversityOps

    planned_reviews, planned_favorites = make_plan()
    professor_count = sum(len(names) for names in UNIVERSITIES.values())
    progress = Progress(
        len(UNIVERSITIES) + professor_count + len(ACCOUNTS) + len(CLASSES) + len(planned_reviews)
        + sum(len(r["votes"]) for r in planned_reviews) + sum(len(f) for f in planned_favorites)
    )
    progress.begin("connecting", 0)
    SQLModel.metadata.create_all(engine)   # creates any missing tables; never deletes anything
    controller = Controller()
    university_ops, professor_ops = UniversityOps(), ProfessorOps()
    added = {"universities": 0, "professors": 0, "accounts": 0, "classes": 0, "reviews": 0, "likes": 0, "dislikes": 0, "favorites": 0}

    # Universities and their professors
    progress.begin("universities and professors", len(UNIVERSITIES) + professor_count)
    professors_at = {}
    for uni_name, names in UNIVERSITIES.items():
        university = university_ops.getUniversityByName(uni_name)
        if university is None:
            university_ops.createUniversity(University(name=uni_name))
            university = university_ops.getUniversityByName(uni_name)
            added["universities"] += 1
        progress.tick()
        professors_at[uni_name] = []
        for name in names:
            found = professor_ops.getProfessors(name, university)
            if found:
                professor = found[0]
            else:
                professor = Professor(name, university_id=university.id)
                professor_ops.createProfessor(professor)
                added["professors"] += 1
            professors_at[uni_name].append(professor)
            progress.tick()

    # Accounts
    progress.begin("accounts", len(ACCOUNTS))
    accounts = []
    for username in ACCOUNTS:
        if controller.create_new_account(username, PASSWORD, f"{username}@example.edu"):
            added["accounts"] += 1
        account = controller.get_account(username)
        if account is None:
            sys.exit(f"\nCouldn't create or find the account {username}.")
        accounts.append(account)
        progress.tick()

    # Classes
    progress.begin("classes", len(CLASSES))
    course_ids = []
    for index, (code, name, uni_name, _) in enumerate(CLASSES):
        existing = [c for c in controller.get_courses(code, uni_name) if c.code == code]
        adder = accounts[index % len(accounts)]   # the sample accounts take turns adding classes
        course_ids.append(existing[0].id if existing else controller.create_course(code, name, uni_name, adder.id))
        if not existing:
            added["classes"] += 1
        progress.tick()

    # Reviews (one per account per class; a review that's already there is skipped)
    progress.begin("reviews", len(planned_reviews))
    authors_by_class = {}
    new_reviews = []   # (review id, plan) for the reviews added this run
    for plan in planned_reviews:
        course_id, account = course_ids[plan["class"]], accounts[plan["account"]]
        if course_id not in authors_by_class:
            authors_by_class[course_id] = {r.get_review_details().created_by_account_id for r in controller.get_reviews(course_id)}
        if account.id not in authors_by_class[course_id]:
            professor = professors_at[CLASSES[plan["class"]][2]][plan["professor"]]
            review_id = controller.create_reviews(course_id, account.id, plan["grade"], plan["semester"], plan["year"],
                                                  plan["textbook"], plan["attendance"], professor.id, plan["rating"], plan["comment"])
            authors_by_class[course_id].add(account.id)
            new_reviews.append((review_id, plan))
            added["reviews"] += 1
        progress.tick()

    # Likes and dislikes, on the reviews added this run
    progress.begin("likes and dislikes", sum(len(r["votes"]) for r in planned_reviews))
    new_plans = {id(plan) for _, plan in new_reviews}
    progress.tick(sum(len(r["votes"]) for r in planned_reviews if id(r) not in new_plans))   # skipped reviews
    for review_id, plan in new_reviews:
        for account_index, kind in plan["votes"]:
            if kind == "like":
                controller.like_review(accounts[account_index].id, review_id)
                added["likes"] += 1
            else:
                controller.dislike_review(accounts[account_index].id, review_id)
                added["dislikes"] += 1
            progress.tick()

    # Favorites
    progress.begin("favorites", sum(len(f) for f in planned_favorites))
    for account, class_indexes in zip(accounts, planned_favorites):
        saved = {c.id for c in controller.get_favorite_courses(account.id)}
        for class_index in class_indexes:
            if course_ids[class_index] not in saved:
                controller.add_course_to_favorite_list(account.id, course_ids[class_index])
                added["favorites"] += 1
            progress.tick()

    took = progress.finish()
    print("   Added: " + ", ".join(f"{n} {k}" for k, n in added.items()) + f"  (took {took})")
    print(f"   Sign in as any of {', '.join(ACCOUNTS)} with the password {PASSWORD}")


if __name__ == "__main__":
    if "--seed-now" in sys.argv:
        seed()
    else:
        main()
