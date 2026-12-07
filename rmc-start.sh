#!/bin/bash
# Rate My Classes: one script for everything (macOS / Linux).
#
#   ./rmc-start.sh                  show the menu (it keeps running until you choose q)
#   ./rmc-start.sh <command> ...    run one command directly; extra words are passed along
#
# Commands:
#   setup [--reset-db]      first-time setup, or after pulling new changes
#   dev                     start the backend (port 2626) and frontend (port 5173)
#   test [file] [options]   run the tests on a temporary database   e.g.  test review_ops -k like
#   test-neon [file]        run the tests on your Neon test branch (it gets wiped)
#   db-links                change the main / pooled / test database connection strings
#   init-db                 create any missing tables (nothing is deleted)
#   reset-db  [--test|--both] [--wipe]   reset or fully wipe main and/or test (asks to confirm)
#   seed-db   [--test|--both]            add dummy data to main and/or test (nothing is deleted)
#
# The scripts these run live in scripts/.
ROOT="$(cd "$(dirname "$0")" && pwd)"
SCRIPTS="$ROOT/scripts"

usage() {
  sed -n '/^# Commands:/,/^# The scripts/p' "$0" | sed -e '$d' -e 's/^# \{0,1\}//'
}

need_setup() {
  if ! command -v uv >/dev/null 2>&1 || [ ! -f "$ROOT/backend/.env" ]; then
    echo "❌ Run setup first: ./rmc-start.sh setup"
    return 1
  fi
}

run() {
  local cmd="$1"; shift
  case "$cmd" in
    1|setup)            bash "$SCRIPTS/setup.sh" "$@" ;;
    2|dev|start)        bash "$SCRIPTS/dev.sh" "$@" ;;
    3|test)             bash "$SCRIPTS/test.sh" "$@" ;;
    4|test-neon|neon)   bash "$SCRIPTS/test.sh" --neon "$@" ;;
    5|db-links|links)   bash "$SCRIPTS/db-links.sh" "$@" ;;
    6|init-db|tables)   need_setup && (cd "$ROOT/backend" && uv run python init_db.py) ;;
    7|reset-db|reset)   need_setup && (cd "$ROOT/backend" && uv run python reset_db.py "$@") ;;
    8|seed-db|seed)     need_setup && (cd "$ROOT/backend" && uv run python seed_db.py "$@") ;;
    -h|--help|help)     usage ;;
    *) echo "Unknown command: $cmd"; echo; usage; return 1 ;;
  esac
}

if [ $# -gt 0 ]; then
  run "$@"
  exit $?
fi

show_menu() {
  echo ""
  echo "Rate My Classes"
  echo "  1) Set up            first time, or after pulling new changes"
  echo "  2) Start the app     backend + frontend (Ctrl+C stops it and returns here)"
  echo "  3) Run tests         on a temporary database"
  echo "  4) Run tests (Neon)  on your Neon test branch"
  echo "  5) Database links    change main / test connection strings"
  echo "  6) Create tables     safe, nothing is deleted"
  echo "  7) Reset database    reset or full wipe, main and/or test (asks to confirm)"
  echo "  8) Add dummy data    sample classes, reviews and accounts (nothing is deleted)"
  echo "  q) Quit"
  echo ""
}

# Ctrl+C stops whatever command is running and comes back to the menu (it doesn't close the menu)
trap 'echo' INT

while true; do
  show_menu
  # You can add words after a choice, e.g. "3 review_ops" or "test review_ops -k like"
  read -r -p "Choose: " -a choice || { echo; exit 0; }   # end of input also quits
  case "${choice[0]}" in
    q|Q|quit|exit) exit 0 ;;
    "") continue ;;
    *) run "${choice[@]}" ;;
  esac
done
