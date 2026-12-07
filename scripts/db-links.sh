#!/bin/bash
# Change the database connection strings in backend/.env.
#   ./rmc-start.sh db-links
# Shows what's set now, then asks for each one. Press Enter to keep the current value.
#   DATABASE_URL         your main Neon branch (what ./rmc-start.sh dev uses)
#   DATABASE_URL_POOLED  optional pooled version of the main branch
#   TEST_DATABASE_URL    a separate Neon branch that ./rmc-start.sh test-neon wipes and tests on
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend" || exit 1
[ -f .env ] || cp .env.example .env

# Reads KEY from backend/.env (empty if missing or still the example placeholder)
get_env() {
  local v
  v="$(grep -E "^$1=" .env | tail -1 | cut -d= -f2- | sed -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'$/\1/")"
  [[ "$v" == *USER:PASSWORD* ]] && v=""
  echo "$v"
}

# Sets one KEY=value line in backend/.env, keeping every other line as it was
set_env() {
  KEY="$1" VAL="$2" awk 'BEGIN { k = ENVIRON["KEY"]; v = ENVIRON["VAL"] }
    index($0, k "=") == 1 { if (!done) print k "=" v; done = 1; next }
    { print }
    END { if (!done) print k "=" v }' .env > .env.tmp && mv .env.tmp .env
}

# "postgresql://user:pw@ep-abc-pooler.us-east-2.aws.neon.tech/db?x" -> "ep-abc.us-east-2.aws.neon.tech"
host_of() {
  local h="${1#*@}"; h="${h%%/*}"; h="${h%%\?*}"; h="${h%%:*}"
  echo "${h/-pooler/}"
}

show() { [ -n "$1" ] && host_of "$1" || echo "(not set)"; }

# Asks for a new value. Enter keeps the old one; "-" clears it (only where allowed).
ask() {  # ask <label> <current> <allow_clear: yes/no>
  local label="$1" current="$2" allow_clear="$3" answer hint="Enter to keep"
  [ "$allow_clear" = yes ] && hint="Enter to keep, - to clear"
  while true; do
    read -r -p "   New $label ($hint): " answer
    answer="$(echo "$answer" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'$/\1/")"
    if [ -z "$answer" ]; then echo "$current"; return; fi
    if [ "$answer" = "-" ] && [ "$allow_clear" = yes ]; then echo ""; return; fi
    if [[ "$answer" == postgres* ]]; then echo "$answer"; return; fi
    echo "   ❌ That should start with postgresql://" >&2
  done
}

MAIN="$(get_env DATABASE_URL)"
POOLED="$(get_env DATABASE_URL_POOLED)"
TEST="$(get_env TEST_DATABASE_URL)"

echo "Current database links (backend/.env):"
echo "   Main   DATABASE_URL         $(show "$MAIN")"
echo "   Pooled DATABASE_URL_POOLED  $(show "$POOLED")"
echo "   Test   TEST_DATABASE_URL    $(show "$TEST")"
echo ""
echo "Paste a new connection string from Neon (Project → Connect), or press Enter to keep the current one."

NEW_MAIN="$(ask DATABASE_URL "$MAIN" no)"
NEW_POOLED="$(ask DATABASE_URL_POOLED "$POOLED" yes)"
while true; do
  NEW_TEST="$(ask TEST_DATABASE_URL "$TEST" yes)"
  if [ -n "$NEW_TEST" ] && [ -n "$NEW_MAIN" ] && [ "$(host_of "$NEW_TEST")" = "$(host_of "$NEW_MAIN")" ]; then
    echo "   ❌ That's the same Neon branch as DATABASE_URL. The tests wipe the test branch, so use a different one."
    continue
  fi
  break
done

if [ "$NEW_MAIN" = "$MAIN" ] && [ "$NEW_POOLED" = "$POOLED" ] && [ "$NEW_TEST" = "$TEST" ]; then
  echo ""
  echo "Nothing changed."
  exit 0
fi

set_env DATABASE_URL "$NEW_MAIN"
set_env DATABASE_URL_POOLED "$NEW_POOLED"
set_env TEST_DATABASE_URL "$NEW_TEST"

echo ""
echo "✅ Saved to backend/.env:"
echo "   Main   $(show "$NEW_MAIN")"
echo "   Pooled $(show "$NEW_POOLED")"
echo "   Test   $(show "$NEW_TEST")"

# A new main database needs its tables
if [ -n "$NEW_MAIN" ] && [ "$NEW_MAIN" != "$MAIN" ]; then
  echo ""
  read -r -p "Create the tables on the new main database now? Nothing is deleted. [Y/n] " yn
  if [[ ! "$yn" =~ ^[Nn] ]]; then
    unset DATABASE_URL   # make sure init_db.py reads the new value from .env
    uv run --quiet python init_db.py && echo "✅ Tables are ready."
  else
    echo "   Skipped. Run it later with: cd backend && uv run python init_db.py"
  fi
fi
