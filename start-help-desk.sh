# macOS version of start-help-desk.ps1

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
LOG_DIR="${TMPDIR:-/tmp}/help-desk-logs"
mkdir -p "$LOG_DIR"
BACKEND_PID=""
FRONTEND_PID=""

fail() { echo "Error: $*" >&2; exit 1; }

endpoint_up() { curl --silent --fail --output /dev/null --max-time 3 "$1"; }

wait_for() {
  local url=$1 name=$2 deadline=$((SECONDS + 60))
  until endpoint_up "$url"; do
    (( SECONDS < deadline )) || fail "$name did not become ready. Check the logs in $LOG_DIR"
    sleep 2
  done
  echo "$name is ready."
}

stop_started() {
  for pid in $BACKEND_PID $FRONTEND_PID; do
    pkill -TERM -P "$pid" 2>/dev/null || true
    kill "$pid" 2>/dev/null || true
  done
}
trap stop_started EXIT

# Checks
[[ -f .env ]] || fail "No .env file. Run: cp .env.example .env"
command -v docker >/dev/null || fail "Docker was not found. Install Docker Desktop, then run this again."
command -v npm >/dev/null || fail "npm was not found. Install Node.js (brew install node)."

if ! docker info >/dev/null 2>&1; then
  echo "Starting Docker Desktop..."
  open -a Docker 2>/dev/null || true
  for _ in {1..45}; do docker info >/dev/null 2>&1 && break; sleep 2; done
  docker info >/dev/null 2>&1 || fail "Docker Desktop isn't running. Open it, wait for 'Engine running', then try again."
fi

PYTHON="$ROOT/backend/.venv/bin/python"
if [[ ! -x "$PYTHON" ]]; then
  command -v python3 >/dev/null || fail "Python 3 was not found."
  echo "Creating the backend virtual environment..."
  python3 -m venv "$ROOT/backend/.venv"
fi
if ! "$PYTHON" -c "import flask, psycopg, dotenv" 2>/dev/null; then
  echo "Installing backend packages..."
  "$PYTHON" -m pip install -r backend/requirements.txt
fi

# Database
echo "Starting PostgreSQL..."
docker compose up -d --wait || fail "Docker Compose could not start PostgreSQL."

# Docker Desktop can block the automatic setup script, so create the login and tables here if they are missing. 
# Does nothing when they already exist.
ROLE_EXISTS=$(docker compose exec -T db psql -U postgres -d it_help_desk -tAc \
  "SELECT 1 FROM pg_roles WHERE rolname = 'helpdesk_app'" 2>/dev/null | tr -d '[:space:]' || true)
if [[ "$ROLE_EXISTS" != "1" ]]; then
  echo "Creating the helpdesk_app login and tables..."
  docker compose exec -T -u postgres db bash /docker-entrypoint-initdb.d/001_initialize.sh
fi

# Flask API
if ! endpoint_up "http://127.0.0.1:5000/api/health"; then
  echo "Starting Flask (log: $LOG_DIR/backend.log)..."
  "$PYTHON" backend/run.py >"$LOG_DIR/backend.log" 2>&1 &
  BACKEND_PID=$!
fi

# Web
if ! endpoint_up "http://127.0.0.1:5173/"; then
  if [[ ! -d frontend/node_modules ]]; then
    echo "Installing frontend packages..."
    npm --prefix frontend install
  fi
  echo "Starting the website (log: $LOG_DIR/frontend.log)..."
  npm --prefix frontend run dev -- --host 127.0.0.1 >"$LOG_DIR/frontend.log" 2>&1 &
  FRONTEND_PID=$!
fi

# Wait, then open 
echo "Waiting for the services..."
wait_for "http://127.0.0.1:5000/api/health" "Flask API"
wait_for "http://127.0.0.1:5000/api/health/database" "PostgreSQL connection"
wait_for "http://127.0.0.1:5173/" "Website"

echo "Opening the help desk..."
open "http://127.0.0.1:5173/"

if [[ -n "$BACKEND_PID$FRONTEND_PID" ]]; then
  echo "Running. Press Ctrl+C to stop Flask and the website."
  wait
fi