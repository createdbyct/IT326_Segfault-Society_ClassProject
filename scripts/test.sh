#!/bin/bash
# Runs the backend tests on a throwaway database. Never touches the DATABASE_URL you develop on.
#
#   ./rmc-start.sh test                      every test file on a temporary SQLite database (fast, no setup)
#   ./rmc-start.sh test-neon               the same, on your Neon TEST branch (TEST_DATABASE_URL in backend/.env)
#   ./rmc-start.sh test review_ops           one file (any part of its name works)
#   ./rmc-start.sh test-neon review_ops    one file on Neon
#   ./rmc-start.sh test review_ops -k like   extra words go to pytest (-k picks tests by name, -x stops at the first failure)
#
# The database is wiped before each file because some tests leave data behind that breaks other files.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend" || exit 1

if ! command -v uv >/dev/null 2>&1; then
  echo "❌ uv not found. Run ./rmc-start.sh setup first."
  exit 1
fi

# Reads KEY from the environment, or from backend/.env.
read_setting() {
  local value="${!1}"
  if [ -z "$value" ] && [ -f .env ]; then
    value="$(grep -E "^[[:space:]]*$1[[:space:]]*=" .env | tail -1 | cut -d= -f2- | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'$/\1/")"
  fi
  echo "$value"
}

# "postgresql://user:pw@ep-abc-pooler.us-east-2.aws.neon.tech/db?x" → "ep-abc.us-east-2.aws.neon.tech"
host_of() {
  local h="${1#*@}"; h="${h%%/*}"; h="${h%%\?*}"; h="${h%%:*}"
  echo "${h/-pooler/}"
}

MODE=sqlite
if [ "$1" = "--neon" ]; then MODE=neon; shift; fi

export SQL_ECHO=false
export IT326_TEST_DATABASE=1   # lets the tests that wipe tables run
export TEMP="${TEMP:-/tmp}"    # test_use_cases_21_28.py looks for this

# Why a test URL can't be used, or nothing if it's fine.
test_url_problem() {
  if [[ "$1" != postgres* ]]; then
    echo "That should be a Neon connection string starting with postgresql://"
  elif [ -n "$DEV_URL" ] && [ "$(host_of "$1")" = "$(host_of "$DEV_URL")" ]; then
    echo "That's the same Neon branch as your DATABASE_URL. The tests wipe the database, so use a separate branch."
  fi
}

# Saves TEST_DATABASE_URL in backend/.env, keeping every other line as it was.
save_test_url() {
  local tmp=".env.tmp.$$"
  { [ -f .env ] && grep -v -E "^[[:space:]]*TEST_DATABASE_URL[[:space:]]*=" .env; echo "TEST_DATABASE_URL=$1"; } > "$tmp" && mv "$tmp" .env
}

# Asks for the test branch's URL until it's valid. Enter on its own cancels.
ask_for_test_url() {
  echo "   In the Neon console: Branches → New branch (call it \"test\"), then Connect → copy that branch's"
  echo "   connection string. It gets wiped on every test run, so don't use your normal branch."
  while true; do
    read -r -p "   Paste the test branch's connection string (or press Enter to cancel): " TEST_URL
    TEST_URL="$(echo "$TEST_URL" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'$/\1/")"
    if [ -z "$TEST_URL" ]; then
      echo "Cancelled. Nothing was changed."
      exit 1
    fi
    local problem; problem="$(test_url_problem "$TEST_URL")"
    if [ -z "$problem" ]; then
      save_test_url "$TEST_URL"
      echo "   ✅ Saved to backend/.env as TEST_DATABASE_URL"
      return
    fi
    echo "   ❌ $problem"
  done
}

if [ "$MODE" = neon ]; then
  TEST_URL="$(read_setting TEST_DATABASE_URL)"
  DEV_URL="$(read_setting DATABASE_URL)"
  PROBLEM=""
  if [ -z "$TEST_URL" ]; then
    PROBLEM="No Neon test branch is set up yet (TEST_DATABASE_URL in backend/.env)."
  elif [ -n "$(test_url_problem "$TEST_URL")" ]; then
    PROBLEM="TEST_DATABASE_URL in backend/.env can't be used: $(test_url_problem "$TEST_URL")"
  fi
  if [ -n "$PROBLEM" ]; then
    echo "⚠️  $PROBLEM"
    if [ -t 0 ]; then
      ask_for_test_url
    else
      echo "   Add TEST_DATABASE_URL=postgresql://...your test branch... to backend/.env, then run this again."
      exit 1
    fi
  fi
  export DATABASE_URL="$TEST_URL"
  echo "🧪 Testing on Neon branch: $(host_of "$TEST_URL")  (it gets wiped)"
  fresh_db() {
    uv run --quiet python reset_db.py --yes >/dev/null 2>&1 || {
      echo "❌ Couldn't reset the test branch. Check TEST_DATABASE_URL, or run this to see the error:"
      echo "   cd backend && DATABASE_URL=\"\$TEST_DATABASE_URL\" uv run python reset_db.py --yes"
      exit 1
    }
  }
  cleanup() { :; }   # leave the test branch as the last test left it, handy for poking around
else
  DB_FILE="$TEMP/it326-test.db"
  export DATABASE_URL="sqlite:///$DB_FILE"
  fresh_db() {
    rm -f "$DB_FILE"
    uv run --quiet python init_db.py >/dev/null 2>&1 || { echo "❌ Couldn't create the test tables. Run: cd backend && uv run python init_db.py"; exit 1; }
  }
  cleanup() { rm -f "$DB_FILE"; }
fi

PYTEST=(uv run --quiet --with pytest --with httpx2 python -m pytest -p no:cacheprovider)

# Test files in order: the ops tests first, then use cases by number (1-5, 6-10, 11-15, ...).
# (Plain alphabetical order would put 6-10 after 21-28.)
sorted_test_files() {
  for f in src/testing/test_*.py; do
    n=$(echo "$f" | sed -n 's/.*test_use_cases_\([0-9]*\).*/\1/p')
    printf '%04d %s\n' "${n:-0}" "$f"
  done | sort | cut -d' ' -f2-
}
ALL_FILES=()
while IFS= read -r f; do ALL_FILES+=("$f"); done < <(sorted_test_files)

# Pick the files: all of them, or the ones whose name contains the first argument.
FILES=()
if [ -n "$1" ] && [[ "$1" != -* ]]; then
  for f in "${ALL_FILES[@]}"; do
    [[ "$f" == *"$1"* ]] && FILES+=("$f")
  done
  shift
  if [ ${#FILES[@]} -eq 0 ]; then
    echo "❌ No test file matches that name. The files are:"
    printf '%s\n' "${ALL_FILES[@]}" | sed 's|src/testing/||; s|^|   |'
    exit 1
  fi
else
  FILES=("${ALL_FILES[@]}")
fi

# One file: show every test.
if [ ${#FILES[@]} -eq 1 ]; then
  fresh_db
  "${PYTEST[@]}" -v "$@" "${FILES[0]}"
  STATUS=$?
  cleanup
  exit $STATUS
fi

# Several files: run each, then print a summary.
FAILED=0
SUMMARY=()
for f in "${FILES[@]}"; do
  name="${f#src/testing/}"
  echo "▶ $name"
  fresh_db
  OUTPUT="$("${PYTEST[@]}" -q "$@" "$f" 2>&1)"
  if [ $? -eq 0 ]; then
    SUMMARY+=("✅ $name  $(echo "$OUTPUT" | tail -1)")
  else
    FAILED=1
    echo "$OUTPUT" | grep -E "^(FAILED|ERROR)" | sed 's/^/   /'
    SUMMARY+=("❌ $name  $(echo "$OUTPUT" | tail -1)")
  fi
done
cleanup

echo
echo "──── Summary ($MODE) ────"
printf '%s\n' "${SUMMARY[@]}"
if [ $FAILED -eq 1 ]; then
  echo
  [ "$MODE" = neon ] && echo "For details on a failing file: ./rmc-start.sh test-neon <part of its name>" || echo "For details on a failing file: ./rmc-start.sh test <part of its name>"
fi
exit $FAILED
