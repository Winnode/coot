#!/usr/bin/env bash
#
# COOT participant DB backup (Milestone 2 preview).
#
# Performs a consistent, point-in-time logical backup of the participant Postgres
# database. This is a read-only operation against the database; it does not modify
# node state. Key material is NOT included here — see docs for the separate,
# access-controlled identity/key backup procedure.
#
# Usage:
#   ./backup.sh /path/to/backup/dir
#
set -euo pipefail

BACKUP_DIR="${1:?usage: backup.sh <backup_dir>}"
PG_HOST="${CANTON_PG_HOST:-localhost}"
PG_PORT="${CANTON_PG_PORT:-5432}"
PG_DB="${CANTON_PG_DB:-participant}"
PG_USER="${CANTON_PG_USER:-coot_readonly}"

mkdir -p "$BACKUP_DIR"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="${BACKUP_DIR}/${PG_DB}-${TS}.dump"

echo "[coot] starting consistent backup of ${PG_DB} -> ${OUT}"

# --format=custom enables consistent, parallel-restorable dumps.
# PGPASSWORD is expected in the environment (do not hardcode secrets).
pg_dump \
  --host="$PG_HOST" \
  --port="$PG_PORT" \
  --username="$PG_USER" \
  --dbname="$PG_DB" \
  --format=custom \
  --no-owner \
  --file="$OUT"

# Record a manifest with checksum for restore-time verification.
SHA="$(sha256sum "$OUT" | awk '{print $1}')"
cat > "${OUT}.manifest.json" <<EOF
{
  "database": "${PG_DB}",
  "created_utc": "${TS}",
  "file": "$(basename "$OUT")",
  "sha256": "${SHA}",
  "format": "pg_dump custom"
}
EOF

echo "[coot] backup complete. sha256=${SHA}"
echo "[coot] manifest: ${OUT}.manifest.json"
