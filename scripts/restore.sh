#!/usr/bin/env bash
#
# COOT participant DB restore + verification (Milestone 2 preview).
#
# Restores a backup produced by backup.sh into a TARGET database and verifies the
# restored file's checksum against its manifest before restoring. This script
# intentionally refuses to restore over a non-empty target unless --force is given,
# to avoid accidental data loss.
#
# Usage:
#   ./restore.sh /path/to/backup.dump [--force]
#
set -euo pipefail

DUMP="${1:?usage: restore.sh <backup.dump> [--force]}"
FORCE="${2:-}"
PG_HOST="${CANTON_PG_HOST:-localhost}"
PG_PORT="${CANTON_PG_PORT:-5432}"
PG_DB="${CANTON_PG_DB:-participant_restore}"
PG_USER="${CANTON_PG_USER:-postgres}"

MANIFEST="${DUMP}.manifest.json"

# 1. Verify checksum against manifest if present.
if [[ -f "$MANIFEST" ]]; then
  EXPECTED="$(grep -o '"sha256": *"[a-f0-9]*"' "$MANIFEST" | grep -o '[a-f0-9]\{64\}')"
  ACTUAL="$(sha256sum "$DUMP" | awk '{print $1}')"
  if [[ "$EXPECTED" != "$ACTUAL" ]]; then
    echo "[coot] CHECKSUM MISMATCH — refusing to restore." >&2
    echo "  expected=$EXPECTED" >&2
    echo "  actual  =$ACTUAL" >&2
    exit 2
  fi
  echo "[coot] checksum verified: $ACTUAL"
else
  echo "[coot] WARNING: no manifest found next to dump; skipping checksum verify."
fi

# 2. Guard against clobbering a populated database.
TABLE_COUNT="$(psql -h "$PG_HOST" -p "$PG_PORT" -U "$PG_USER" -d "$PG_DB" -tAc \
  "SELECT count(*) FROM information_schema.tables WHERE table_schema='public';" 2>/dev/null || echo "0")"

if [[ "$TABLE_COUNT" != "0" && "$FORCE" != "--force" ]]; then
  echo "[coot] target db '${PG_DB}' is not empty (${TABLE_COUNT} tables)." >&2
  echo "[coot] re-run with --force to overwrite. Aborting." >&2
  exit 3
fi

# 3. Restore.
echo "[coot] restoring ${DUMP} -> ${PG_DB}"
pg_restore \
  --host="$PG_HOST" \
  --port="$PG_PORT" \
  --username="$PG_USER" \
  --dbname="$PG_DB" \
  --no-owner \
  --clean --if-exists \
  "$DUMP"

echo "[coot] restore complete. Run healthcheck.py against the restored node to verify resumption."
