#!/bin/bash
set -euo pipefail

LOCKFILE=/tmp/yt-summarizer.lock
exec 200>"$LOCKFILE"
flock -n 200 || { echo "$(date -u '+%Y-%m-%d %H:%M:%S UTC') 已在執行中，略過本次"; exit 0; }

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

source venv/bin/activate

mkdir -p logs
python main.py >> logs/run.log 2>&1
